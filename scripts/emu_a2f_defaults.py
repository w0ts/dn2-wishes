"""An A2 filter machine picked from another filter type gets a transparent filter 2 (2026-12-04, the User: "some filters
are SUPER quiet. basically all our filters"; csrc/msel/msel.c flt_commit, dnfw.engines.analog2.filters.design
COMMIT_DEFAULTS): the gate's `a2fdef` step, in the ColdFire emulator from the build's snapshot.

The A2 machines read Multi-Mode's records; filter 2's FRQ2 RES2 MOD2 are the filter envelope's SUS REL DLY (frame
indices 73 74 70). Track 1 on WaveTone and MULTI-MODE, SUS 0 and REL 64 (the init sound's), then, read in the frame the
ColdFire builds (what the DSP gets):

  1. LIVE SELECT (on, the default): FILTER SEL, the cursor rested on SVF, YES: filter 7, FRQ2 127, RES2 0, MOD2 LP12;
  2. FRQ2 set to 48 in the sound (as a knob would), LIVE SELECT off, stock's YES on LADR (A2 to A2): filter 8, FRQ2 48
     kept, the commit counter unchanged;
  3. stock's YES on MULTI-MODE: filter 0, FRQ2 48 left as it is (nothing set leaving an A2 machine);
  4. stock's YES on OTA (from MULTI-MODE, through stock's call at 0x4005bbe0): filter 9, the defaults set again.

PASS when every check holds.

    python scripts/emu_a2f_defaults.py --build BUILD_DIR --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from dnfw.engines.analog2.filters import design as DS      # noqa: E402
from dnfw.waverider import frame as FR                       # noqa: E402

KIT = 0x4210D08C                    # the kit in the gate's snapshots (scripts/ship_gate.py colsw, livesel)
TY = KIT + 52 + 0xDE                # track 1's machine type byte
TICK = 0x466768B0                   # the panel task's tick (msel.c TICK)
REST = (250 * 120 + 500) // 1000    # msel.c REST, in ticks
LIVE_OFF = 4                        # live.c's LIVE SELECT setting, set_flag_put(4, 1): off
SUS_AT, REL_AT = 20 + 2 * 73, 20 + 2 * 74      # the sound's coarse bytes of indices 73, 74 (sound + 20 + 2 index)
USER_FRQ2 = 0x30

# (2026-12-23, the 2.0 gate on d553387d) emu_waverider_menu.py's frame: enters the audio ISR by guest_call, whose stack
# holds only the return address; the ISR's rte takes that long (0x46a20400) as its format / SR word and leaves SR 0x0400
# (IPL 4, user mode) in force: the OS tick is masked, the UI task waits (measured: no page.c wr_poll in the 20 M after a
# frame:, on 1.1.1 and 2.0 alike). Since 665ffcef (LIVE SELECT previews a move only when msel_poll sees it within 0.5 s of
# the key) step 1's move was then taken for stock's own: stock's YES picked, MACHINE SEL stayed up, step 2 found FILTER
# 2 SEL. So the menu runs here (MENU), with each entry at ISR given an exception frame first (format 4, the SR as it was,
# the return address): its rte gives the paused code its own SR back, as the interrupt's own frame does on the unit.
# Kept in this file: emu_waverider_menu.py is an input of some 40 gate steps, its bytes stay as they are.
MENU = "--menu-isr-frame"
ISR = 0x40025E36                    # emu_waverider_menu.py ISR: the audio frame handler, frame:'s guest_call target


def menu(argv: list) -> int:
    """emu_waverider_menu.py with ARGV, every emu_start at ISR given its exception frame at the stack pointer"""
    import runpy
    import unicorn
    from unicorn import m68k_const as K
    start = unicorn.Uc.emu_start

    def emu_start(uc, begin, until, timeout=0, count=0):
        if begin == ISR:
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            sr = uc.reg_read(K.UC_M68K_REG_SR) & 0xFFFF
            uc.mem_write(sp, struct.pack(">II", 0x40000000 | sr, until))
            menu.frames += 1
        return start(uc, begin, until, timeout, count)
    menu.frames = 0
    unicorn.Uc.emu_start = emu_start
    sys.argv = [str(HERE / "emu_waverider_menu.py"), *argv]
    try:
        runpy.run_path(sys.argv[0], run_name="__main__")
        rc = 0
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    print(f"  ISR entries given an exception frame: {menu.frames}")
    return rc


def steps(lay: dict) -> str:
    d = f"mem:{lay['flt_defaults']:#x}:4"
    pick = "func-src,wait:20,right,wait:20,down-to:{t},wait:3"
    return ",".join([
        f"wait:3,poke:{TY:#x}:01,wait:4,tap:2,wait:6,psound:0:{SUS_AT:#x}:00,psound:0:{REL_AT:#x}:40,sync:0,frame:f0,{d}",
        pick.format(t=7) + f",addl:{TICK:#x}:{REST + 50},wait:10,yes,wait:20,sync:0,frame:f1,{d}",
        f"psound:0:{SUS_AT:#x}:{USER_FRQ2:02x},sync:0,frame:f2",
        f"call:{lay['set_flag_put']:#x}:{LIVE_OFF}:1",
        pick.format(t=8) + f",yes,wait:20,no,wait:20,sync:0,frame:f3,{d}",
        "func-src,wait:20,right,wait:20," + ",".join(["up,wait:4"] * 8) + f",yes,wait:20,no,wait:20,sync:0,frame:f4,{d}",
        pick.format(t=9) + f",yes,wait:20,no,wait:20,sync:0,frame:f5,{d}"])


def words(path: str) -> dict:
    data = pathlib.Path(path).read_bytes()
    out = {i: struct.unpack_from(">H", data, FR.slot_offset(0, i))[0] for i in (*DS.COMMIT_DEFAULTS, 67)}
    out["filter"] = struct.unpack_from(">H", data, FR.header_offset(FR.FILTER, 0))[0]
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, type=pathlib.Path, help="the build's sections (section_3_MAIN_OS.bin)")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    lay = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    if "flt_defaults" not in lay or not DS.BUILT_TYPES:
        print("FAIL: this build has no A2 filter machines' selection defaults (flt_commit)")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        js = pathlib.Path(tmp) / "run.json"
        cmd = [sys.executable, "-u", str(HERE / "emu_a2f_defaults.py"), MENU, "--root", str(ROOT), "--build", str(a.build),
               "--snapshot", a.snapshot, "--steps", steps(lay), "--png-dir", str(pathlib.Path(tmp) / "png"),
               "--json", str(js)]
        rc = subprocess.run(cmd, env=os.environ.copy()).returncode
        if rc != 0 or not js.exists():
            print(f"FAIL: the emulator run ended with {rc}")
            return 1
        r = json.loads(js.read_text())
        fr = {name: words(f["file"]) for name, f in r["frames"].items()}
    counts = [int(v, 16) for k, v in r["memory"].items() if k.startswith(f"{lay['flt_defaults']:#x}")]
    want = DS.COMMIT_DEFAULTS
    user = USER_FRQ2 << 8

    def has(f, typ, vals):
        return fr.get(f, {}).get("filter") == typ and all(fr[f].get(i) == v for i, v in vals.items())
    checks = {
        "before: MULTI-MODE, FRQ2's record (SUS) 0, RES2's (REL) 64": has("f0", 0, {73: 0, 74: 0x4000}),
        "LIVE SELECT's pick of SVF: filter 7, FRQ2 127, RES2 0, MOD2 LP12; one commit counted":
            has("f1", 7, want) and counts[:2] == [0, 1],
        "FRQ2 set to 48 in the sound: the frame carries it": has("f2", 7, {73: user}),
        "stock's YES from SVF to LADR (A2 to A2): filter 8, FRQ2 48 kept, nothing counted":
            has("f3", 8, {73: user}) and counts[2:3] == [1],
        "stock's YES to MULTI-MODE: filter 0, FRQ2 48 left as it is": has("f4", 0, {73: user}) and counts[3:4] == [1],
        "stock's YES from MULTI-MODE to OTA (its call at 0x4005bbe0): filter 9, the defaults again, counted":
            has("f5", 9, want) and counts[4:5] == [2],
    }
    for k, v in checks.items():
        print(("PASS " if v else "FAIL ") + k)
    frames = {f: {str(i): hex(v) for i, v in w.items()} for f, w in fr.items()}
    print("frames:", frames, "counts:", counts)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "frames": frames, "counts": counts}, indent=1))
    ok = all(checks.values())
    print("PASS: an A2 filter machine picked from another type gets FRQ2 127, RES2 0, MOD2 LP12 (LIVE SELECT and "
          "stock's YES); A2 to A2 and leaving one keep the sound's" if ok else "FAIL: see the checks above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(menu(sys.argv[2:]) if sys.argv[1:2] == [MENU] else main())
