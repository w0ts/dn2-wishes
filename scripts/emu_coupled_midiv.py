"""midiv (2026-12-14, csrc/wishes/hooks.S wish_voice_type): an all-MIDI kit's voices in the frame, on both processors
(emu_coupled.py), OS 1.12.

The User's DN2 (1.1.0 RC): all 16 tracks on MIDI idled at 71 % DSP, the frame still carrying each voice's last synth.
Two runs of the same keys and calls from this build's own UI snapshot: "build" as built, "control" with stock's six
bytes back at the frame builder's type (0x4002757c: the hook never runs; everything else the build's). The fast
timing counts the UI's slice in its own instructions, so the two runs see the same inputs at the same periods.

  mixed   track 2 to FM TONE (MACHINE SEL's commit), a note held on it
  allmidi every track to MIDI by the same commit, 12 periods
  back    track 2 to FM TONE again, a note held on it
  kitmidi every track MIDI, the kit sync (0x40025af4, as a kit load: every voice takes track 1's sound)
  kitsyn  track 1 to FM TONE, the kit sync again, a note held on track 1

PASS when neither run halts and:
  1. allmidi / kitmidi: the build's 16 type words are 4 every period after the first; the control's are the voices'
     mirrors (stock's);
  2. the voices' mirrors and stored sounds (0x800052a8) are the control's at every period (never touched);
  3. every period whose kit has a track off MIDI: the build's frame is the control's, byte for byte (up to the first
     period after an all-MIDI stretch where the DSP's replies differ: reported); in the all-MIDI periods only the
     type words differ;
  4. back / kitsyn: the note's voice carries the track's type (0) in the frame whose trigger mask first has its bit,
     and it sounds (FLOOR < its buffer's peak < CEIL), in both runs.

Usage (bench):
  python -u scripts/emu_coupled_midiv.py --build X.syx --stock 1.12.syx --snapshot S [--json OUT]"""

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

SITE, SITE_STOCK = 0x4002757C, bytes.fromhex("10280d8c4880")
KIT_SYNC = 0x40025AF4
MIRROR_TYPE = 0x80003AF0 + 3468          # + 153 v: the voice's machine type, as the frame builder reads it
VSOUND = 0x800052A8                      # 16 longs: the sound each voice holds
TYPE_W, TRIG_W = 148, 34                 # frame (big-endian): the type word of voice v at 148 + 2 v; the note mask
FM_TONE, MIDI = 0, 4


def run(a, control: bool) -> dict:
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    if control:
        if bytes(c.read(SITE, 2)) != bytes.fromhex("4eb9"):
            raise SystemExit("the build has no jsr at the frame builder's type (0x4002757c)")
        c.poke(SITE, SITE_STOCK)
        c.uc.ctl_remove_cache(SITE, SITE + 6)
    SN.install_smoother_model(c)
    P = c.panel.panelin
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    recs = []
    phase = {"name": "start"}

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        periods(n)

    def periods(n):
        for _ in range(n):
            if not c.period():
                return False
            kit = c.long(SN.KIT)
            fr = bytes(c.last_frame)
            recs.append({"phase": phase["name"],
                         "kit": [c.read(kit + 52 + SN.STRIDE * t + SN.SOUND_TYPE, 1)[0] for t in range(16)],
                         "types": list(struct.unpack_from(">16h", fr, TYPE_W)),
                         "trig": struct.unpack_from(">H", fr, TRIG_W)[0],
                         "mirrors": [c.read(MIRROR_TYPE + 153 * v, 1)[0] for v in range(16)],
                         "vsound": list(struct.unpack(">16I", c.read(VSOUND, 64))),
                         "vtrack": list(struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))),
                         "peaks": [max(abs(x) for x in b) for b in c.last_bufs],
                         "frame": fr.hex()})
        return True

    owner = c.call(SN.OWNER_FN)[0]

    def commit(t, ty):
        c.call(lay["smp_machine_commit"], owner + 0xF4, t, ty, 1, 1)

    def note(t, n=24):
        held(SN.TRK, True)
        held(SN.TRIG1 + t, True)
        held(SN.TRIG1 + t, False)
        held(SN.TRK, False)
        periods(4)
        if not c.read(SN.KB_ON, 1)[0]:
            held(SN.KEYBOARD, True)
            held(SN.KEYBOARD, False)
        phase["name"] += "+note"
        held(SN.NOTE_KEY, True, n)
        held(SN.NOTE_KEY, False, 12)

    periods(8)
    phase["name"] = "mixed"
    commit(1, FM_TONE)
    periods(4)
    note(1)
    phase["name"] = "allmidi"
    for t in range(16):
        commit(t, MIDI)
    periods(12)
    phase["name"] = "back"
    commit(1, FM_TONE)
    periods(2)
    note(1)
    phase["name"] = "kitmidi"
    for t in range(16):
        commit(t, MIDI)
    periods(2)
    c.call(KIT_SYNC, c.long(SN.KIT))
    periods(8)
    phase["name"] = "kitsyn"
    commit(0, FM_TONE)
    c.call(KIT_SYNC, c.long(SN.KIT))
    periods(4)
    note(0)
    out = {"recs": recs, "halt": c.halt, "faults": len(c.faults()) if hasattr(c, "faults") else None}
    del c
    return out


def first_note(recs, phase, t):
    """(record index, voice) of the first frame of PHASE whose note mask has a bit on a voice of track T"""
    for i, r in enumerate(recs):
        if r["phase"] == phase:
            for v in range(16):
                if r["trig"] >> v & 1 and r["vtrack"][v] == t:
                    return i, v
    return None, None


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--json", default=None)
    a = p.parse_args()
    b, k = run(a, False), run(a, True)
    checks, numbers = {}, {}
    checks["neither run halts"] = not b["halt"] and not k["halt"]
    rb, rk = b["recs"], k["recs"]
    checks["the two runs have the same periods"] = len(rb) == len(rk) and all(
        x["phase"] == y["phase"] for x, y in zip(rb, rk))
    n = min(len(rb), len(rk))
    allmidi = [i for i in range(n) if all(ty == MIDI for ty in rb[i]["kit"])]
    first = {i for i in allmidi if i - 1 not in allmidi}
    masked_ok = [i for i in allmidi if i in first or rb[i]["types"] == [MIDI] * 16]
    checks["1. all-MIDI kit: the build's 16 type words are 4 (MIDI), every period after the first"] = (
        bool(allmidi) and len(masked_ok) == len(allmidi))
    stock_ok = [i for i in range(n) if rk[i]["types"] == [m - 256 if m > 127 else m for m in rk[i]["mirrors"]]]
    checks["1. the control's type words are the voices' mirrors, every period (stock's)"] = len(stock_ok) == n
    numbers["all-MIDI periods"] = len(allmidi)
    numbers["control's type words over the all-MIDI periods (first, last)"] = (
        [rk[allmidi[0]]["types"], rk[allmidi[-1]]["types"]] if allmidi else None)
    touched = [i for i in range(n) if rb[i]["mirrors"] != rk[i]["mirrors"] or rb[i]["vsound"] != rk[i]["vsound"]]
    checks["2. the voices' mirrors and stored sounds the control's, every period"] = not touched
    numbers["periods with mirrors / stored sounds differing"] = touched[:20]

    def no_types(h):
        fr = bytearray.fromhex(h)
        fr[TYPE_W:TYPE_W + 32] = bytes(32)
        return bytes(fr)
    differ = [i for i in range(n) if rb[i]["frame"] != rk[i]["frame"]]
    differ_mixed = [i for i in differ if i not in allmidi and i not in {j + 1 for j in allmidi}]
    differ_other = [i for i in allmidi if no_types(rb[i]["frame"]) != no_types(rk[i]["frame"])]
    before_any = [i for i in differ_mixed if not allmidi or i < allmidi[0]]
    checks["3. before any all-MIDI period, every frame the control's byte for byte"] = not before_any
    checks["3. all-MIDI periods: only the type words differ"] = not differ_other
    numbers["frames differing in a kit with a synth (period: phase, words differing)"] = [
        (i, rb[i]["phase"], [o for o in range(0, 2688, 2) if rb[i]["frame"][2 * o:2 * o + 4] != rk[i]["frame"][2 * o:2 * o + 4]][:12])
        for i in differ_mixed[:12]]
    numbers["frames differing in a kit with a synth (count)"] = len(differ_mixed)
    for ph, t in (("back+note", 1), ("kitsyn+note", 0)):
        for name, recs in (("build", rb), ("control", rk)):
            i, v = first_note(recs, ph, t)
            if i is None:
                checks[f"4. {ph}: {name}: the note reaches a voice"] = False
                continue
            pk = max(r["peaks"][v] for r in recs[i:i + 24] if r["phase"] == ph)
            checks[f"4. {ph}: {name}: the note's voice {v} carries FM TONE (0) in its first frame"] = (
                recs[i]["types"][v] == FM_TONE)
            checks[f"4. {ph}: {name}: the note's voice sounds ({SN.FLOOR} < peak < {SN.CEIL})"] = SN.FLOOR < pk < SN.CEIL
            numbers[f"{ph} {name}: period, voice, types, peak"] = (i, v, recs[i]["types"], pk)
    for i, v in ((first_note(rb, "back+note", 1)), ):
        if i is not None and first_note(rk, "back+note", 1)[0] == i:
            pb = [r["peaks"][v] for r in rb[i:i + 30]]
            pc = [r["peaks"][v] for r in rk[i:i + 30]]
            numbers["back+note: the voice's peak per period, build / control"] = [pb, pc]
    for c_, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c_, flush=True)
    for k_, v_ in numbers.items():
        print(f"  {k_}: {json.dumps(v_, default=str)[:900]}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers,
                                                    "build": [{x: y for x, y in r.items() if x != "frame"} for r in rb],
                                                    "control": [{x: y for x, y in r.items() if x != "frame"} for r in rk]},
                                                   default=str))
    bad = [c_ for c_, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          "MIDIV OK: an all-MIDI kit sends MIDI on every voice, stock's frames otherwise, the next note sounds", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
