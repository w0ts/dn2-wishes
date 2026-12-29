"""Every safety gate, on the exact .syx you will flash. Nothing is cleared without it.

    DT2_SECTIONS=/path/to/stock-1.12-sections \\
    python scripts/ship_gate.py Digitone_II_OS1.12.syx build.syx \\
        [--venv ../digikit/.venv/bin/python] [--digikit-sharc ../digikit-wt-sharcemu] \\
        [--only STEP[,STEP...]] [--list]

**The owner's rule (2026-10-11): every check, on every build, every time. No
exceptions, no "it's only a small change".** This script is that rule as code, so it
does not depend on anyone remembering it. It runs, in order, and stops at the first
failure:

1. **preflight** (`dnfw.safety`): stock input is OS 1.11 byte for byte; bootstrap,
   updater, metadata and Outbox untouched; signature valid; DSP program within the
   uploader's real limit.
2. **DSP identity**: if section 7 changed, it must be *exactly*
   `dnfw.waverider.dsp.section7(stock)` -- the image the SHARC gate runs. Otherwise the
   SHARC gate would be testing a different program from the one being flashed.
3. **SHARC runner** (`sharc_waverider_m5.py`, if section 7 changed): PERC and every
   filter and machine of ours bit-exact to its model, and types 0-4 bit-identical to stock.
4. **ColdFire instruction set** (`check_coldfire.py`): every `CODE` chunk the loader
   runs has no scale-8 addressing and no FPU instruction (2026-12-05: the MCF5441x has no FPU); and every hit in MAIN OS against stock lies past
   stock's end *and* outside every `CODE` chunk (i.e. in data that never executes).
5. **boot from reset** (`emu_boot_check.py`): boots and draws its UI, no fault (v0.37: and the
   start-up animation's first frame is s!Rwa²'s).
5c. **repacked sections** (v0.65, `emu_depack_check.py`, docs/design/system/packer.md): the instrument's own
   aPLib depacker (the bootstrap's, run in the emulator) gives back exactly our bytes for every
   compressed section the build changed; one flipped byte does not.
5b. **start-up animation** (v0.37, `emu_aniz_check.py`): from the snapshot before the intro,
   with the build's hook and appended area installed, every frame (v0.39: 38, his own), each his, in
   order, to the intro's last frame.
6. **engine + LOAD/SAVE** (`emu_boot_engine.py`): the evaluator runs clean under the
   real loader; CODE chunks intact; machine types survive a SAVE/LOAD round trip.
6b. **sample link** (v0.16, `emu_waverider_menu.py`'s `link16`): on the ColdFire, the
   +Drive's pool image loads into a Python DSP over the fast link (one packet lost and
   resent), commands included; with nothing getting through, the loader stops; a
   recording comes back over TDM and is written to a Python +Drive. Every byte checked,
   and every period the frame's routing words (0xa5a..) are stock's (v0.20). v0.38 (`live`):
   22 samples added live and 3 recordings, one after another, each into the first empty
   slot past the power-on count; each must play by the DSP's own rule (`slot_plays`: the
   magic, the count, the entry), its frames the image's; a recording while it records.
6p. **per-project pools** (v0.38, `emu_waverider_menu.py`'s `link16` `pools`, scripts/emu_pools.py):
   the OS's LOAD, NEW and SAVE AS through the build's detours; each project its own slots, the
   legacy pool for old ones; power cuts after every sector; the DSP never another project's sample.
6r. **reading back** (link 8, `emu_waverider_menu.py`'s `link16` `linkread`, scripts/emu_linkread.py): READ
   inside our region only (0x5FFFFF and the device's end refused), busy refusals, POOL LIST, a list PUT
   (only into its older copy, header last), a power cut after every sector of a PUT (old or new, never
   a mix), a library sample read back.
6e. **ERASE MOD DATA** (v0.39, `emu_erase.py`, docs/design/system/erase-mod-data.md): through the real keys
   (+DRIVE, RIGHT, two questions; NO at either erases nothing) and link command 28, on a Python
   +Drive logging every command: TRIM only in the mod's four regions, covering them exactly,
   headers first; stock areas and gaps byte-identical; everything reads erased; no write
   after the first TRIM; a bad card and a TRIM error fail at their sector; a power-on after
   cuts at seven points boots with an empty pool, and after the whole erase as a fresh install.
6d2. **stock NAME screen** (v0.54, `emu_waverider_menu.py`, docs/design/sampling/name-screen.md): after TRIM's YES the
   DN2's own NameView is up, opened once and drawn; its NO goes on to ASSIGN without a name. The negative
   control clears the main view pointer: our own naming screen stands in (the fallback). The recorder
   flow (6d) spells a name with the stock screen's own keys and its YES names the recording.
6w. **the wishes record** (2026-11-11, `emu_wishes.py`, docs/design/system/wishes-record.md): stock's own SAVE, LOAD,
   memcpy and memset through the four hooks, on a Python +Drive at the driver: every byte outside the link's
   lane as stock saves it, the link and the cell as the host reference spells them, a record copied, carried,
   dropped, written once 0.5 s on, read back from a cell; nothing written under ERASE's lock; no fault.
6w1. **a type with no genie** (2026-12-12, `emu_genie_type.py`, docs/design/dsp-load/plugins.md section 7): a sound on
   a type this build has no machine for, up to the registry's 62, kept by stock's LOAD and SAVE (every other byte as
   for a sound of ours), past 62 stock's rule; MACHINE SEL on such a track draws "?" after the lamps; no fault.
6w2. **the wishes record on every item** (2026-11-12, `emu_wishes_items.py`, docs/design/system/wishes-record.md "Every item
   type"): stock's kit, pattern, song and project-settings SAVE and LOAD through their hooks: every stored byte
   outside the link as stock saves it, the link as the host reference spells it, the record loaded into another
   item and dropped by a stock-saved one, the live bytes the same with or without the link, copy and clear carry
   and drop it, its cell written with its item type; a pattern's link moves when its lock record is taken.
6x. **the matrix** (2026-11-12, `emu_matrix.py`, docs/design/modulation/matrix.md): the frame's parameter path called by hand,
   stock's route 1 on every voice row against the same route in the row's sound's record: the heard slot the same
   every frame (one route a row; then three into one slot, clamped in stock's order); the matrix's instructions the
   same with no route and with every route, under its bound; ENV1 (the row's AMP cells) and ENV2 (the record) through
   HOLD's own note hooks, each routed cell every frame as the clone's model; the routes popup through the panel
   (a plain push opens it at its release, never with a key or turn in between, FUNC + push stock's; turns make routes, push-and-turn moves the row, YES keeps, a route at 0 goes, NO undoes,
   FUNC + long push resets the parameter; LOCKS shows the parameter's own locks; MOD SETUP's rows read only;
   FUNC + long push inside deletes a route, its DEP lock freed, NO brings them back); the AMP pages' titles
   (ENV1/AMP, ENV2, WAVEFORM, read from the title bar, clear of the right edge); ENV2's page drawn by stock's AMP
   page code (with ENV2 set to the sound's envelope, stock's page pixel for pixel, ADSR and AHD); ENV2's
   locks through the panel (grid recording, a trig held, an ENV2 knob turned: the step's lock; the lock list's tail;
   SAVE as id 203.., LOAD back).
6y. **the envelope clone** (2026-11-12, `sharc_matrix_env.py --quick`): the model ENV1/ENV2 run against stock's own AMP
   envelope in Elektron's DSP code (the SHARC runner), block by block: ADSR and AHD, a note-off in the attack, RSET
   off, the fastest knobs.
6m. **MACHINE SEL in two columns** (`emu_waverider_menu.py`, csrc/msel/msel.c): after every key the cell drawn
   selected is the row stock's own reader puts under the cursor, over every machine row and every filter row;
   FUNC + SYN switches the page and leaves it up; YES commits the type drawn selected; NO closes it.
6m2. **LIVE SELECT** (`emu_waverider_menu.py`, csrc/msel/msel.c, docs/design/ui/live-select.md): a moved cursor commits
   nothing until it has rested, then the machine under it; NO puts the machine and the whole sound back byte for
   byte and closes; YES keeps the previewed machine; with the setting off, MACHINE SEL is stock's.
6m3. **LFO waveforms** (`emu_lfowaves.py`, `dnfw.mods.lfowaves`, docs/design/modulation/lfo-112-port.md): against the same build with
   lfowaves taken out, LFO1 on each wave through the frame's evaluator: stock's seven unchanged, each new one moving
   its destination with its own shape; the cascade carries an LFO into another's WAVE past 6; the WAVE formatter
   names the new waves and the LFO page draws every wave differently, stock's as before.
6n2. **a new project** (2026-11-17, `emu_waverider_menu.py --switch-watch`, docs/design/ui/meter.md): LOAD PROJECT's CREATE
   NEW and MANAGE PROJECTS' INIT NEW through the panel: stock's popup says SUCCESS, never ERROR; INIT NEW writes
   the slot; no fault; every switch into stock's prio-2 file worker opens the meter's idle interval, so stock's
   own project work cannot light "!CPU" (the User's v0.57.1 report, measured on the User's DN2).
6s. **DIRECT JUMP** (`emu_jump.py` run on the coupled emulator by `emu_jump_coupled.py`, docs/design/ui/jump.md): the sequencer ticked through stock's own ISR;
   off is stock's state every tick; on, every track goes on from its own step (Elektron's rule); a cue
   that is not the PTN view's stays stock's; the setting persists in its sector; rapid fire (83 cues). Every run
   on the coupled emulator: the UI and the audio ISR every period (the stock control too).
6m. **the working project's mirror** (v0.81, `emu_mirror.py`, docs/research/storage/poweron-restore.md): the live
   project serialised into the power-on image, 32 sounds (64 for ours) given every type -1..TYPES_LAST, restored
   with stock's own restore, cleared and serialised again: every type back, version 3, kits' version
   and tail magic, no default constructor called. Stock's own bound with the mod's types is the
   negative control (it must fail); stock with types -1..4 the positive one. Then MACHINE SEL's own
   commit on two tracks (a stock type, our last), the UI run on: the active kit's record holds both
   (the change goes through a queued job); with that job stopped it must not (negative control).
6q. **UI fuzz** (v0.33, `emu_fuzz_ui.py`): the sample pages driven at random, two seeds.
   v0.34 (docs/research/coldfire/timing-model.md): with the audio interrupt firing on its own at its real
   cadence through the real vectors, preempting the mod's UI code; a CPU exception, the
   interrupt no longer delivered, or audio frames overrunning their budget fail a seed.
6s. **parameter slides** (`emu_slides.py`, the build and stock 1.11): a slide's ramp exact per
   frame and landing on the locks; SLIDE off and every lock table identical to stock's.
7. **unit tests** (`pytest -m "not slow"` on the safety, mod, PERC and filter tests; v0.38: on
   both cores, pytest-xdist `-n 2 --dist load`, the same tests and the same pass line).

The SHARC runner's parts (v0.34): decode/map/voice/guard, stress (K = 3 and the memory-cost
clock), garbage, **wipe** (the output guard really resets a poisoned voice and records it),
smp, link/rec/pvmix/tdm, stock (ping until v0.44), mnm/frame.

Only if all pass does it write `BUILD.gate.json` beside the build (the build's
sha256, each gate's result, the date) and print `CLEARED TO FLASH`. Anything else
prints `DO NOT FLASH` and exits non-zero. A build changed after its gate needs a new
gate: the record names the sha256 it cleared.

It takes about an hour, mostly the two ColdFire emulator runs. Run it unattended.

**v0.25 (the owner's go-ahead, 2026-10-25): the SHARC runner runs beside the ColdFire
steps, and a long step's pass is reused only when nothing it read has changed**
(`scripts/gate_cache.py`): every file its processes opened, the directories they listed,
the native libraries and programs they ran, and this script's own inputs, each hashed
(sha256) when it passed. One differing byte, or a file gone, and the step runs again. The
record says which steps were reused and from which pass.

**v0.38 (owner, 2026-11-01): faster, with nothing less checked.** The numbers above name the
steps; they run in this order (`--list`): preflight, ColdFire code current, the build is this
tree's, DSP identity, DSP hardware rules, the C symbols in the layout, the ColdFire instruction
set, then the unit tests (both cores), then the SHARC runner starts beside the ColdFire emulator
steps, which run quickest first and the hour-long dead link last. The SHARC runner's parts run
quickest first too, and a part that fails stops the gate when the ColdFire step under way ends,
not an hour later. Every check is the same one, on the same inputs: the order is all that moved.

**2026-11-16 (the User: "the checks should be running the riskest first, always").** After the
static steps (preflight, `rammap`, ... the ColdFire instruction set), the brick-risk emulator steps
(BRICK_EMU: boot from reset, the power-on with our machines, engine + SAVE/LOAD, the UI fuzz) run
before the unit tests, then the rest as above.

`--only STEP[,STEP...]` runs just those steps on the build (a SHARC runner step's name, e.g.
`chords`, names its part). Each step's pass goes into the same reuse cache, traced exactly as in
a full run (the setup, which makes every step's commands, runs whole either way, so a step's
commands and this script's own inputs are the same). It never prints the clearance and never
writes the build's `.gate.json`: only a full run clears a build.

The workflow: when a change touches a step's inputs, run that step alone with `--only` first,
until it passes. Then run the full gate, and make no edit to a test or a script while it runs:
the full run reuses the standalone passes only while nothing they read has changed.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PYCACHE = ROOT / "out" / "ship_gate_pycache"
# The slice step's y1, YES on a SLICE page with no sample on SAMP: the box NO SAMPLE ON SAMP over the page, as the v0.59
# merge build drew it (ce8e92c9, sha256 fccd9cd3..., its own snapshot, 2026-11-18; the same file as 62dc9b91's y1 and as
# a6fa7ff6's first draw after YES, measured 2026-11-20). The slice step wants y1 equal to it pixel for pixel.
# 2026-12-04: v1.0.0's y1 (639fb8e9): upstream v0.79 dropped the SMP tag on a sample machine's track box (6989cf36, the
# owner's; stock's SYN shows), the only change: 540 of the 768x384 picture's pixels, rows 96..125, columns 36..77 (the tag)
SLICE_NOTE_REF = ROOT / "test" / "data" / "slice_no_sample_v079.png"
if __name__ == "__main__":
    # 2026-11-17 (v0.56.3's full run): the gate's own process and its untraced steps (preflight .. overbridge)
    # write their byte-code here, never into the tree. Their __pycache__ folders in src/ and scripts/ changed the
    # listings that the traced steps' records hold (src/dnfw/params), and every SHARC part, the coupled steps and
    # the unit tests ran again in the full run although nothing they read had changed. Traced steps keep their own
    # (run(): PYTHONPYCACHEPREFIX inside the trace folder)
    sys.pycache_prefix = str(PYCACHE)
    os.environ["PYTHONPYCACHEPREFIX"] = str(PYCACHE)
sys.path.insert(0, str(ROOT / "src"))

from dnfw import safety                                    # noqa: E402
from dnfw.cli.files import read_image                      # noqa: E402
from dnfw.firmware.load import load                        # noqa: E402
from dnfw.mods import platform                             # noqa: E402
from dnfw.patch import area                                # noqa: E402
from dnfw import switches                                  # noqa: E402
from dnfw.waverider import dsp                             # noqa: E402
from dnfw.waverider import pages as _pages                 # noqa: E402

sys.path.insert(0, str(HERE))
import gate_cache                                          # noqa: E402

MAIN_BASE = 0x40000400


def has_bootscreen(sec3: bytes) -> bool:
    """this MAIN OS section's intro jumps to the boot screen's stamp (dnfw.mods.bootscreen.apply's JMP), i.e. the build
    carries the start-up animation; a NOBOOT build keeps stock's intro"""
    from dnfw.mods import bootscreen as BS      # noqa: PLC0415
    o = BS.SPEC["intro_va"] - BS.BASE
    return sec3[o:o + 2] == b"\x4e\xf9" and int.from_bytes(sec3[o + 2:o + 6], "big") == BS.SPEC["stamp"]
# CODE chunks that hold only data, reached through a pointer and never jumped to.
# Each is listed by name, on purpose: a chunk is assumed to execute unless it is here.
DATA_ONLY: dict[int, str] = {       # (Waverider's wave-display bytes were one, until v0.11)
    # the Monomachine build: the tables csrc/sampler/link.c sends the DSP at power-on (read
    # as bytes from TABLE_LOAD, never called; dnfw.mods.waverider._tables)
    0x47000000: "the DSP's tables, sent at power-on by the sample link (data, never called)",
    # 2026-12-05 (nofpu): the Machinedrum's screen graphics, dnfw.md.ui.blob() at dnfw.waverider.pages.MDUI_LOAD: its
    # magic, the knob, clip and pointer bitmaps, three fonts and the machines' table, read by csrc/waverider/md_page.c,
    # never jumped to. Scanned whole as code until now; the FPU check found two of its words reading as F-line
    # (0x46af13ac f2c5, 0x46af16e8 f3fb). 0x46af3000; 8 KB higher in a tree with stereo samples (dnfw.switches)
    _pages.MDUI_LOAD: "the Machinedrum's screen graphics (dnfw.md.ui.blob: bitmaps, fonts, a table; data, never called)",
}


def code_ranges() -> dict[int, list[tuple[int, int]]]:
    """CODE chunks whose code and data the build itself has recorded: {load: [(start,
    end)]}, the ranges that execute. Waverider's page chunk is assembly (is_wr up to its
    label table) and then C (C_LOAD up to __text_end); between and after them are its
    descriptors, strings, rodata and data, which a scan would misread as instructions
    (W2: a descriptor's two pointers read as `and.l %d0,%a4@(70,%d4:w:8)`). Any other
    CODE chunk is checked whole."""
    lay = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    out = {lay["is_wr"]: [(lay["is_wr"], lay["labels"])],
           lay["c_load"]: [(lay["c_load"], lay["c_text_end"])]}      # v0.13: a chunk of its own
    if "c_cold_load" in lay:      # 2026-12-27 (cfcold): the C link's cold half, a chunk of its own: its code
        out[lay["c_cold_load"]] = [(lay["c_cold_load"], lay["c_cold_text_end"])]
    if "mchunk_code_end" in lay:  # the machines chunk: the shims (their rows: C data)
        out[lay["slot_shim"]] = [(lay["slot_shim"], lay["mchunk_code_end"])]
    # 2026-11-14 (r8): lfowaves' chunk is names, wavetables, the glyph and its relocated pointer tables, then its
    # code; the tables read as 68020 modes (`03b4 4678` = bclr ..(78,%d4:w:8)). Its build records the code's range.
    lw = json.loads((ROOT / "src/dnfw/mods/lfowaves_code.json").read_text())
    if "code" in lw:
        out[lw["runtime_va"]] = [tuple(lw["code"])]
    # 2026-11-21 (the User: "Scan only the kernel's code"): SAFE MODE's chunk is the compiled kernel (head, code and
    # its constants, safemode_code.json) and then the unpatch table dnfw.mods.safemode appends (stock 1.12's bytes,
    # data the kernel copies, never executed). Only the kernel's own bytes are scanned; the table is reported as
    # appended data (sm_table_note), and a scale-8 instruction planted in the kernel must still fail (sm_control).
    # 2026-11-28 (the User's approval, asked in the main session): from past its head (csrc/safemode/sm.h struct sm_head,
    # SM_HEAD_BYTES: 'SMK1', the build id the build fills, the table's place, length and CRC, sm_live, 2 spare), data
    # that never executes. The build id differs per build and once read as a scale-8 move (`3f9c 6ea4`, claude/tempo-pause
    # fb48c3ac). sm_head_ok checks those bytes are the head; sm_control's planted store must still fail the scan
    lo, hi = safemode_code()
    out[lo] = [(lo + SM_HEAD_BYTES, hi)]
    return out


SM_HEAD_BYTES = 32                          # struct sm_head (csrc/safemode/sm.h): 8 words at the kernel chunk's start
SM_MAGIC_HEAD = b"SMK1"


def sm_head_ok(image: bytes, va: int) -> tuple[bool, str]:
    """the 32 bytes the scan skips are SAFE MODE's head: 'SMK1' at the load, and the head's live pointer (+20) inside
    the chunk"""
    if len(image) < SM_HEAD_BYTES:
        return False, f"the chunk is {len(image)} bytes, shorter than its head"
    live = struct.unpack_from(">I", image, 20)[0]
    ok = image[:4] == SM_MAGIC_HEAD and va <= live < va + len(image)
    return ok, (f"{image[:4]!r} at {va:#x}, live {live:#x} inside {va:#x}..{va + len(image):#x}" if ok else
                f"not the head: {image[:4]!r} at {va:#x} (want {SM_MAGIC_HEAD!r}), live {live:#x} "
                f"(want inside {va:#x}..{va + len(image):#x})")


def safemode_code() -> tuple[int, int]:
    """SAFE MODE's kernel code range: its load .. load + the compiled kernel's length (safemode_code.json)"""
    sm = json.loads((ROOT / "src/dnfw/mods/safemode_code.json").read_text())
    return sm["load"], sm["load"] + len(bytes.fromhex(sm["code"]))


SM_PLANT = bytes.fromhex("23810e00")       # movel %d1,%a1@(0,%d0:l:8): the scale-8 store that faulted lfo4-bridge


def sm_control(image: bytes, va: int, work: pathlib.Path, logs) -> tuple[bool, str]:
    """the negative control for SAFE MODE's range: the scanned kernel bytes with SM_PLANT written at the kernel's init
    (a function entry, so the disassembly is in step there) must FAIL check_coldfire, the hit at the planted address"""
    sm = json.loads((ROOT / "src/dnfw/mods/safemode_code.json").read_text())
    lo, hi = safemode_code()
    at = sm["init"]
    if not (va == lo and lo + SM_HEAD_BYTES <= at and at + len(SM_PLANT) <= hi):
        return False, f"init {at:#x} not inside the kernel's scanned range {lo + SM_HEAD_BYTES:#x}..{hi:#x}"
    planted = bytearray(image[:hi - lo])
    planted[at - lo:at - lo + len(SM_PLANT)] = SM_PLANT
    f = work / f"code_{lo:08x}_control.bin"
    f.write_bytes(bytes(planted[SM_HEAD_BYTES:]))          # (the range code_ranges scans: past the head)
    rc, out = run(f"coldfire_{lo:08x}_control", [sys.executable, "scripts/check_coldfire.py", f, "--base",
                                                hex(lo + SM_HEAD_BYTES)], logs)
    hits = [int(h, 16) for h in HIT.findall(out)]
    ok = rc == 1 and at in hits
    return ok, (f"a scale-8 store planted at the kernel's init {at:#x} is caught" if ok
                else f"the planted instruction at {at:#x} was NOT caught (rc {rc}, hits {[hex(h) for h in hits]})")
TAS_PLANT = bytes.fromhex("4e71" "4af946ac282c" "56c0" "49c0" "4e75")   # nop; 1.1.1's try_take: tas.b wish_busy; sne; extb.l; rts


def tas_control(work: pathlib.Path, logs) -> tuple[bool, str]:
    """(2026-12-17, lanezero) the negative control for the tas check: 1.1.1's try_take bytes (TAS_PLANT, its tas at +2)
    scanned as code must FAIL check_coldfire, the hit at the tas (docs/design/system/wishes-lock.md)"""
    base = 0x46A00000
    f = work / "code_tas_control.bin"
    f.write_bytes(TAS_PLANT)
    rc, out = run("coldfire_tas_control", [sys.executable, "scripts/check_coldfire.py", f, "--base", hex(base)], logs)
    hits = [int(h, 16) for h in HIT.findall(out)]
    ok = rc == 1 and hits == [base + 2]
    return ok, (f"the tas planted at {base + 2:#x} is caught" if ok
                else f"the planted tas was NOT caught alone (rc {rc}, hits {[hex(h) for h in hits]})")


# v0.40 (owner, 2026-11-05): the one build the missing Monomachine golden runs may be excepted
# for -- its DSP image (section 7) and the MnM code and test as they were at v0.39 (dbbe804).
# Any change to these ends the exception: the golden runs must exist again.
MNM_EXC_SEC7 = "1864d691b2f91bc8006580ab4a07701b1b7644be67fb1f5663429aabc7496ed0"
MNM_EXC_TREES = {"src/dnfw/mnm": "c27c4179af8142a94794fcafac097b5b99edd267",
                 "test/test_mnm.py": "cbe70e82073139d8f21ba0bb58972a927ef74016"}
# without the golden runs test_mnm collects only its 8 tests that need none (they skip as a
# module); its 366 golden cases are not collected at all (measured on v0.39's tree, 2026-11-05)
MNM_EXC_REST = 8
# dn2-wishes (the User, 2026-11-11, "Skip it, report it"): upstream's Monomachine golden runs are not available to
# the fork (not on the Mac nor the farm), and the exception above covers only v0.39's DSP image. Without them the unit
# step runs every other test and reports the golden cases as not checked, instead of refusing every v0.48 build.
NO_MNM_GOLDEN = -1
# the machines test_mnm holds to golden runs (dnfw.mnm.bench.GOLDEN_NAMES; test_mnm asserts the two agree): with the
# folder there but one's file missing (v0.59's FM+, never made for the fork), its golden cases are not collected and
# the unit step names it as not checked (the same ruling)
MNM_GOLDEN_NAMES = ("WAVE", "SID", "DENS", "DDRW", "VO6", "FMSTAT", "FMPAR", "FMDYN")
TESTS = ["test/test_safety.py", "test/test_mods_list.py", "test/test_mods_platform.py",
         "test/test_waverider_mod.py", "test/test_waverider_dsp.py",
         "test/test_ram_112.py",                            # 1.12: every RAM chunk above stock's uncached buffers
         "test/test_stock_ram_112.py",                      # 1.12: no chunk of ours where stock writes (stockram)
         "test/test_waverider_pages.py",                    # v0.45: test_ping_coldfire/_live dropped with PING
         "test/test_shft_live.py", "test/test_mnm.py",
         "test/test_md_source_identity.py",                  # 2026-11-13: every MD machine as v0.52's source renders it
         "test/test_gran_live.py", "test/test_sharc_sources_in_repo.py", "test/test_perc_live.py", "test/test_sampler.py",
         "test/test_sources.py", "test/test_md_ui.py", "test/test_patcher.py",
         "test/test_md.py", "test/test_md_table_mem.py",    # the Machinedrum machines against its own output; their tables per layout
         "test/test_sampler_relatch.py", "test/test_pools.py", "test/test_linkread.py",
         "test/test_gate_cache_foreign.py",                 # v0.48: the cache's cross-worktree guard and its control
         "test/test_gate_known_failure.py",                 # 2026-12-19: a feature step's known failure, reused and its controls
         "test/test_gate_cache_scratch.py",                 # 2026-11-16: a step's own temporary folder, its controls
         "test/test_gate_overbridge_tmp.py",                # 2026-12-13: the overbridge step writes nothing in the tree
         "test/test_slides.py",
         "test/test_honest_models.py",                      # nobs2 B0: the pin, eSDHC and UART8 receive models
         "test/test_lfowaves_112.py",                       # lfowaves on 1.12, SHIPPED
         "test/test_modulation.py",                           # 2026-11-11: the lists, the cascade, the moving controls
         "test/test_moving_ours.py",                          # 2026-11-12: the moving controls on our own pages
         "test/test_line_redraw.py",                          # 2026-11-17: the moving lines updated alone
         "test/test_scope_alone.py",                          # 2026-11-17: the scope's frames alone, never queued
         "test/test_libtree.py", "test/test_web_tool.py",   # v0.40: nested folders (the model, the page's levels)
         "test/test_fdn8.py",                                 # FDN8: its DSP program against the reference
         "test/test_drum.py",                                 # 2026-11-20: DRUM: its model against its reference
         "test/test_drum_rest.py",                            # 2026-12-04: each DRUM type and SOPHIE rest after a hit
         "test/test_perc_flow.py",                            # 2026-11-20: the R12 folds (dnfw.perc.flow): dead only
         "test/test_xdly.py",                                 # XDLY: the same
         "test/test_inserts.py",                              # the inserts: the same
         "test/test_inserts_fresh.py",                        # 2026-12-07 (fix5auto): a fresh insert's first block levelled by its own power
         "test/test_inserts_post.py",                         # the post inserts (CHOR, WIDE): the same
         "test/test_inserts_bus.py",                          # the bus inserts (FDN8, XDLY per track): the same
         "test/test_inserts_c.py",                            # the ColdFire's packed values against design.pack
         "test/test_ins_live_c.py",                           # 2026-12-14: the inserts' live values, stock's stop-all on them
         "test/test_wishes.py", "test/test_wishes_c.py", "test/test_wishes_items_c.py", "test/test_wishes_pst.py", "test/test_matrix_c.py",      # the wishes record: its stubs, its C on the host
         "test/test_meter_quiet.py", "test/test_meter_stamp.py", "test/test_meter_startup.py",
         "test/test_ins_overview.py", "test/test_overviews.py",                         # 2026-11-17: the inserts overview's letters, names, layout                         # the CPU label quiet while stock loads or upgrades
         # 2026-11-17 (triage af55cb18/23a5f018): tests that ran outside the gate, passing again; js_platform stays out
         # (it needs node, which the farm does not have: there it would only skip)
         "test/test_lzma7.py", "test/test_lzma7cache.py", "test/test_fxpage.py", "test/test_fx_type_order.py",
         "test/test_stock_units.py", "test/test_juno.py", "test/test_a2_glide.py",
         "test/test_mods_matrix.py", "test/test_telemetry.py", "test/test_mods_ramcheck.py",
         "test/test_ramguard.py",                            # the RAM guard's no_dma rows (fd850113)
         "test/test_dma_secs.py",                            # 2026-12-12: no +Drive sector of ours in the C chunk's .data
         "test/test_dn2h_writes.py",                         # 2026-12-14: a DN2H write is ours only as ids.c writes it
         "test/test_gate_parallel_kill.py",                  # 2026-12-14: a step's time-limit kill stops its container
         "test/test_apopt.py", "test/test_banks.py",         # v0.65: the optimal packer; banks B..D on the DSP's model
         "test/test_dpro_cursor.py",                        # v0.98 (audit F15): a garbage DIGIPRO cursor rebuilds inside the bank
         "test/test_zero_at_load.py",                       # v1.00 (audit F18): every 0-at-power-on word is zero-loaded
         "test/test_owed_machine.py",                       # audit trial AA (F51): an owed note only on its own machine
         "test/test_guard_clock.py"]                        # 2026-12-19: a guard scene whose clock is not fed fails
HIT = re.compile(r"^\s+([0-9a-f]{8}):", re.M)
# stock's MachineListView (csrc/msel/msel.c): its class, the cursor's row (dividers counted), the page (0 the
# machines, 1 the filters), and the reader of the type under its cursor (stock's YES reads it)
MSEL_VT, MSEL_CURSOR, MSEL_PAGE, MSEL_ROW_TYPE = 0x401DFDE8, 420, 424, 0x4005B162
MSEL_ROWS = 6                                       # msel.c ROWS: a column's cells; two columns a screen

# v0.38 (owner, 2026-11-01): the steps by name, for --only and --list, in the order a full run
# takes them. The quick ones, and those new code most often fails, first, so a failure shows
# in minutes; the SHARC runner (gate_sharc.parts(), names "sharc:...") starts after the unit
# tests, on its own core beside the ColdFire emulator steps, and a part that fails stops the
# gate at the next step's end. What each step checks is unchanged, and the steps that are
# never reused (preflight to the ColdFire instruction set) stay so.
FIRST = (("preflight", "preflight (never reused)"),
         ("rammap", "our RAM clear of what stock 1.12 writes (never reused)"),   # 2026-11-16: a brick risk
         ("code-fresh", "ColdFire code current (never reused)"),
         ("rebuild", "the build is this tree's (never reused)"),
         ("dsp-identity", "DSP identity (never reused)"),
         ("hwrules", "DSP hardware rules (never reused)"),
         ("symbols", "every C-keyed check has its symbol in the layout (never reused)"),
         ("abi", "the base's lamp ABI: the tree is its last entry, every lamp of the release complete (never reused)"),   # 2026-12-12 stage 2
         ("abi-old", "earlier releases' lamps on the +Drive: another lamp ABI's skipped quietly, this build's own load whole beside them (never reused)"),   # 2026-12-22; 2.1's meaning 12-25
         ("coldfire", "ColdFire instruction set, each code chunk and MAIN OS (never reused)"),
         ("overbridge", "Overbridge's code untouched (never reused)"),
         ("safeboot-table", "SAFE MODE: its unpatch table gives stock 1.12, the kernel first (never reused)"),   # 2026-11-21
         ("linkfast", "stock's link and USB passes with less work: the same bytes as stock's (never reused)"),
         ("unit", "unit tests, both cores (pytest-xdist)"))
# the ColdFire emulator steps. 2026-11-16 (the User: "the checks should be running the riskest first,
# always"): first the brick risks (BRICK_EMU: a build that cannot power on, that faults with our machines on
# its tracks, that corrupts what it saves, that faults under the UI), before the unit tests; then the rest,
# quickest first (v0.37's timings), the hour-long dead link last
# 2.2.0 (the gate-cut plan C: no step over 30 min): Multitone's working-project guard (scripts/emu_wsguard.py) as one step per
# part, part h one per hostile case, as the stage-1 profile runs it (gate_stage1.py WSG_PARTS, WSG_H_CASES; the test
# test_gate_wsguard_split.py holds these lists equal to theirs and to emu_wsguard.py's). The one step took 5,494 s alone and
# was killed at 7,200 s in the 2.1.0 clearing; its longest part (k) 1,546 s. "--only wsguard" names every part
WSG_PARTS = ("c", "o", "i", "h", "k", "u", "s", "d", "q", "r")
WSG_H_CASES = ("crc", "tie", "erased", "length", "stampread", "bankread")


def _wsguard_steps() -> tuple[tuple[str, tuple[str, ...]], ...]:
    """(step id, emu_wsguard.py's selection), in the script's order"""
    out: list[tuple[str, tuple[str, ...]]] = []
    for part in WSG_PARTS:
        if part == "h":
            out += [(f"wsguard:h-{k}", ("--parts", "h", "--h-cases", k)) for k in WSG_H_CASES]
        else:
            out.append((f"wsguard:{part}", ("--parts", part)))
    return tuple(out)


WSG_STEPS = _wsguard_steps()
WSG_IDS = tuple(sid for sid, _sel in WSG_STEPS)
BRICK_EMU = ("boot", "bootpoison", *WSG_IDS, "machines", "engine", "fuzz", "paravoice", "dronehold")   # 2026-11-26 wsguard, 2026-12-02 bootpoison (the User)
# the DSP loader's cases (scripts/sharc_loader_step.py), a step each (2026-12-18: one after another they took 7 hours): the
# order of its CASES (test_gate_loader_steps.py holds them together)
LOADER_STEPS = {
    "empty": "no lamp: nothing LIVE or copied, type 5 silent, both answer pages",
    "pick": "TRX-SD picked: LIVE, its lookup word, its render from L2, every block the model's",
    "moved": "the unit at another place: pick's words, block for block; every relocation list complete",
    "stale": "the boot before's request page never served",
    "copy": "every genie LOADed while the tracks play: their words as with no lamp",
    "switch": "a kit switch: the playing genie's UNLOAD refused, then done, the tables as built",
    "insuse": "an insert record holds its effect's UNLOAD, cleared it goes, the tables as built",
    "rests": "a silent voice lets its genie go, nothing runs the freed place, the LOAD again plays",
    "filtuse": "a sounding filter model and the reverb send hold their genies, then both go",
    "hostile": "every bad request and MDMA1 fault refused with its reason, nothing patched",
    "patch": "a patch aimed at the loader's own code refused, nothing written",
    "badsum": "a library that does not sum refused after its tries",
    "badhdr": "a unit's place outside the pool: the library refused",
    "bootbad": "a wr_ld that does not sum refused by the boot part",
    "restart": "a restart with the boot before's page in RAM copies this boot's tables",
    "areas": "the units' data areas: placed, cleared, granted, the bad ones refused",
    "wide": "one lamp machine on the runtime slots 64 and 95: each slot's unit runs, its UNLOAD held while it sounds",
    "rift": "RIFT's machines LOADed with their areas: every block their models', the sounding one's UNLOAD held",
    "tables": "stock's WAVETONE / SWARMER tables' room lent to a lamp and given back, both playing, knobs turning: every word as if never lent",
    "abi": "TRX-SD picked from the ABI lamps' library (each unit resolved as lamps.c does): pick's words, block for block",
    "reloc4k": "(lamp ABI 1.2) TRX-SD grown to RELOC_MAX (4,096) relocations: LIVE, every relocation moved, its LOAD's blocks and wr_ld's cost a block measured",
    "lamplive": "(issue 10) the release lamps' own library, as lamps.c makes it: each RIFT machine LOADed alone LIVE with no reason, then UNLOADed",
}

# Total Recall with our records (csrc/recall, 2026-12-18): step -> (the parts of scripts/emu_recall_set.py it runs, "panel" for
# emu_recall_panel.py, what they show). Every step makes the GET's answer itself first (case get), so each runs alone
RECALL_STEPS = {
    "recall": ("arrived,saves", "GET carries every record, a wide machine as its owner; SET on another DN2: all of them back, SAVE keeps them"),
    "recall-wide": ("box,wide", "a lamp's machines on a DN2 without it: the missing-lamp dialog as after a LOAD and what the host reads of it, nothing lost, back with the lamp"),
    "recall-new": ("new", "a NEW project never saved: its records and a lamp's machine travel, power-off, the records' own file"),
    "recall-bad": ("refusals,losses,others", "trailers cut, changed or foreign refused whole; samples missing, cells lost"),
    "recall-live": ("image,writes,power", "a GET while edits wait, every write of ours, a power-off after the recall"),
    "recall-ask": ("ask,ends,panel", "a song for another firmware: the question, YES, NO and its ends, on stock's own tasks and keys"),
}

# 2026-12-24: FILTER 2 with our voice chain (docs/design/dsp-load/voice-chain.md section 22, "FILTER 2 in stereo"): in a tree made with the switches
# they name only (dnfw.switches), as the code they check is in no other build. id -> (the switches, the script, its cases that pass, what)
F2_CHAIN_STEPS = {sid: row for sid, row in {
    "f2pairs": (("DN2_CHAIN",), "sharc_f2pairs_step.py", 19,
                "FILTER 2 on two mono voices at once: every voice's block, FILTER 2's words and the registers as one at a time, bit for bit"),
    "f2play": (("DN2_CHAIN", "DN2_STEREO"), "sharc_f2play_step.py", 7,
               "a stereo sample through FILTER 2, whole blocks: each side a mono voice's run of that side, bit for bit"),
}.items() if all(switches.recorded(name) for name in row[0])}

# 2026-12-27: the cases scripts/sharc_stretch_step.py runs (its CASES), all of which must say PASS (test_gate_stretch_step.py holds
# them together)
STRETCH_CASES = 99
# its lanes (2026-12-28, measured on the sandbox, 12 lanes: 99 cases in 1,900 s, 16,600 CPU-seconds, one core a case, a worker's peak
# 2.7 GiB): the heaviest cases go first, and 10 lanes reach the floor, its longest case (hits 16 stereo x0.5, 1,900 s); 8 lanes take
# about 2,100 s, 2 lanes 8,300 s (scripts/gate_times.json "stretch")
STRETCH_LANES = 10

EMU = (("boot", "boot from reset"),
       ("bootpoison", "boot from reset, the mod's RAM full of garbage"),   # upstream v0.77
       *((sid, f"Multitone's working-project guard, part {sid.partition(':')[2]}: held, never read or overwritten until LOAD / NEW; "
             "hostile stamps a normal boot; the slot stamp (ColdFire)") for sid in WSG_IDS),
       ("machines", "every machine through MACHINE SEL's own list; a power-on with ours on the tracks (ColdFire)"),
       ("wsidecar", "Multitone's services: a SAVE's sidecar and USED IN under no Multitone, stage 1 1.0, 1.1, a broken chunk (ColdFire)"),
       ("engine", "engine + LOAD/SAVE"),
       ("fuzz", "UI fuzz, two seeds, the audio interrupt at its real rate (ColdFire)"),
       ("paravoice", "PARA as one voice: joined notes take no slot, every note-off route, the chord's slot kept (ColdFire)"),
       ("dronehold", "DRONE HOLD: a latched voice never taken by another note, the no-slot path (ColdFire)"),
       ("meter", "DSP load meter (ColdFire)"),
       ("insovw", "FX on its release, the inserts overview held a second (ColdFire)"),
       ("overviews", "SYN, FLTR, MOD, AMP, VOICE held a second: their overviews; taps, value views and the VOICE menu as stock (ColdFire)"),
       ("updown", "UP / DOWN page through AMP's and FX's pages as stock's own pages; stock's pages unchanged (ColdFire)"),
       ("boostui", "the Reverb page's BOOST (H): 0 .. +12 dB in its dB, the kit's step, on every TYPE (ColdFire)"),
       ("newproj", "new project (ColdFire)"),
       ("newclean", "a NEW project starts with no Wishes record (ColdFire)"),
       ("clears", "a cleared or INIT sound, kit, pattern keep no Wishes record; UNDO (ColdFire)"),
       ("keepsamp", "SAMP kept across sample machines (ColdFire)"),
       ("voices1", "MACHINEDRUM, SLICE and the one-voice machines start on one voice, and leave it again (ColdFire)"),
       ("functurn", "FUNC + turn (ColdFire)"),
       ("flexpool", "FLEX buffers in every sample machine's SAMP (ColdFire)"),
       ("aniz", "start-up animation, every frame"),
       ("depack", "the instrument's own depacker on every repacked section"),
       ("recorder", "recorder screen (ColdFire)"),
       ("mnmpages", "Monomachine pages and detents (ColdFire)"),
       ("playdet", "PLAY two detents a choice (ColdFire)"),
       ("question", "stock questions and held keys (ColdFire)"),
       ("recdialog", "nothing of ours over a stock dialog: SAVE ALL's question over the RECORDER (ColdFire)"),
       ("popup", "stock's pop-up over our pages (ColdFire)"),
       ("readout", "SLCE / LEN read-outs (ColdFire)"),
       ("mnmdefaults", "Monomachine start values (ColdFire)"),
       ("alloc", "GRID allocate slice locks (ColdFire)"),
       ("multisel", "multi-select delete (ColdFire)"),
       ("unused", "SELECT UNUSED (ColdFire)"),
       ("hooks", "overlays let go (ColdFire)"),
       ("recflow", "recorder flow (ColdFire)"),
       ("stockname", "stock NAME screen: NO, and its fallback (ColdFire)"),
       ("slice", "SLICE menus and SLICES keys (ColdFire)"),
       ("slices-fold", "slice keys in order, KEYBOARD folded in C chromatic (ColdFire)"),
       ("sliceoct", "SLICE's and GRID's OCT: the knob, both screens, a p-lock, SAVE / LOAD, never moved by an LFO (ColdFire)"),
       ("knobwrap", "stock's push guard: a knob deaf 1/3 s after its push, never after the panel tick's wrap (34 s), a pushed knob not 34 s later; control: stock's wrap (ColdFire)"),
       ("bars16", "STRETCH's and REPITCH's BARS 16 and 32: the knob, both screens, p-locks, an LFO, SAVE / LOAD, a project, copies, a sound lock (ColdFire)"),
       ("algo", "STRETCH's ALGO: the knob, both screens, p-locks, an LFO, SAVE / LOAD, a project, copies, a sound lock, the header's texts (ColdFire)"),
       ("samplist", "sample list, browser, playhead (ColdFire)"),
       ("colsw", "MACHINE SEL columns, SYN held (ColdFire)"),
       ("msel", "MACHINE SEL in two columns (ColdFire)"),
       ("insel", "INSERT SEL, the FX icons in M.SEL's box and the title bar (ColdFire)"),
       ("livesel", "LIVE SELECT (ColdFire)"),
       ("a2fdef", "an A2 filter machine picked from another type: its filter 2 transparent (ColdFire)"),
       ("drumamp", "AMP ON/OFF on the drum machines: H on the AMP page, the field, the DSP's mask (ColdFire)"),
       ("fx1swap", "FX 1/3's swaps of BR, OVER, SRR: the long push's list, the field, labels, stock held at 0 (ColdFire)"),
       ("lists", "lists of items in two columns at stock's SETTINGS rate: the list popup's grid, its knob and LEVEL/DATA, MACHINE SEL, FILTER 2 SEL, INSERT SEL (ColdFire)"),
       ("pagedots", "the page dots: one lit, the page's, on every page of TRIG SYN FLTR AMP FX MOD; the overview's star (ColdFire)"),
       ("f2page", "FILTER 2's pages FLTR 3/4 and 4/4: filter 1's pages for its type, pixel for pixel; their keys, knobs, SER / PAR, the FLT2 list, the words for the DSP, old fields converted (ColdFire)"),
       ("macros", "MACROS: FUNC + [FLTR] twice opens MODULATION SETUP's six sources in one screen; the arrows, NO back to the page, the source remembered; a single FUNC + [FLTR] and SETUP's rows stock's (ColdFire)"),
       ("f2seq", "FILTER 2 under the sequencer: p-locks per voice, stock's voice rotation (ColdFire)"),
       ("drive", "+DRIVE browser (ColdFire)"),
       ("autopv", "+DRIVE AUTO-PREVIEW (ColdFire)"),
       ("drivenav", "+DRIVE keys and long names (ColdFire)"),
       ("jump", "DIRECT JUMP (ColdFire)"),
       ("livectl", "live control: the notes the sequencer plays pushed to a USB host, exactly and only when asked; LIVE, MIXER, STEPS; the sequencer's work and frame as stock's; real time, protocol 16 (ColdFire)"),
       ("livectl-edit", "live control stages 2, 4, 5, 6: STEP / TRACK / ERASE as stock's own edits; SCALE / PATTERNS / SONG / LEVEL as stock's own state; PLAY as stock's keyboard, MESSAGE over the page; SCALE / MIXER / MUTE SET as stock's pages, no SOLO (ColdFire)"),
       ("livectl-rec", "live control stage 7: RECORD as stock's [RECORD] + [PLAY], from GRID and STEP RECORDING too, PLAY's notes recorded live (ColdFire)"),
       ("livectl-chain", "live control stage 8: CHAIN / PATTERN / TRANSPORT as stock's PTN gestures, [PLAY] / [STOP] and program change (ColdFire)"),
       ("livectl-jank", "live control stage 9: the JANK row in SETTINGS (only with a menu host, protocol 23), its page, keys and pushes (ColdFire)"),
       ("livectl-link", "live control stage 9: LINK MODE's [PLAY] / [STOP] against stock's (ColdFire)"),
       ("livectl-pages", "live control stage 10: PAGES as stock's own calls (ColdFire)"),
       ("livectl-loops", "live control stage 11: LOOP and LENGTH as stock's own setters (ColdFire)"),
       ("livectl-chg", "live control stages 11-12: requests through the link's receive path, LIVE STATUS's change signals (ColdFire)"),
       ("livectl-lp15", "live control stage 15: the Launchpad's step commands as stock's own routines (ColdFire)"),
       ("presettrack", "live control PRESET (72), Load in current track: LOAD / KEEP / DISCARD / STATE as stock's own preset load and the kit's set-sound, the original back byte for byte, the unit's YES / NO, a link drop, the refusals (ColdFire)"),
       ("mxedit", "MATRIX EDIT (88) and its notice (89): a host's route edits applied by the UI pass through stock's setValue and the record, on the active track and another, the popups' rules and refusals, LIST, the generations (ColdFire)"),
       ("kitcmd", "KIT (92) and PRESET STORE (93): a host's kit saves and loads (the project's pattern kits and the kit library) and preset saves run by the UI pass through stock's routines; only the target's +Drive sectors written, round trips, every refusal writing nothing, a SAVE cut after k sectors, our notice box (ColdFire)"),
       ("tfill", "per-track FILL: MIDI CC 15 on a track's channel and 94 TRACK FILL switch one track's fill; stock's trig condition test and the UI's fill state see it, STOP and a pattern switch clear it where stock clears its latched fill, [PAGE]'s release keeps it; CC 15 unused on stock 1.12, other CCs reach stock as before (ColdFire)"),
       ("wedit", "WISHES EDIT (90) and its notice (91): a host's FILTER 2, ENV2 / LFO 4, FX 1/3 swap and amount, INSERT and send FX edits applied by the UI pass through the pages' own setters and stock's setValue, READ, the refusals (a list open, a stale generation, bad arguments), the generations, no +Drive write (ColdFire)"),
       ("mirror", "the working project's mirror: every machine type through SAVE and LOAD (ColdFire)"),
       ("slides", "parameter slides (ColdFire)"),
       ("flexcore", "FLEX on the ColdFire: recorder trigs, ARM, the panel, an older BOUNCE track's trigs (ColdFire)"),
       ("rectext", "RECORDER text inside its places, every state and R.LEN value (ColdFire)"),
       ("kbrec", "KEYBOARD kept through grid recording (ColdFire)"),
       ("kbhold", "KEYBOARD HOLD: PTN + KEYBOARD, held notes, chords, release (ColdFire)"),
       ("midiarp", "the arp on MIDI tracks (ColdFire)"),
       ("inkey", "the arp's offsets and the track's transpose in key: arpscale, degreetranspose (ColdFire)"),
       ("tune", "microtuning: KB SETUP's TUNE, the TUNING page, the frame's retune (ColdFire)"),
       ("tunerec", "microtuning: each project's tuning record (ColdFire)"),
       ("perform", "PERFORM: [MOD] + [FX], the macros, MODULATION SETUP, PERF MUTE (ColdFire)"),
       ("performrec", "PERFORM: the offsets and each project's macros record (ColdFire)"),
       ("insmove", "the inserts' records moved off upstream's sectors, old projects converted (ColdFire)"),
       ("insowner", "the inserts' working copy comes back only with the project stock restored (ColdFire)"),
       ("drivemove", "our +Drive data out of upstream's places: tunings, bank lists, wishes, SAFE, DSP copy (ColdFire)"),
       ("performwalk", "PERFORM: MODULATION SETUP on every track of a mixed kit, and names it cannot trust refused (ColdFire)"),
       ("slicefine", "SLICE editor: live edits, zero-crossing snap, deep zoom, a played slice picked (ColdFire)"),
       ("peaks", "the stored sample analysis (DN2Y): made, used, refused when torn, foreign or another key, swept; nothing written before the lists moved (ColdFire)"),
       ("thres", "THRES on both processors (coupled)"),
       ("stocknote", "a stock note through both processors (coupled)"),
       ("f2onset", "FILTER 2 at a note's start: every new voice filtered by the 2-block floor, the link idle and busy (coupled)"),
       ("midiv", "an all-MIDI kit sends MIDI as every voice's type, stock's frames otherwise, the next note on a track back from MIDI sounds, on both processors (coupled)"),
       ("ournote", "our machines' notes through both processors (coupled)"),
       ("parachord", "a PARA chord through both processors: one slot, every note heard (coupled)"),
       ("paraunison", "PARA with UNISON through both processors: a copy of the chord on each unison voice (coupled)"),
       ("pararow", "PARA's row as pv_out wrote it, whatever modulates those words (ColdFire)"),
       ("paralive", "PARA chords played live: every note joins and is held to its own key-up, a chord ends after its tail (ColdFire)"),
       ("flex", "FLEX: a recorder trig's take played by a note, on both processors (coupled)"),
       ("flexplay", "FLEX buffers played by a ONESHOT track, on both processors (coupled)"),
       ("flexrestart", "FLEX: a recorder trig restarts the running take, on both processors (coupled)"),
       ("flexlag", "FLEX: a take plays back on the step, the sequencer's own notes, on both processors (coupled)"),
       ("flexlag0", "FLEX: a take on PLAY's own first step plays back on it, on both processors (coupled)"),
       ("mute", "FLEX MUTE SRC: the SRC track out of the mix, still recorded, on both processors (coupled)"),
       ("cuebus", "CUE DIM / BRIGHT: the cued track out of the DSP's main-bus loop, its own block kept, on both processors (coupled)"),
       ("heaptrap", "HEAPTRAP: its negative control (ColdFire)"),
       ("recclear", "live recording's step clear in one call: patterns identical to stock's, and its control (ColdFire)"),
       ("fineswap", "STRT/LEN/LOOP fine records swapped in and out (ColdFire)"),
       ("fineknob", "STRT's knob against stock's fine FREQ (ColdFire)"),
       ("modulation", "modulation: the destination lists, the LFO cascade, the moving controls (ColdFire)"),
       ("lineonly", "moving lines updated alone: the glass always as a full redraw (ColdFire)"),
       ("scope", "the oscilloscope: its frames as v1 drew them, alone, never queued behind the panel UART; every gain x1/8..x16, AUTO below x1 on full scale and never on an edge row (ColdFire)"),
       ("mixmeter", "the MIXER pages' meters over stock's pixels, alone updates, latches and the CLIP label (ColdFire)"),
       ("noexits", "NO exits every page and overlay of ours, the stock page under it as before; stock's NO there changes nothing (ColdFire)"),
       ("preset2x", "[PRESET] pressed twice (the second within 0.3 s of the first tap's release) opens the preset list, its NO and its YES (the preset loaded) the screen before; one tap, two far apart and PRESET, YES, NO or YES are stock's (ColdFire)"),
       ("engother", "the preset ENGINE list with lamps' wide machines in: ONE OTHER row for every third-party lamp's machines, none for Wishes' own; ticked, it keeps their presets alone (ColdFire)"),
       ("bankstep", "FUNC + LEFT / RIGHT in the preset list steps stock's bank filter A..H, wrapping (ALL to A or H), shown in our message box; the list as stock's SEL BANK gives it; plain LEFT still opens SORTING (ColdFire)"),
       ("pvlamp", "the preset list's preview of a genie machine: loaded while previewed, unloaded on the next preset and when the list closes; a stock preset asks for nothing; the meter's DSP RAM row shows what a genie takes (ColdFire)"),
       ("presetload", "a preset loaded into a track sets the whole track: ENV2, FX 1/3's swaps and INSERT 1/2 from the preset, OFF from a stock preset; the inserts written into the sound and SAVEd with it; an old project's inserts imported once into every kit (ColdFire)"),
       ("longkeys", "[TEMPO] tapped twice: the meter on/off (NO off, knobs dropped while up); held 1 s: the meter while held, 6 s: the USB black box; [PRESET] held 1 s: the sample browser; taps and FUNC combos as stock (ColdFire)"),
       ("browserkeys", "the sample browser over every page: UP and DOWN are its own, the page under it does not step (ColdFire)"),
       ("meterkeys", "with the meter on, TRK + a trig, a trig, KEYBOARD, PTN and SONG do what they do with it off (stock's state words, views and screen); PTN's and SONG's own views win the glass, the meter back after (ColdFire)"),
       ("ready", "RIGHT on the system meter shows the READY page, its figures and gains as dnfw.load.ready's; LEFT back, NO off, the page as before; FUNC + RIGHT and covered RIGHT stock's (ColdFire)"),
       ("cmp3pages", "CMP3's ColdFire module on the Compressor page: page 1 stock's, FUNC taps through TYPE and the three bands, the references, the knobs' ends and defaults, WORDS as dnfw.cmp3.design's offset rule, NO back (ColdFire)"),
       ("cfabsent", "each Wishes lamp's ColdFire module absent (one at a time, then all): its hooks the stub, its pages walked (FX 1/3's long push, the send pages' TYPE and FUNC, the Compressor page), no exception, no fault, the UI still answering (ColdFire)"),
       ("remoteturn", "remote turns through the test channel move the knob: dn2tools' own turns after a pause, as SysEx through the link's receive path, never eaten by stock's knob rest (TURN in BUILDINFO); the rest emptied by the harness the control (ColdFire)"),
       ("mixovw", "the OUTPUTS overview: FUNC + [MOD] held a second, every fixed-point output and its clip marks, live; a tap still opens stock's MIXER; let go, the screen of before (ColdFire)"),
       ("dialogs", "our screens never over stock's system dialogs: an OS upgrade arriving (receiving screen, UPGRADE OS NOW?) with the scope, the overviews, the big meter or the browser up shows stock's screens pixel for pixel; those overlays close (ColdFire)"),
       ("saver", "nothing of ours over stock's screen saver: on FLTR's, AMP's and FX's page dots and with the scope up, the glass black while the saver is up, and back at a key (ColdFire)"),
       ("groove", "GROOVE: off, the sequencer's every queue time stock's; on, each step at the pattern's groove (dnfw.groove), never before now; the page by [PTN] + [TEMPO] (ColdFire)"),
       ("follow", "the envelope followers FOL1 / FOL2: each a sound's field, each frame as dnfw.follow, routed through the matrix as ENV1's; constant cost (ColdFire)"),
       ("usbstall", "the USB SysEx stall: our sends never wait on a host that reads nothing; the black box's words as the memory, on the glass with [TEMPO] held 6 s; stock's receive faults (ColdFire)"),
       ("usbcue4", "USB CUE's 4 channels at high speed: USB AUDIO/MIDI after USB CUE byte for byte stock's (the configuration, every IN / OUT / feedback dTD, the memory; control: stock's image); USB CUE: stock's configuration but its three 4-channel bytes, 96-byte packets of whole 4-channel frames in order, the silent frame; a row changed by hand re-enumerates a high-speed host only (ColdFire)"),
       ("usbfs", "full-speed USB AUDIO/MIDI, stage 1: a full-speed host gets the full-speed descriptors and setup, a high-speed host stock's exact words (control: stock's image), the mode never changes the other modes (ColdFire)"),
       ("usbtmp", "87 USB MODE, a host's temporary USB mode: the reply out before stock's own switch (200 ms after it), each busy reason refuses (FORCE only the streams), suspend / a USB CONFIG row / the lease end it, the setting never written, the notes; control: stock's own switch leaves the same USB state (ColdFire)"),
       ("usbxfer", "USB TRANSFER, a USB mode of our own: its descriptors (WinUSB by itself on Windows), stock's requests as before, raw blocks land on their sectors only, a wrong block stalls and writes nothing, STOP / unplug inside a block (ColdFire)"),
       ("xferpause", "the transfer pause: a message with the pause bit shows TRANSFER: ENGINE PAUSED and skips our waiting UI work, 2 s after the last back as before; without the bit nothing (ColdFire)"),
       ("dmasecs", "our +Drive sectors and stock's DMA: every path of ours that reads the +Drive into a sector (a slot load's check, a 7D 03 SLOT and an install's read-back, PEEK, the pool header, the library, the settings, the tuning and PERFORM records, REMOVE FIRMWARE's scan, ERASE) with stock's real block read and data on the card, under the RAM guard: no destination inside a chunk the build places (ColdFire)"),
       ("mixcpu", "the MIXER pages' CPU: stock's redraws held to 10 a second (a key or knob at once), a full draw's meters, what they add on each page, under their ceilings (ColdFire)"),
       ("lfowaves", "LFO waveforms: the seven new waves modulating and drawn (ColdFire)"),
       ("dejavu", "Deja vu LFO waves (Digiwerk's): DV-F, DV-T and the scale waves looping, rounded to their scale on a tuning row, named (ColdFire)"),
       ("tmarp", "the arp's SHUF, RAND and TM modes (Digiwerk's): each mode's notes, TM's loop held and changing (ColdFire)"),
       ("link16", "sample link (ColdFire)"),
       ("louisr", "2.0 load on use costs the audio interrupt nothing: with 0, 1, 2, 3 genies LIVE, a refused one and changes in flight, its worst period as without load on use (the plan in the UI pass); the stale-sample click of 2026-12-15 (ColdFire)"),
       ("banks", "PROJECT RAM banks B..D: loaded, played, edited, LOAD TO PROJECT, controls (ColdFire)"),
       ("pools", "per-project pools (ColdFire)"),
       ("stereo", "stereo samples: refused, or, in a tree made with them, imported, previewed, loaded, drawn, trimmed (ColdFire)"),
       ("linkread", "reading back over the sample link: READ, POOL LIST, a list PUT with a power cut after every sector, a library sample (ColdFire)"),
       ("erase", "ERASE MOD DATA (ColdFire)"),
       ("slotchk", "a slot project from a firmware not compatible asked about before it loads, read-only after YES; ERASE ALL MOD DATA; REMOVE FIRMWARE (ColdFire)"),
       ("lock", "LOCK: stock 1.12's protection setters, sector 0x800 alone (ColdFire)"),
       ("mtroute", "Multitone's receiver in this build: ROUTE only under an early stage 1, the slot-header recorder, the guest-size limits; RESTART kept while the receiver is at work or held, cancelled by an install opened since, reset after an install and after lamp writes (ColdFire)"),
       ("wishes", "the wishes record through stock's SAVE, LOAD, memcpy, memset (ColdFire)"),
       ("genietype", "a type with no genie kept by LOAD and SAVE, '?' in MACHINE SEL (ColdFire)"),
       ("widetype", "wide machine types (another firmware's, a lamp's) saved as they were loaded, '?' and silent here (ColdFire)"),
       ("mgsel", "MACHINE SEL's cursor through a machine genie's row, stock's list copied before the lamps (ColdFire)"),
       ("widesel", "a lamp's wide machines in MACHINE SEL: the OTHER lamp, the cursor, YES, title and knobs (ColdFire)"),
       ("mselall", "every lamp kind in at once, MACHINE SEL up while they join: stock's cursor reaches every row and lamp (ColdFire)"),
       ("wide40", "a wide machine of 40 knobs: the SYN key's 5 pages and dots, each knob its own record, SAVE/LOAD, p-locks on the borrowed records, a 4-knob machine's empty places (ColdFire)"),
       ("custpick", "the CUST picker: SRC pushed at CUST opens it (not at OFF, not with a turn), its keys and knobs write the machine's CST knobs, NO keeps them, another track or a page key closes it, no other word written (ColdFire)"),
       ("riftsel", "RIFT's own lamp in MACHINE SEL: only while its lamp is in, whole names, the cursor, YES (ColdFire)"),
       ("riftpick", "picking each RIFT machine writes every knob's default, whatever the sound held (ColdFire)"),
       ("riftvel", "a RIFT knob on slot 62..64 reaches the DSP at any velocity, with a lock and a slide; DRUM's velocity there (ColdFire)"),
       ("obmachine", "a machine chosen over Overbridge starts as one picked in MACHINE SEL, and the host's values stay (ColdFire)"),
       ("obrate", "a parameter report to the host at one fixed rate (30 a second) with 1, 2 and 8 knobs turned: every last value arrives, the rest of the wire as stock's (ColdFire)"),
       ("poolpage", "a machine the pool has no room for: NOT LOADED on its page, its knobs again once it has room (ColdFire)"),
       ("lockcache", "the wishes table's lock on the DN2's copyback cache (a tas modelled): no take refused after an edit, every kit read's lane linked; control: 1.1.1's try_take stuck under the model (ColdFire)"),
       ("lanezero", "a save with the table's lock held: the free save's bytes (link, DEP = C), the holder settles it; a load queued for the holder; the kit SAVE -> LOAD keeps routes and DEP (ColdFire)"),
       ("wishitems", "the wishes record on kits, patterns, songs and the project settings (ColdFire)"),
       ("matrix", "the matrix's routes heard as stock's route 1, at a constant cost (ColdFire)"),
       ("srampool", "the on-chip SRAM the frame borrows from stock: ours alone, the frame's scratch never seen (ColdFire)"),
       ("isrcold", "the audio interrupt and the sequencer run no code in the C link's cold half: 16 tracks of held notes, stopped, playing (ColdFire)"),
       ("destpop", "the DEST popup: an LFO's routes, first route in DEST/DEP, mute and delete; stock's DEST check unchanged (ColdFire)"),
       ("lfo4page", "LFO 4 as the MOD key's 4th page: stock's own list and title, ENV2's E as OFF, tracks without LFO 4 as stock (ColdFire)"),
       ("setuprows", "the routes popup's MOD SETUP rows: stock's entries edited through stock's objects, mute heard as 0 (ColdFire)"),
       ("knobnotch", "knob notches on bipolar values (CC, NRPN, Overbridge exact; unipolar as stock), our popups' slow turns (ColdFire)"),
       ("paravmenu", "PARA on the VOICE menu's B: stock's places as stock's, B OFF / ON on ANALOG 2 and JUNO (ColdFire)"),
       ("trkred", "[TRK] red while TRK SELECT is SILENT: stock's lights kept (held, mute mode), NORMAL exactly stock's, the double tap's change within one UI pass (ColdFire)"),
       ("voiceled", "PARA on the VOICE key's LED: magenta on a PARA ON track, stock's teal/backlight/white elsewhere, refreshed on a change (ColdFire)"),
       ("usbnote", "the USB link's notes drawn in the MESSAGE box (HOST CONNECTED / LAUNCHPAD / HOST DISCONNECTED, USB AUDIO+MIDI and back, USB CLOCK IN), none over a dialog; LIVE ON's DAC role; USB CONFIG while switched (ColdFire)"),
       ("lmiss", "the missing-lamp dialog after a LOAD: one box, the missing genies named once each, UP/DOWN, YES / NO, never over a stock dialog (ColdFire)"),
       *((sid, f"Total Recall: {what} (ColdFire)") for sid, (_parts, what) in RECALL_STEPS.items()),
       ("cue", "CUE to USB: cue mode (FUNC clicked, then held), [TRIG] tap DIM / hold BRIGHT, TO MAIN, the sends, the headphone mix and the no-cue fader on the USB pair, knobs A / B, CUE SET 76; no stock word written with no cue (ColdFire)"),
       ("spreadmod", "SPREAD as a matrix destination: with no route every frame stock's (V.AMNT 1..15, SPREAD 0/64/127, UNISON off), the routes popup on H with UNISON on only, an LFO route heard on the held copies (ColdFire)"),
       ("envclone", "ENV1/ENV2's clone against stock's own AMP envelope (SHARC runner)"),
       ("ampdsp", "AMP ON/OFF: OFF unity bit for bit, ON and every other slot stock's (SHARC runner)"),
       ("cmp3dsp", "CMP3, the 3-band master compressor: its unit's code bit for bit to its model, every register back; without MAGIC every word the stock compressor's (SHARC runner)"),
       ("voyce", "the Voyce genie: its unit, its move forms on stock's words, the sound unpacked byte for byte, notes bit for bit to Voyce's reference (SHARC runner)"),
       ("thru", "the THRU genie: unit, lamp, ColdFire module, bit for bit to its model, worst block; in the whole image one block late; the module's worst frame (SHARC runner, ColdFire)"),
       ("waverider", "the Waverider genie (dn2mk2 v0.10's wavetable machine): its unit and lamp, notes, knobs and odd note cells bit for bit to v0.10's model, the release's lamps with it (SHARC runner)"),
       ("midivdsp", "a voice back from MIDI with a note in the same block: bit for bit as stock's, fresh and stale (SHARC runner)"),
       ("ownfilter", "TB-303 / JUNO / ANALOG 2 skip stock's filter 1: as on no filter, bit for bit; WaveTone keeps it (SHARC runner)"),
       ("mbxdsp", "the debug monitor's DSP peek: answers what is asked, once, in a packet; stock's outputs and packets as without it (SHARC runner)"),
       *((f"loader-{c}", f"the 2.0 DSP loader, {what} (SHARC runner)") for c, what in LOADER_STEPS.items()),
       ("f2dsp", "FILTER 2: OFF leaves the chain as it is, ON the model bit for bit, registers given back (SHARC runner)"),
       ("f2env", "FILTER 2's envelope: stock's filter envelope cloned, bit for bit, block by block (SHARC runner)"),
       ("f2stock", "FILTER 2 = filter 1: Elektron's six, the ANALOG machines and the base-width band bit for bit against filter 1, a comb taken runs at once (SHARC runner)"),
       ("f2switch", "FILTER 2's TYPE switched as FILTER 2 SEL's preview does, its DDR words NaN at the start: every word it writes and the send returns finite (SHARC runner)"),
       ("f2atk", "FILTER 2 at a note's start: a slot taking LOWPASS 4 afresh starts settled (no burst), a trigger waits for its voice's own words (SHARC runner)"),
       *((sid, f"{what} (SHARC runner)") for sid, (_sw, _script, _n, what) in F2_CHAIN_STEPS.items()),
       ("stretch", "STRETCH's ALGOs (SMOOTH, BEATS, PADS, HITS, ONSET): the assembled code against its model, every word, tolerance 0; SMOOTH, BEATS and PADS as main played them before HITS and ONSET (SHARC runner)"),
       ("link16-dead", "sample link, dead link (ColdFire)"))
EMU_ID = {n: i for i, n in EMU}
EMU_NAMES = dict(EMU)
# 2026-11-16 (the User: "for me if a feature break, it is not reason to not flash. we should not flash what can
# brick"): feature steps. A failure of one is recorded in the build's .gate.json as a known issue and printed; it
# does not block CLEARED TO FLASH. Every other step blocks, the RAM guard and `rammap` included. Only steps whose
# failure cannot harm the unit (a feature that misbehaves, no fault, no corruption) belong here. A RAM-guard
# or wild-read failure inside one still blocks.
# (slides was one from 2026-11-19 to 11-20, until its check-timing fix and the half-rate declaration: the User,
# "slides then passes and leaves the feature list")
# (readout, dialogs and mixcpu were here from 2026-12-05 for v1.0.0, after they failed on main 8864541d (gate9); all
# three were the checks' own faults, measured: readout's wait ended before stock's countdown did, mixcpu counted the UI
# pass's phase, and dialogs' harness posted its first request from no task (a CPU exception in the harness's own call,
# not the firmware's). Fixed in the checks; they block again.)
# (flexlag from 2026-12-14 for 1.1.0: a FLEX take on a step change starts 240 samples early in the emulator, same on
# every run, cause not found; flexlag0 passes. The User: "we can keep flexlag as a known issue". A timing check, no
# fault, no corruption.)
FEATURE_STEPS = ("flexplay", "flexlag")
assert all(f in dict(EMU) for f in FEATURE_STEPS) and not set(FEATURE_STEPS) & set(BRICK_EMU)
FAILED_AS = " (a feature step's known failure)"     # the record's name of such a failure (cached); never a pass's


def feature_only(detail: str) -> bool:
    """a feature step's failure that does not block: not one of the RAM guard's, the code guard's or a wild read"""
    return not any(t in detail for t in ("CODEGUARD FAIL", "LOWTRAP FAIL", "the RAM guard", "a read below 0x40000000"))


def sharc_ids() -> dict[str, list[str]]:
    """{'sharc:a+b': [a, b]} for each part of the SHARC runner (gate_sharc.parts())"""
    import gate_sharc                           # noqa: PLC0415
    return {"sharc:" + "+".join(p): p for p in gate_sharc.parts()}


def all_ids() -> list[tuple[str, str]]:
    return ([x for x in FIRST if x[0] != "unit"] + [(i, n) for i, n in EMU if i in BRICK_EMU]
            + [x for x in FIRST if x[0] == "unit"] + [(i, n) for i, n in EMU if i not in BRICK_EMU]
            + [(i, "SHARC runner: " + ",".join(p)) for i, p in sharc_ids().items()]
            + [("memmap", "DSP memory map: every SHARC part's record merged (December stability plan; docs/memmap.json) "
                          "(never reused)")])


def step_rows() -> list[dict]:
    """--list (2026-11-16): each step's id, name, whether a pass can be reused, and its expected time, limit and
    memory peak (scripts/gate_times.json, measured on the farm; a step not in it: its "default"). Read for --list
    only: no step's verdict reads it, so it is in no reuse record"""
    times = json.loads((HERE / "gate_times.json").read_text())
    rows = []
    for i, n in all_ids():
        t = times["steps"].get(i, times["default"])
        expect = int(t["expect_s"])
        rows.append({"id": i, "name": n, "reused": not n.endswith("(never reused)"), "expect_s": expect,
                     "limit_s": int(t.get("limit_s", max(times["limit_min_s"], times["limit_factor"] * expect))),
                     "mem_gb": float(t["mem_gb"])})
    return rows


def resolve_only(spec: str) -> set[str]:
    """--only's list -> step ids. A SHARC runner step's own name (e.g. chords) names its part;
    'sharc' every part. Unknown names are an error."""
    ids = {i for i, _ in all_ids()}
    parts = sharc_ids()
    out = set()
    for x in (s.strip() for s in spec.split(",")):
        if not x:
            continue
        if x in ids:
            out.add(x)
        elif x == "wsguard":                    # (2.2.0) every part of the working-project guard
            out |= set(WSG_IDS)
        elif x == "sharc":
            out |= set(parts)
        elif any(x in p for p in parts.values()):
            out |= {i for i, p in parts.items() if x in p}
        elif "sharc:" + x in parts:
            out.add("sharc:" + x)
        elif x == "mnm":                        # 2026-11-16: the runner's mnm, in its parts (mnm-...)
            out |= {i for i, p in parts.items() if any(s.startswith("mnm-") for s in p)}
        elif x == "drum":                       # 2026-12-04: the runner's drum, in its parts (drum-...)
            out |= {i for i, p in parts.items() if any(s.startswith("drum-") for s in p)}
        else:
            raise SystemExit(f"--only: no step {x!r} (python scripts/ship_gate.py --list)")
    return out


def _frozen(fn):
    """FN with its free variables bound to their values now. A deferred ColdFire step's body
    runs after the rest of the setup, which reuses names (js, g, kit, ...); frozen, it reads
    exactly what it read when it ran in place (v0.37 and before)."""
    if not getattr(fn, "__closure__", None):
        return fn
    import types                                # noqa: PLC0415
    cells = []
    for c in fn.__closure__:
        try:
            cells.append(types.CellType(c.cell_contents))
        except ValueError:                      # not bound yet: left as it is
            cells.append(c)
    new = types.FunctionType(fn.__code__, fn.__globals__, fn.__name__, fn.__defaults__, tuple(cells))
    new.__kwdefaults__ = fn.__kwdefaults__
    return new


def repo_modules() -> set[str]:
    return {str(pathlib.Path(m.__file__).resolve()) for m in list(sys.modules.values())
            if getattr(m, "__file__", None) and pathlib.Path(m.__file__).resolve().is_relative_to(ROOT)}


class Stop(Exception):
    pass


LOWTRAP: dict[int, list[str]] = {}         # v0.46: wild reads seen, per thread (emulib/lowtrap.py)
LIVE: list[subprocess.Popen] = []            # steps running (the SHARC runner beside the rest)
RAMGUARD: dict[str, str] = {}                # 2026-11-16: {"rows": the build's RAM chunks (JSON), or "error"}
# 2026-11-16: the boot step's power-on read through stock 1.12's +Drive bounce buffer (a whole 64 KiB call,
# its destination unaligned, in RAM nothing of ours or stock's uses: dnfw.mods.stockram)
from dnfw.mods.stockram import PROBE_READ as _PROBE_READ   # noqa: E402
BOUNCE_SECTOR, BOUNCE_BYTES, BOUNCE_BUF = _PROBE_READ
NOT_EMULATOR = {"code fresh", "rebuild", "hwrules", "mfcheck", "coldfire_main", "pytest", "overbridge", "overbridge_control",
                "linkfast"}   # steps that run no ColdFire
SCRATCH: dict[str, str] = {}                 # 2026-11-16: a step's trace folder -> its own temporary folder (run())
SCRATCH_LOCK = threading.Lock()              # 2026-11-25: a step's parts run in threads (run_parts) share it


MODE_LED_IDS, MODE_LED_DIM = (4, 5), [2, 102]


def same_but_mode_led(f: str, x: dict, y: dict) -> bool:
    """x[f] (the build's) == y[f] (stock's); for a whole LED list ("leds", 54 [mode, palette]), the build's play mode
    dim on PATTERN / SONG (csrc/modeled/led.c: (2, 102) only where stock leaves the key unlit, checked by the cue
    step's emu_modeled.py) counts as stock's backlight (1, 1)"""
    if x[f] == y[f]:
        return True
    if f != "leds" or not isinstance(x[f], list) or len(x[f]) != 54:
        return False
    norm = [[1, 1] if i in MODE_LED_IDS and list(v) == MODE_LED_DIM else v for i, v in enumerate(x[f])]
    return norm == y[f]


def last_line_pass(out: str) -> bool:
    """the harness's verdict line: its last line starts with PASS (an empty output is no pass)"""
    lines = out.strip().splitlines()
    return bool(lines) and lines[-1].startswith("PASS")


def run_parts(parts, log_dir, trace, jobs=1, mem_gb=0.0, times=None):
    """2026-11-25: a step's independent harness runs, PARTS [(name, cmd, env)], each a process of its own, every one
    traced into the step's TRACE exactly as run() traces one. -> [(rc, out) or None] in PARTS' order.
    JOBS <= 1: one after another in PARTS' order. Else up to JOBS at once, the longest that fits first (TIMES: name ->
    {"expect_s", "mem_gb"}, scripts/gate_times.json "parts"), and with MEM_GB > 0 a part starts only while the
    measured peaks of the running parts and its own fit in MEM_GB (one part always runs). Once a part has failed no
    new part starts (None: not run); the running ones end. A wild read or RAM-guard trap seen in any part is the
    calling thread's, as if run() had run there (cached() reads LOWTRAP by thread)."""
    times = times or {}
    if jobs <= 1:
        out = []
        for name, cmd, env in parts:
            rc, text = run(name, cmd, log_dir, env=env, trace=trace)
            out.append((rc, text))
            if not (rc == 0 and last_line_pass(text)):
                out += [None] * (len(parts) - len(out))
                break
        return out

    results: list = [None] * len(parts)
    traps: list[str] = []

    def work(k):
        name, cmd, env = parts[k]
        try:
            results[k] = run(name, cmd, log_dir, env=env, trace=trace)
        except Exception as e:                  # noqa: BLE001 -- a part that cannot run is a failed part
            results[k] = (99, f"{name} could not run: {type(e).__name__}: {e}")
        finally:
            seen = LOWTRAP.pop(threading.get_ident(), None)
            traps.extend(seen or [])
        rc, text = results[k] or (99, "")
        return not (rc == 0 and last_line_pass(text))

    run_pool(list(range(len(parts))), work, jobs, mem_gb,
             peak=lambda k: float(times.get(parts[k][0], {}).get("mem_gb", 0.0)),
             expect=lambda k: float(times.get(parts[k][0], {}).get("expect_s", 0)))
    if traps:
        LOWTRAP.setdefault(threading.get_ident(), []).extend(traps)
    return results


def run_pool(keys, work, jobs, mem_gb=0.0, peak=None, expect=None, stop=None) -> set:
    """2026-12-27 (the gate-cut plan, D; run_parts' scheduler made its own): WORK(key) for each of KEYS in threads, up
    to JOBS at once, the longest first (EXPECT(key): seconds) that fits now: with MEM_GB > 0 a key starts only while
    the measured peaks (PEAK(key): GB) of the running ones and its own fit in MEM_GB (one always runs, so a big one
    waiting holds up none). WORK -> True when the key failed: then no new key starts, nor once STOP() is true; the
    running ones end. A WORK that raises counts as failed (its own error handling is WORK's). -> the keys started."""
    peak = peak or (lambda k: 0.0)
    expect = expect or (lambda k: 0.0)
    stop = stop or (lambda: False)
    state = {"n": 0, "gb": 0.0, "failed": False}
    cv = threading.Condition()
    started: set = set()

    def one(k):
        failed = True
        try:
            failed = bool(work(k))
        finally:
            with cv:
                state["failed"] = state["failed"] or failed
                state["n"] -= 1
                state["gb"] -= peak(k)
                cv.notify_all()

    def fits(k):
        return state["n"] == 0 or (state["n"] < jobs and (mem_gb <= 0 or state["gb"] + peak(k) <= mem_gb))

    threads = []
    waiting = sorted(keys, key=lambda k: -expect(k))
    while waiting:
        with cv:
            cv.wait_for(lambda: state["failed"] or stop() or any(fits(k) for k in waiting), timeout=5)
            if state["failed"] or stop():
                break
            k = next((k for k in waiting if fits(k)), None)
            if k is None:
                continue
            waiting.remove(k)
            state["n"] += 1
            state["gb"] += peak(k)
            started.add(k)
        th = threading.Thread(target=one, args=(k,), daemon=True)
        th.start()
        threads.append(th)
    for th in threads:
        th.join()
    return started


def safe_part(name: str) -> str:
    """a run's name as a file name (its RAM guard log)"""
    return "".join(c if c.isascii() and (c.isalnum() or c in "-_") else "_" for c in name)


def emu_units(steps, work: pathlib.Path) -> list[list[str]]:
    """2026-12-27 (--jobs): STEPS [(id, cmds)] in the gate's order -> groups that may run side by side, each in the
    gate's order. Two steps whose commands name the same path under WORK that does not exist yet (a file or folder
    one of them makes: its JSON, its PNG folder), or one inside the other's, are one group: they run one after
    another, as in a serial run. A path that is there already (the build's sections, the RAM guard's rows, what the
    setup wrote) is an input, and a write to it is caught in the traces (trace_clashes)."""
    w = str(work).rstrip(os.sep) + os.sep
    named: dict[str, set[str]] = {}
    for sid, cmds in steps:
        out = set()
        for c in cmds:
            for x in (c if isinstance(c, (list, tuple)) else [c]):
                if isinstance(x, (str, pathlib.Path)) and str(x).startswith(w) and not os.path.exists(str(x)):
                    out.add(os.path.normpath(str(x)))
        named[sid] = out
    group = {sid: sid for sid, _ in steps}

    def top(x):
        while group[x] != x:
            x = group[x]
        return x
    ids = [sid for sid, _ in steps]
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if any(x == y or x.startswith(y + os.sep) or y.startswith(x + os.sep) for x in named[a] for y in named[b]):
                group[top(b)] = top(a)
    units: dict[str, list[str]] = {}
    for sid in ids:
        units.setdefault(top(sid), []).append(sid)
    return list(units.values())


def trace_touches(tdir: pathlib.Path, ignore, scratch: str = "") -> tuple[set[str], set[str]]:
    """the files a step's traced processes wrote and read (TDIR's trace-*.jsonl), outside the folders IGNORE and the
    steps' own temporary folders (SCRATCH: their path's start, run()'s mkdtemp gs-...)"""
    wrote, read = set(), set()
    for t in tdir.glob("trace-*.jsonl"):
        for line in t.read_text().splitlines():
            try:
                kind, item = json.loads(line)
            except ValueError:
                continue
            paths = [item] if kind in ("w", "r") else ([item[1]] if kind == "mv" and len(item) > 1 else [])
            for x in paths:
                if isinstance(x, str) and not x.startswith(gate_cache.SKIP) and not (scratch and x.startswith(scratch)) \
                        and not any(x == d or x.startswith(d.rstrip(os.sep) + os.sep) for d in ignore):
                    (read if kind == "r" else wrote).add(x)
    return wrote, read


def trace_clashes(units: list[list[str]], touched: dict[str, tuple[set, set]]) -> list[tuple[str, str, str]]:
    """[(step, other step, file)]: a file one step wrote that a step of another group (which may have run at the same
    time) wrote or read. TOUCHED: step -> (wrote, read), for the steps that ran"""
    where = {sid: k for k, u in enumerate(units) for sid in u}
    out = []
    ran = sorted(touched, key=lambda s: where.get(s, -1))
    for i, a in enumerate(ran):
        for b in ran[i + 1:]:
            if where.get(a) == where.get(b):
                continue
            wa, ra = touched[a]
            wb, rb = touched[b]
            for f in sorted((wa & (wb | rb)) | (wb & ra)):
                out.append((a, b, f))
    return out


def run(name, cmd, log_dir, env=None, cwd=ROOT, trace=None):
    """Run CMD, log its output to LOG_DIR/NAME.log, -> (rc, output). TRACE: a directory for
    the step's trace (gate_cache: what it read)."""
    print(f"  $ {' '.join(str(c) for c in cmd)}", flush=True)
    t = time.time()
    env = {**os.environ, **(env or {})}
    if name not in NOT_EMULATOR:                # 2026-11-16: every emulator step runs under the RAM guard
        if RAMGUARD.get("error"):               # (emulib/ramguard.py); one that cannot is a failed step
            out = f"CODEGUARD FAIL: the RAM guard cannot run: {RAMGUARD['error']}"
            print(f"  {out}", flush=True)
            LOWTRAP.setdefault(threading.get_ident(), []).append(f"{name}: {out}")
            return 99, out
        env.setdefault("DNFW_DDR_ALIAS", "1")   # 0x4e... is 0x46..., as on the instrument (emulib/quickboot.py)
        if RAMGUARD.get("rows"):
            env["DNFW_RAMGUARD"] = RAMGUARD["rows"]
            env["DNFW_RAMGUARD_LOG"] = str(log_dir / f"ramguard_{safe_part(name)}.jsonl")   # (2026-12-27: a log
            # each run, as stage 1's: with --jobs the steps' processes end at once)
            if trace is None:                   # the guard is installed by the tracer's sitecustomize
                env["PYTHONPATH"] = os.pathsep.join([str(HERE / "gate_trace")]
                                                    + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    if trace is not None:
        trace.mkdir(parents=True, exist_ok=True)
        env["DNFW_GATE_TRACE"] = str(trace)
        env["PYTHONPATH"] = os.pathsep.join([str(HERE / "gate_trace")]
                                            + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
        # 2026-11-16 (gate speed): the step's Python compiles every module from its source into a byte-code
        # folder of the step's own (inside TRACE, which the tracer leaves out), and reads no .pyc from the tree or
        # the interpreter: what ran is the sources (traced) under the interpreter (traced), never a .pyc that a
        # copy of the tree may hold or lack (gate_cache.PYCACHE)
        env["PYTHONPYCACHEPREFIX"] = str(trace / gate_cache.PYCACHE)
        # ... and its temporary files in a folder of its own, made empty for this step (a short path, under the
        # usual temporary folder; removed when the step ends). gate_cache.inputs leaves it out of the record when
        # every program the step ran is accounted for (then the step made all that is in it); else it stays in
        # (2026-11-16: pytest's numbered folders under a shared TMPDIR were inputs, and differed between a tree's
        # copy and the tree, so the unit tests were never reused)
        with SCRATCH_LOCK:                      # (2026-11-25: one folder for the step, its parts in threads too)
            if str(trace) not in SCRATCH:
                SCRATCH[str(trace)] = tempfile.mkdtemp(prefix="gs-")
            scratch = SCRATCH[str(trace)]
        env["TMPDIR"] = env["DNFW_GATE_SCRATCH"] = scratch
    proc = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    LIVE.append(proc)
    out, _ = proc.communicate()
    LIVE.remove(proc)
    (log_dir / f"{name}.log").write_text(out)
    trap = [ln for ln in out.splitlines() if ln.startswith(("LOWTRAP FAIL", "CODEGUARD FAIL", "HEAPTRAP FAIL"))]
    if trap:                                    # v0.46: a wild read fails the step it ran in (remoteui-6: and
        LOWTRAP.setdefault(threading.get_ident(), []).append(f"{name}: {trap[0][:600]}")   # a code write; v0.93: a bad free)
    print(f"    rc {proc.returncode}, {round(time.time() - t)} s, log {log_dir / (name + '.log')}",
          flush=True)
    return proc.returncode, out


def own_inputs(own=None) -> dict[str, str]:
    """What this script's verdicts read: itself, the cache and tracer, and every module of
    the repository it has imported (the build's layout among them). OWN (v0.28): a step
    whose verdict reads only those files (and its own traced run): the cache, the tracer
    and OWN."""
    files = {HERE / "gate_cache.py", HERE / "gate_trace" / "sitecustomize.py"}
    if own is not None:
        files |= {pathlib.Path(f).resolve() for f in own}
    else:
        files |= {HERE / "ship_gate.py", ROOT / "src/dnfw/mods/waverider_code.json",
                  ROOT / "src/dnfw/waverider/sharc_code.json"}
        for m in list(sys.modules.values()):
            f = getattr(m, "__file__", None)
            if f and pathlib.Path(f).resolve().is_relative_to(ROOT):
                files.add(pathlib.Path(f).resolve())
    out = {}
    for f in sorted(files):
        if f.is_file():
            out[str(f)] = "f:" + hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def _mnm_rep(lo: int, top: int, n: int, c: int) -> int:
    """csrc/sampler/fmt.c mnm_rep: a Monomachine control's coarse value in the middle of its
    choice C of N (the knob k's choice is k x N >> 7)"""
    ks = [k for k in range(128) if (k * n) >> 7 == c] or [0]
    return lo + ((ks[0] + ks[-1]) // 2 * 2 * top + 127) // 254


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stock", type=pathlib.Path, nargs="?", help="Elektron's Digitone_II_OS1.12.syx")
    p.add_argument("build", type=pathlib.Path, nargs="?", help="the exact .syx that will be flashed")
    p.add_argument("--venv", default=str(ROOT.parent / "digikit/.venv/bin/python"),
                   help="python with digikit's emulator deps (unicorn)")
    # 2026-11-12 (owner: "Yes, with a cross-check"; docs/guides/gate/gate-speed.md D, C): the pure-Python SHARC
    # emulator's steps (the SHARC runner, the coupled THRES and FLEX) run under PyPy, 3-4x faster,
    # same checks. Its venv holds the same patched libunicorn. scripts/gate_crosscheck.py reruns
    # them under CPython and compares every report. "" (or no such file) runs them under CPython.
    p.add_argument("--pypy", default=str(ROOT.parent / "pypy-venv/bin/python"),
                   help="PyPy with numpy and the patched unicorn, for the SHARC emulator's steps")
    p.add_argument("--digikit-sharc", default=os.environ.get(
        "DNFW_DIGIKIT_SHARC", str(ROOT.parent / "digikit-wt-sharcemu")))
    p.add_argument("--only", metavar="STEP[,STEP...]",
                   help="run just these steps (--list), each recorded in the reuse cache as a full run "
                        "would; never a gate pass, never the build's .gate.json")
    p.add_argument("--profile", choices=("wishes", "stage1"), default="wishes",
                   help="stage1: a Multitone stage-1 build (stock 1.12 + the kernel only): scripts/gate_stage1.py")
    p.add_argument("--guest", type=pathlib.Path, help="--profile stage1 (required there since 2026-11-27): a Wishes "
                   "build of this tree to chain as the guest (s1:wishes, s1:guest2x)")
    # 2026-11-25: a step made of independent harness runs (safeboot's parts until 2026-12-05) runs them side by side. Never
    # in a reuse record's commands: how many ran at once changes no check. 2026-11-26: with --profile stage1 the
    # same option runs the stage-1 emulator steps N at once after the quick checks (scripts/gate_stage1.py)
    p.add_argument("--jobs", type=int, default=int(os.environ.get("DNFW_GATE_JOBS", "1")), metavar="N",
                   help="the emulator steps N at once (wishes, 2026-12-27: the brick-risk steps, then the rest after "
                        "the unit tests; --profile stage1: after the quick checks), and a step's parts; 1: one after "
                        "another (default; $DNFW_GATE_JOBS)")
    p.add_argument("--mem-gb", type=float, default=float(os.environ.get("DNFW_GATE_MEM_GB", "0")),
                   help="with --jobs: the steps' (and parts') measured peaks (gate_times.json) running at once stay "
                        "under this; 0: no bound ($DNFW_GATE_MEM_GB)")
    p.add_argument("--list", action="store_true", help="print the steps' names, in the full run's order")
    p.add_argument("--json", action="store_true", help="with --list: as JSON (scripts/gate_parallel.py reads it)")
    a = p.parse_args()
    a.sharc_py = a.pypy if a.pypy and os.path.isfile(a.pypy) else sys.executable
    a.coupled_py = a.pypy if a.pypy and os.path.isfile(a.pypy) else a.venv

    if a.list:
        rows = step_rows()
        if a.json:
            print(json.dumps(rows))
            return 0
        print("  the full run's order          expected   limit   peak  (the farm; scripts/gate_times.json)")
        for r in rows:
            print(f"  {r['id']:28s} {r['expect_s']:6d} s {r['limit_s']:6d} s {r['mem_gb']:4.1f} GB  {r['name']}")
        par = sorted((r for r in rows if r["reused"]), key=lambda r: -r["expect_s"])
        print("\n  scripts/gate_parallel.py's order (each step alone, longest first; then ONE full run, which reuses "
              "them):\n  " + ", ".join(f"{r['id']} {r['expect_s']}" for r in par))
        print("\n  (a SHARC runner step's own name, e.g. chords, names its part; 'sharc' names them all, 'mnm' its "
              "parts)")
        return 0
    if a.stock is None or a.build is None:
        p.error("the stock .syx and the build are required")
    if a.profile == "stage1":                   # 2026-11-25 (the User): Multitone stage 1's own profile
        import gate_stage1
        return gate_stage1.main(a)
    only = resolve_only(a.only) if a.only is not None else None
    if only is not None and not only:
        p.error("--only names no step")

    def wanted(sid):
        return only is None or sid in only

    if "DT2_SECTIONS" not in os.environ:
        print("DT2_SECTIONS must point at stock 1.11's extracted sections.\n\nDO NOT FLASH.")
        return 2

    build_bytes = read_image(a.build)
    sha = hashlib.sha256(a.build.read_bytes()).hexdigest()
    work = pathlib.Path(tempfile.mkdtemp(prefix="ship_gate_", dir=ROOT / "out"
                                         if (ROOT / "out").is_dir() else None))
    logs = work / "logs"
    logs.mkdir()
    # 2026-11-16 (the combined build 7f7e7d6c, EXCEPTION at every boot): every chunk this tree's build
    # places in RAM, for the RAM guard in every emulator step (emulib/ramguard.py)
    try:
        sys.path.insert(0, str(HERE))
        from emulib import ramguard as _rg      # noqa: PLC0415
        _rows = _rg.build_rows(load(build_bytes).container.find(3).unpack())   # with the image's own chunks
        _rg.chunks_file(_rows, work / "ramguard.json")
        RAMGUARD["rows"] = str(work / "ramguard.json")
        print("  RAM guard: " + ", ".join(f"{r['load']:#010x}+{len(r['code']) // 2:,} B" for r in _rows), flush=True)
    except Exception as e:                      # noqa: BLE001 -- an unguarded emulator step is a failed one
        RAMGUARD["error"] = f"{type(e).__name__}: {e}"
    print(f"ship gate: {a.build.name}\n  sha256 {sha}\n  work {work}\n"
          + (f"  ONLY: {', '.join(sorted(only))} (a partial run: never a gate pass)\n" if only is not None else ""),
          flush=True)
    results: dict[str, str] = {}

    known: dict[str, str] = {}                 # FEATURE_STEPS that failed: recorded, printed, not blocking

    def gate(name, ok, detail, feature=False):
        if not ok and feature and feature_only(detail):
            results[name] = "KNOWN ISSUE (a feature step: does not block): " + detail
            known[name] = detail
            print(f"[KNOWN ISSUE] {name}: {detail}\n  (a feature step, FEATURE_STEPS: recorded, does not block)\n",
                  flush=True)
            return
        results[name] = ("PASS: " if ok else "FAIL: ") + detail
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}\n", flush=True)
        if not ok:
            raise Stop(name)

    reused: dict[str, str] = {}
    setup_mods: set[str] = set()                # the repository's modules once the setup is done

    def cached(name, cmds, body, own=None, feature=False, step=None, defer=None):
        """A long step: reused if a pass with these commands read nothing that has changed
        since (gate_cache); else BODY(trace) -> (ok, detail), and a pass is kept. OWN: the
        files the step's verdict reads (v0.28, the SHARC runner's: gate_sharc.py), else
        all of this script's own inputs. FEATURE (2026-12-19): a feature step that failed, recorded as a known
        issue, is the same failure while nothing it read has changed: it is reported again from its record
        (gate_cache, under FAILED_AS), never as a pass, and runs again as soon as one input differs.
        STEP (2026-12-27): the step's id, kept in its record (scripts/gate_affected.py). DEFER (a list, --jobs): the
        record is not stored yet; a call that stores it is appended, made once the steps run beside it are known
        not to have touched its files (emu_parallel)."""
        # v0.91: the scripts a step's commands run are its inputs too. The tracer starts inside the interpreter,
        # after it has opened the script it was given, so a step's own script (the SHARC runner's
        # sharc_waverider_m5.py among them) was never traced: an edit to it reused the old pass. The marker in
        # the key retires every record made without them
        key = [gate_cache.norm_cmd(c, work) for c in cmds] + [["inputs: argv scripts (v0.91)"]]
        argv_files = gate_cache.argv_inputs(cmds, ROOT, work)    # (2026-12-15: never a step's --out file)
        rec = gate_cache.lookup(ROOT, name, key, work)
        if rec and any(rec["inputs"].get(k) != v for k, v in argv_files.items()):
            rec = None                          # (a record that holds a script but not as it is now)
        if rec:
            reused[name] = rec["date"]
            print(f"  (reused: the pass of {rec['date']}, build {rec['build'][:12]}; its "
                  f"{len(rec['inputs'])} inputs are byte-identical now)", flush=True)
            return True, rec["detail"] + " [reused: no input changed]"
        if feature:
            bad = gate_cache.lookup(ROOT, name + FAILED_AS, key, work)
            if bad and not any(bad["inputs"].get(k) != v for k, v in argv_files.items()):
                reused[name + FAILED_AS] = bad["date"]
                print(f"  (the same failure as {bad['date']}, build {bad['build'][:12]}; its "
                      f"{len(bad['inputs'])} inputs are byte-identical now)", flush=True)
                return False, bad["detail"] + " [the recorded failure: no input changed]"
        tdir = work / "traces" / "".join(c if c.isalnum() else "_" for c in name)
        LOWTRAP.pop(threading.get_ident(), None)
        ok, detail = body(tdir)
        wild = LOWTRAP.pop(threading.get_ident(), None)
        if wild:                                # v0.46: whatever the step found, a wild read fails it
            ok, detail = False, ("a read below 0x40000000 by our code (the v0.44 freeze's kind), or a write into "
                                 "the C chunk's code or rodata (emulib/codeguard.py), or a change by anyone but "
                                 "our loader to a chunk the build placed in RAM (emulib/ramguard.py), or a bad free "
                                 "(the USB MULTI crash's kind, emulib/heaptrap.py): "
                                 + "; ".join(wild))
        if ok or (feature and feature_only(detail)):
            # v0.38: this script's own inputs are the same in a full run and an --only run: the
            # whole setup runs in both, and nothing after it may import a module of ours
            late = repo_modules() - setup_mods
            if own is None and late:
                return False, (f"ship_gate imported {sorted(late)} after its setup: its own inputs would "
                               "differ between a full and an --only run; import it in the setup")
            ins = gate_cache.inputs(tdir, work, logs)
            ins.update(own_inputs(own))
            ins.update(argv_files)
            rec = (ROOT, name if ok else name + FAILED_AS, key, ins, detail, sha)
            if defer is None:
                gate_cache.store(*rec, step=step)
            else:
                defer.append(lambda rec=rec: gate_cache.store(*rec, step=step))
        shutil.rmtree(tdir / gate_cache.PYCACHE, ignore_errors=True)   # the step's own byte-code and temporary
        shutil.rmtree(SCRATCH.pop(str(tdir), ""), ignore_errors=True)  # files (run()), after its inputs are hashed
        return ok, detail

    plan: dict[str, tuple] = {}                 # the ColdFire emulator steps, run in EMU's order

    def later(sid, gname, cname, cmds, body):
        assert EMU_ID.get(gname) == sid, (sid, gname)
        plan[sid] = (gname, cname, cmds, _frozen(body))

    def emu_parallel(sids, stop):
        """--jobs N > 1 (2026-12-27, the gate-cut plan D; the stage-1 profile's way, scripts/gate_stage1.py
        run_parallel): the emulator steps SIDS side by side, at most N at once, the longest first (gate_times.json:
        expected time and memory peak, --mem-gb bounding the peaks at once), each through cached() exactly as one
        after another (the same commands, reuse, RAM guard, wild-read traps). Steps that name the same new file under
        the work folder run one after another in one group (emu_units). A failure (a blocking one: a feature step's
        known issue does not stop) or STOP() starts no new step; the running ones end. Then every verdict goes to
        gate() in the gate's order, so the first failure in that order stops the gate as a serial run would. A file
        written by one step and touched by a step of another group fails the gate (trace_clashes), and those steps'
        records are not kept. The others' records are kept once every step has ended."""
        if not sids:
            return
        times = json.loads((HERE / "gate_times.json").read_text())   # (the schedule only: no verdict reads it)

        def tm(sid, k):
            return float(times["steps"].get(sid, times["default"])[k])
        units = emu_units([(sid, plan[sid][2]) for sid in sids], work)
        verdicts: dict[str, tuple[bool, str, bool]] = {}
        keep: dict[str, list] = {}
        t0 = time.monotonic()
        print(f"  --jobs {a.jobs}: {len(sids)} emulator steps in {len(units)} groups, at most {a.jobs} at once, the "
              f"longest first" + (f", their memory peaks under {a.mem_gb:g} GB" if a.mem_gb > 0 else ""), flush=True)

        def one_unit(k):
            for sid in units[k]:
                gname, cname, cmds, body = plan[sid]
                feat = sid in FEATURE_STEPS
                keep[sid] = []
                s0 = time.monotonic()
                try:
                    ok, detail = cached(cname, cmds, body, feature=feat, step=sid, defer=keep[sid])
                except Exception as e:          # (any error: a step that cannot run has failed)
                    ok, detail = False, f"could not run: {type(e).__name__}: {e}"[:600]
                verdicts[sid] = (ok, detail, feat)
                print(f"  [{len(verdicts)}/{len(sids)}] {sid}: {'PASS' if ok else 'FAIL'} "
                      f"({time.monotonic() - s0:.0f} s)", flush=True)
                if not ok and not (feat and feature_only(detail)):
                    return True
            return False
        run_pool(list(range(len(units))), one_unit, a.jobs, a.mem_gb,
                 peak=lambda k: max(tm(sid, "mem_gb") for sid in units[k]),
                 expect=lambda k: sum(tm(sid, "expect_s") for sid in units[k]), stop=stop)
        print(f"  --jobs {a.jobs}: {len(verdicts)} of {len(sids)} steps ran or were reused, wall "
              f"{time.monotonic() - t0:.0f} s", flush=True)
        ignore = [str(logs)]
        scratch = os.path.join(tempfile.gettempdir(), "gs-")   # (each step's own, run())
        touched = {}
        for sid in verdicts:
            if sid in reused or plan[sid][1] + FAILED_AS in reused:
                continue                        # (reused: it ran nothing here)
            tdir = work / "traces" / "".join(c if c.isalnum() else "_" for c in plan[sid][1])
            touched[sid] = trace_touches(tdir, ignore + [str(tdir)], scratch)
        clash = trace_clashes(units, touched)
        bad = {x for c in clash for x in c[:2]}
        for sid, calls in keep.items():
            if sid not in bad:
                for c in calls:
                    c()
        for sid in sids:                        # the gate's order, whatever order they ended in
            if sid in verdicts:
                ok, detail, feat = verdicts[sid]
                gate(plan[sid][0], ok, detail, feature=feat)
        if clash:
            gate("steps run side by side (--jobs)", False,
                 "; ".join(f"{x} and {y} both touched {f}" for x, y, f in clash[:6])
                 + ": their verdicts do not hold, their records are not kept; run them with --jobs 1")
        missing = [sid for sid in sids if sid not in verdicts]
        if missing and not stop():
            gate(plan[missing[0]][0], False, "not run")

    sharc = None
    sharc_box: list = []                        # (ok, detail) of each SHARC part as it ends
    sharc_want: list = []

    def sharc_failed():
        """a SHARC part has failed: stop now, not after the ColdFire steps"""
        bad = [d for ok, d in list(sharc_box) if not ok]
        if bad:
            gate("SHARC runner", False, bad[0])

    try:
        # setup: everything below runs in a full run and in an --only run alike (the build
        # read, its sections written, every step's commands made), so a step's commands and
        # this script's own inputs are the same in both
        stock = load(read_image(a.stock))
        built = load(build_bytes)
        sec3 = built.container.find(3).unpack()
        stock3 = stock.container.find(3).unpack()
        stock7 = stock.container.find(7).unpack()
        sec7 = built.container.find(7).unpack()
        bdir = work / "build"
        bdir.mkdir()
        (bdir / "section_3_MAIN_OS.bin").write_bytes(sec3)
        (work / "stock_section_3_MAIN_OS.bin").write_bytes(stock3)
        dsp_changed = sec7 != stock7
        want7 = dsp.section7(stock7) if dsp_changed else None
        import gate_sharc                       # noqa: PLC0415
        import gate_snapshot                    # (the build's own UI snapshot: imported in the setup, as every input)
        import gate_playhead                    # noqa: PLC0415 (samplist's playhead verdict; its control runs it too)
        import slides_stock                     # noqa: PLC0415 (slides' stock comparison, 2026-11-20)
        from dnfw.mods import waverider as W    # noqa: PLC0415
        lay = W.SPEC.get("layout", {})

        # 1. preflight
        if wanted("preflight"):
            ok, text = safety.report(safety.preflight(stock, build_bytes))
            (logs / "preflight.log").write_text(text)
            gate("preflight", ok, "bootstrap/updater/meta/Outbox untouched, signature, DSP size"
                 if ok else text[-600:])
        # v0.33: the ColdFire code the build carries is what csrc/ compiles to now (v0.33's
        # first builds carried a waverider_code.json older than three C fixes, and the gate's
        # emulator steps tested the old code; scripts/gen_waverider_code.py --check)
        # 2026-11-16 (7f7e7d6c: EXCEPTION at every power-on, the stamp at 0x46708000 under stock 1.12's
        # +Drive bounce buffer): every chunk this build places, and every RAM area it uses, clear of the RAM
        # stock 1.12 writes (dnfw.mods.stockram: the bounce buffer's reach and the measured map). A chunk
        # counts when its bytes are in this build's MAIN OS (a NOBOOT build has no stamp).
        if wanted("rammap"):
            from dnfw.mods import Extent as _Ext, RAM as _RAM_SEC, stockram   # noqa: PLC0415
            _ext = []                           # what the loader places: every CODE chunk in this image's area
            if len(sec3) > platform.STOCK_LENGTH:
                _blob = sec3[platform.STOCK_LENGTH:]
                _total, _count = struct.unpack_from(">II", _blob, 4)
                for _i in range(_count):
                    _off, _n = struct.unpack_from(">II", _blob, 16 + 12 * _i)
                    if _blob[12 + 12 * _i:16 + 12 * _i] == area.CODE:
                        _c = area.CodeChunk.unpack(_blob[_off:_off + _n])
                        _ext.append(_Ext(_RAM_SEC, _c.load, len(_c.image) + _c.bss,
                                         f"the image's code chunk at {_c.load:#010x} ({len(_c.image):,} B + {_c.bss:,} B BSS)"))
            _rows = json.loads((work / "ramguard.json").read_text()) if RAMGUARD.get("rows") else []
            _content = {(r["load"], len(r["code"]) // 2) for r in _rows}
            _ext += [e for e in stockram.ours() if (e.start, e.length) not in _content]   # its run-time areas
            _bad = stockram.clashes(_ext)
            gate("our RAM clear of what stock 1.12 writes", not _bad,
                 "; ".join(_bad)[:900] if _bad else
                 f"{len(_ext)} chunks (the image's area) and run-time areas (this tree's), none in the "
                 f"{len(stockram.stock_ranges())} ranges stock 1.12 writes (the bounce buffer, the measured map)")

        if wanted("code-fresh"):
            rc_c, out_c = run("code fresh", [sys.executable, "scripts/gen_waverider_code.py", "--check"], logs,
                              env={"PYTHONPATH": str(ROOT / "src")})
            gate("ColdFire code current", rc_c == 0, out_c.strip()[-400:])
            rc_k, out_k = run("code fresh (SAFE MODE)", [sys.executable, "scripts/gen_safemode_code.py", "--check"], logs,
                              env={"PYTHONPATH": str(ROOT / "src")})   # 2026-11-21: the kernel chunk is the sources'
            gate("SAFE MODE's kernel code current", rc_k == 0, out_k.strip()[-400:])
            # 2026-11-27 (guest-hang, cause A): every soft reset of ours (RCR SOFTRST, 0xEC090000) in csrc/ comes after
            # mt1_panel_quiet in its function: the panel link quiet, as stock's own reset waits (its own samples first)
            rc_q, out_q = run("reset quiet", [sys.executable, "scripts/check_panel_quiet.py"], logs)
            gate("every soft reset quiets the panel link first", rc_q == 0, out_q.strip()[-400:])
            # 2026-11-28 (docs/design/multitone/nobs2.md 2.4, option D): Multitone's early +Drive driver can only read
            # the card (code-fresh above ties the built chunks to these sources)
            rc_e, out_e = run("early read only", [sys.executable, "scripts/check_early_readonly.py"], logs)
            gate("the early +Drive driver never writes the card", rc_e == 0, out_e.strip()[-400:])
            # v0.91: the DSP objects too. The laptop's gate runs these generators (the bench's gate.yml, in this
            # order) before it builds, so a stale committed object would make its gated file differ from a plain
            # apply of the commit. Each generator runs here; a changed object fails the step (the tree then holds
            # the fresh objects: commit them and build again)
            objs = sorted([*(ROOT / "csrc/waverider/sharc").glob("*.asm"), *(ROOT / "csrc/waverider/sharc").glob("*.json"),
                           ROOT / "src/dnfw/waverider/sharc_code.json", ROOT / "src/dnfw/voicechain/live.json"])
            before = {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in objs if f.is_file()}
            gens = [[sys.executable, f"scripts/gen_{g}_asm.py"] for g in ("ampsw", "cmp3", "fdn8", "inserts", "perc", "ping", "smp", "xdly")]   # (cz, gran and rings are retired: they no longer run)
            if switches.recorded("DN2_CHAIN"):   # our voice chain (dnfw.switches): ping.asm's last JUMP goes to it
                gens.insert(0, [sys.executable, "scripts/gen_voicechain.py"])
            gens.append([sys.executable, "scripts/gen_waverider_sharc.py", "--assemble"])
            gens.append([sys.executable, "scripts/gen_mbx.py"])      # 2026-12-09: the debug monitor's peek follows smp.asm's labels (it went stale once in the v0.91 merge)
            # 2026-12-15 (lamp-syn): the 2.0 loader too (ldrl1, ldr2, ldr, ldrb and PERC's library, to their fixpoint): ldr2
            # holds lou.blocks(), which PERC's object decides; a stale ldr2 made wr_ld refuse every LOAD and passed this step
            gens.append([sys.executable, "scripts/gen_loader.py"])
            rc_g, out_g = 0, ""
            for g in gens:
                rc1, o1 = run("dsp fresh", g, logs, env={"PYTHONPATH": str(ROOT / "src")})
                rc_g, out_g = rc_g or rc1, out_g + o1
            changed = [str(f.relative_to(ROOT)) for f in objs if f.is_file() and
                       before.get(f) != hashlib.sha256(f.read_bytes()).hexdigest()]
            gate("DSP objects current", rc_g == 0 and not changed,
                 "every generator gives the committed object" if rc_g == 0 and not changed else
                 (f"stale, now regenerated: {changed}" if changed else out_g.strip()[-400:]))
        # and the file under test is what this tree builds, byte for byte (so every step below
        # tests these sources, not an older build of them)
        if wanted("rebuild"):
            rb = work / "rebuilt.syx"
            # 2026-11-14 (main: the 1.12 gate's blind spots): every 1.12 build is NOBOOT (scripts/noboot.py: stock's
            # intro, no stamp), so an image without the boot screen is rebuilt the NOBOOT way; still byte for byte
            from dnfw.mods import SHIPPED            # noqa: PLC0415  (waverider, lfowaves: the patcher's own list)
            from dnfw.mods import waverider as Wr   # noqa: PLC0415
            nb = hasattr(Wr, "_boot") and not has_bootscreen(sec3)
            pre = f"import sys; sys.path.insert(0, {str(HERE)!r}); import noboot; noboot.install(); " if nb else ""
            mods_ = [x for mid in SHIPPED for x in ("--mod", mid)]
            rc_b, out_b = run("rebuild", [sys.executable, "-c", pre + "from dnfw.cli.main import main; main()", "mods",
                                          "apply", a.stock, *mods_, "-o", rb], logs,
                              env={"PYTHONPATH": str(ROOT / "src")})
            same_b = rc_b == 0 and rb.exists() and read_image(rb) == build_bytes
            how = "dnfw mods apply (NOBOOT, scripts/noboot.py)" if nb else "dnfw mods apply"
            gate("the build is this tree's", same_b, f"{how} here gives the same file, byte for byte"
                 if same_b else (f"it differs from {how}: rebuild it from this tree" if rc_b == 0 else out_b[-400:]))

        # 2 + 3. the DSP program
        if dsp_changed:
            if wanted("dsp-identity"):
                same = sec7 == want7
                gate("DSP identity", same, "section 7 is exactly dsp.section7(stock), the image "
                     "the SHARC gate runs" if same else "section 7 is not what the SHARC gate "
                     "tests; its result would not apply to this file")
            # v0.32: the hardware rules no emulator sees (complex-ping's hwrules.py, from a
            # checkout of his digitone-2-modding-skill beside this repository): our code and
            # round each patch, against the stock image's own
            if wanted("hwrules"):
                skill = ROOT.parent / "digitone-2-modding-skill"
                rc, out = run("hwrules", [sys.executable, "scripts/gate_hwrules.py", a.stock, a.build, skill], logs,
                              env={"PYTHONPATH": "src"})
                gate("DSP hardware rules", rc == 0 and "PASS:" in out, out.strip().splitlines()[-1] if out.strip() else
                     "gate_hwrules.py printed nothing")
                # 2026-12-19: and every genie's code, which is in no build's section 7 (a lamp brings it)
                rc, out = run("hwrules-units", [sys.executable, "scripts/gate_hwrules_units.py", a.stock, a.build, skill], logs,
                              env={"PYTHONPATH": "src"})
                gate("DSP hardware rules, the genies", rc == 0 and "PASS:" in out, out.strip().splitlines()[-1]
                     if out.strip() else "gate_hwrules_units.py printed nothing")
                # 2026-11-21 (docs/guides/tools/selas-encoding.md, "the corpus"): every multifunction word of ours is the
                # instruction its generator meant, in the build's own bytes, read by digikit and by selmap
                rc, out = run("mfcheck", [sys.executable, "scripts/gate_mf.py", a.build, a.digikit_sharc], logs,
                              env={"PYTHONPATH": "src"})
                gate("DSP multifunction words", rc == 0 and "PASS:" in out,
                     out.strip().splitlines()[-1] if out.strip() else "gate_mf.py printed nothing")
            # v0.25: beside the ColdFire steps (its own core); v0.38: started after the unit
            # tests, its verdict looked at after each ColdFire step and taken at the end
            # v0.28: the step is scripts/gate_sharc.py's; its reuse record holds what the
            # runner read and that file, not this script or the ColdFire's artefacts
            sharc_want[:] = [p for sid, p in sharc_ids().items() if wanted(sid)]

            def sharc_thread():
                # v0.28: in parts (gate_sharc.parts: together the runner's default steps), each
                # cached on its own; the verdict is every part's
                try:
                    for steps in sharc_want:
                        cmd = gate_sharc.command(a.stock, a.digikit_sharc, steps, "part_" + "_".join(steps),
                                                 python=a.sharc_py)

                        def body(tdir, cmd=cmd, steps=steps):
                            rc, out = run(f"sharc_m5_{'_'.join(steps)}", cmd, logs, trace=tdir)
                            return gate_sharc.verdict(rc, out)
                        ok, detail = cached(f"SHARC runner: {','.join(steps)}", [cmd], body, own=gate_sharc.OWN,
                                            step="sharc:" + "+".join(steps))
                        sharc_box.append((ok, f"{','.join(steps)}: {detail}"))
                        print(f"  (SHARC runner, {','.join(steps)}: {'PASS' if ok else 'FAIL'})", flush=True)
                        if not ok:
                            break
                except Exception as e:          # noqa: BLE001
                    sharc_box.append((False, f"the runner did not run: {e}"))
        else:
            results["DSP identity"] = results["SHARC runner"] = "n/a: section 7 is stock"
            if only is not None and any(s.startswith("sharc:") or s in ("dsp-identity", "hwrules") for s in only):
                print("  (section 7 is stock: the DSP steps do not apply)", flush=True)

        # v0.30: a check keyed on a C symbol must not be skipped because the symbol never
        # reached the layout (6k was, once: smp_machine_commit was linked but not listed)
        # (v0.38: before the emulator steps; it reads only the C and the layout)
        if wanted("symbols"):
            # (2026-12-13) os.walk follows csrc/multitone, mtdata, devtest: symlinks into the Multitone kit (third_party/multitone),
            # which rglob does not enter
            csrc_text = "".join(f.read_text() for f in sorted(pathlib.Path(d, n) for d, _, ns in os.walk(ROOT / "csrc", followlinks=True) for n in ns) if f.suffix == ".c")
            for sym, what in (("smp_question_up", "stock questions and held keys (ColdFire)"),
                              ("smp_machine_commit", "SAMP kept across sample machines (ColdFire)"),
                              ("smp_knob_at", "FUNC + turn (ColdFire)"),
                              ("smp_pl_on", "per-project pools (ColdFire)"),
                              ("smp_pl_puts", "reading back over the sample link (ColdFire)"),
                              ("msel_draw", "MACHINE SEL in two columns (ColdFire)"),
                              ("ls_commits", "LIVE SELECT (ColdFire)"),
                              ("as_mask", "AMP ON/OFF on the drum machines: H on the AMP page, the field, the DSP's mask (ColdFire)"),
                              ("jmp_on", "DIRECT JUMP (ColdFire)"),
                              ("tn_retune", "microtuning: KB SETUP's TUNE, the TUNING page, the frame's retune (ColdFire)"),
                              ("tn_poll", "microtuning: each project's tuning record (ColdFire)"),
                              ("slc_fold_n", "slice keys in order, KEYBOARD folded in C chromatic (ColdFire)"),
                              ("slc_live_sends", "SLICE editor: live edits, zero-crossing snap, deep zoom, a played slice picked (ColdFire)")):
                if re.search(rf"\b{sym}\b", csrc_text) and sym not in lay:
                    gate(what, False, f"{sym} is in the C but not in the layout: the check cannot run")
            # 2026-12-05 (the USB MULTI power-on crash, QA): stock returns in d0, but m68k gcc
            # reads a returned pointer from a0, so a stock routine cast to a function returning a
            # pointer hands back whatever a0 held (operator new: the heap's own state). None may be
            # declared so in csrc: return u32 and cast the value.
            ptr_ret = re.compile(r"\(\s*(?:const\s+)?[A-Za-z_]\w*(?:\s+[A-Za-z_]\w*)*\s*\*+\s*\(\s*\*\s*\)"
                                 r"\s*\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\)\s*\(?\s*(0x4[0-9A-Fa-f]{7}u?|[A-Za-z_]\w*)")
            # (v0.95, RIFT v0.54's ac36c46e4: each file's text with its whitespace folded, so a cast split over lines
            # is seen; a function pointer among the arguments; any address name; and no typedef of a pointer-returning
            # function pointer, the cast's other spelling)
            ptr_tdef = re.compile(r"typedef\s+(?:const\s+)?[A-Za-z_]\w*(?:\s+[A-Za-z_]\w*)*\s*\*+\s*\(\s*\*\s*(\w+)\s*\)\s*\(")
            # (v0.95 merge, 2026-12-11: such a typedef is refused where a stock routine can reach it: a cast to its
            # name, or a variable of it set to an address. Our popups' name and icon callbacks (wpop_name_fn,
            # msel_icon_fn, ...) are typedefs of this form that only ever hold our own gcc-built functions, passed
            # by name: caller and callee agree on a0, and no cast or address ever goes into them)
            ptr_tdef_use = r"\(\s*NAME\s*\)|\bNAME\s+\w+[^;=]*=\s*\(?\s*(?:0x4[0-9A-Fa-f]{7}|[A-Z][A-Z0-9_]*\b)"
            texts = {f: re.sub(r"\s+", " ", f.read_text(errors="replace"))
                     for f in sorted(pathlib.Path(d, n) for d, _, ns in os.walk(ROOT / "csrc", followlinks=True) for n in ns) if f.suffix in (".c", ".h")}   # (kit symlinks: as above)
            reach = {m.group(1) for text in texts.values() for m in ptr_tdef.finditer(text)
                     if any(re.search(ptr_tdef_use.replace("NAME", m.group(1)), t) for t in texts.values())}
            bad = [f"{f.relative_to(ROOT)}: {m.group(0)[:120]}"
                   for f, text in texts.items()
                   for m in (*ptr_ret.finditer(text), *(m for m in ptr_tdef.finditer(text) if m.group(1) in reach))]
            if bad:
                gate("symbols: no stock routine declared as returning a pointer (it returns in d0)", False,
                     "; ".join(bad[:6]))
            results["symbols"] = ("PASS: every C-keyed check has its symbol in the layout; "
                                  "no stock routine declared as returning a pointer")
            print("[PASS] symbols: every C-keyed check has its symbol in the layout; "
                  "no stock routine declared as returning a pointer (it returns in d0)\n", flush=True)

        # 2026-12-12 (stage 2, the User's Q3): lamps fit only the base key they name until the ABI freeze, so every change
        # of the key (the tables' checksum) is a new lamp ABI version, appended to lamp_abi.json (plugins.md 5). From 1.0
        # (plugins.md 12, 2026-12-22) the tree's imports, fields, pool pins and sites are the last entry's (abi1.problems)
        if wanted("abi"):
            from dnfw.waverider import lamp as _lamp
            from dnfw.inserts import design as _insd           # (2.0 stage 3 item 2) the DSP service table
            key = _lamp.base_key()
            bad = _lamp.abi_problems(key, _insd.ABI_DSP)
            if bad:
                gate("abi: the base's lamp ABI record", False, "; ".join(bad)[:900])
            ver = "%d.%d" % _lamp.abi()
            what = f"base key {key:#010x}" + ("" if _lamp.abi()[0] < 1 else ", the imports, the blocks' fields, the pool's "
                                                "pins, the sites, the formats and the contract")
            if _lamp.abi()[0] >= 1:
                # (2026-12-22, the left-out import word) every lamp the release ships, packed here, held to --check-lamp: it
                # loads on this build and every unit's import words cover every base reference its assembly makes
                rel = subprocess.run([sys.executable, str(ROOT / "scripts/abi_entry.py"), "--check-release"],
                                     capture_output=True, text=True, cwd=ROOT)
                print(rel.stdout[-3000:], flush=True)
                if rel.returncode:
                    gate("abi: every lamp of the release loads here, every reference imported", False,
                         (rel.stdout + rel.stderr)[-900:])
                what += f", the release's {rel.stdout.count(': OK')} lamps complete (abi_entry.py --check-release)"
            results["abi"] = (f"PASS: lamp ABI {ver}, {what}, DSP services {list(_insd.ABI_DSP)}: the record's last entry")
            print(f"[PASS] abi: lamp ABI {ver}, {what}, DSP services {list(_insd.ABI_DSP)}: the record's last entry "
                  "(lamp_abi.json; 1.x: dnfw.waverider.abi1)\n", flush=True)

        # (plugins.md 12.3 F, 2026-12-22; 2.1's meaning, the User 2026-12-25: "refuse. wrong abi") the lamps earlier releases
        # published share the +Drive with this build's: each of another lamp ABI is skipped quietly (LS_OTHER, never an
        # error), this build's own lamps all load whole beside them, and one of this build's ABI from an earlier release
        # loads whole alone (scripts/abi_old.py). Until 2.2.0 this text still said 2.0's "they load here"
        if wanted("abi-old"):
            old = subprocess.run([sys.executable, str(ROOT / "scripts/abi_old.py")], capture_output=True, text=True, cwd=ROOT)
            print(old.stdout[-2000:], flush=True)
            last = (old.stdout.strip().splitlines() or ["(no output)"])[-1]
            if old.returncode:
                gate("abi-old: earlier releases' lamps beside this build's", False, (old.stdout + old.stderr)[-900:])
            results["abi-old"] = last
            print(f"[PASS] abi-old: {last}\n", flush=True)

        # 4. ColdFire instruction set
        # (va, offset of its image in sec3, length) for every CODE chunk, from the
        # area's own directory -- the same table the loader reads.
        code_chunks = []
        if len(sec3) > platform.STOCK_LENGTH:
            blob = sec3[platform.STOCK_LENGTH:]
            total, count = struct.unpack_from(">II", blob, 4)
            for i in range(count):
                cid = blob[12 + 12 * i:16 + 12 * i]
                off, n = struct.unpack_from(">II", blob, 16 + 12 * i)
                if cid != area.CODE:
                    continue
                chunk = area.CodeChunk.unpack(blob[off:off + n])
                code_chunks.append((chunk.load, platform.STOCK_LENGTH + off + 16,
                                    len(chunk.image), chunk.image))
        for va, at, n, image in (code_chunks if wanted("coldfire") else []):
            if va == _pages.MDUI_LOAD:           # 2026-12-25: its place moves with the C's room, so its bytes are checked too
                from dnfw.md import ui as _md_ui
                gate("ColdFire: the chunk not scanned as code is the Machinedrum's screen graphics", image == (_g := _md_ui.blob()) + bytes(-len(_g) % 4),
                     f"{len(image)} bytes at {va:#x}, dnfw.md.ui.blob()'s, zeros to a multiple of 4")
            if va in DATA_ONLY:
                results[f"ColdFire: chunk {va:#x}"] = f"n/a: {DATA_ONLY[va]}"
                print(f"[n/a ] ColdFire: chunk {va:#x}: {DATA_ONLY[va]}\n", flush=True)
                continue
            spans = code_ranges().get(va, [(va, va + len(image))])
            if va == safemode_code()[0]:
                ok, detail = sm_head_ok(image, va)
                gate(f"ColdFire: SAFE MODE's head (the {SM_HEAD_BYTES} bytes not scanned) is its head", ok, detail)
                # its negative controls: a wrong magic, and a live pointer outside the chunk, each fail the head check
                bad_magic = b"XMK1" + image[4:]
                bad_live = image[:20] + struct.pack(">I", va + len(image)) + image[24:]
                c1, c2 = sm_head_ok(bad_magic, va)[0], sm_head_ok(bad_live, va)[0]
                gate("ColdFire: SAFE MODE's head check control ('XMK1'; the live pointer past the chunk: each refused)",
                     not c1 and not c2, f"'XMK1' {'refused' if not c1 else 'ACCEPTED'}, live {va + len(image):#x} "
                     f"{'refused' if not c2 else 'ACCEPTED'}")
            for lo, hi in spans:
                if not (va <= lo < hi <= va + len(image)):
                    gate(f"ColdFire: chunk {va:#x}", False,
                         f"recorded code range {lo:#x}..{hi:#x} is outside the chunk")
                f = work / f"code_{lo:08x}.bin"
                f.write_bytes(image[lo - va:hi - va])
                rc, out = run(f"coldfire_{lo:08x}", [sys.executable, "scripts/check_coldfire.py",
                                                     f, "--base", hex(lo)], logs)
                gate(f"ColdFire: code {lo:#x}..{hi:#x}", rc == 0, "no scale-8 addressing, no FPU instruction, no tas"
                     if rc == 0 else out[-800:])
            if va == safemode_code()[0]:
                end = va + len(image)
                note = (f"SAFE MODE's unpatch table {safemode_code()[1]:#x}..{end:#x}: appended data that never "
                        f"executes (stock 1.12's bytes the kernel copies)")
                results[f"ColdFire: chunk {va:#x} table"] = f"n/a: {note}"
                print(f"[n/a ] ColdFire: {note}\n", flush=True)
                ok, detail = sm_control(image, va, work, logs)
                gate("ColdFire: SAFE MODE control (a scale-8 store planted in the kernel fails the scan)", ok, detail)
        # (2.2.0, POOL22) our lamps' ColdFire modules (dnfw.waverider.cfparts): built for this build's CF key as each lamp
        # carries it, checked as the power-on loader checks it, and its code (the link's [__image_start, __text_end), at
        # the pool's start) under the same scan as the chunks' code
        if wanted("coldfire") and "cf_chain" in lay:
            from dnfw.waverider import cflamp as _cfl, cfparts as _cfp
            for _p in _cfp.PARTS:
                _m, _link = _cfp.build(_p.lamp)
                _why, _ = _cfl.check(_cfl.pack(_m), _cfl.base_key(), _cfl.HOOK_N)
                gate(f"ColdFire: {_p.lamp}'s module checks against this build", not _why,
                     f"{len(_m.image)} B, {len(_m.hooks)} hooks, {len(_m.relocs)} relocations" if not _why
                     else _cfl.WHY_TEXT.get(_why, str(_why)))
                _n = _link["__text_end"] - _link["__image_start"]
                f = work / f"cfmod_{_p.lamp}.bin"
                f.write_bytes(_m.image[:_n])
                rc, out = run(f"coldfire_cf_{_p.lamp}", [sys.executable, "scripts/check_coldfire.py", f,
                                                         "--base", hex(_cfl.POOL)], logs)
                gate(f"ColdFire: {_p.lamp}'s module code ({_n} B)", rc == 0,
                     "no scale-8 addressing, no FPU instruction, no tas" if rc == 0 else out[-800:])
        # each executed range, at its place in MAIN OS's appended area (where the chunk's
        # image sits before the loader copies it): file offset + (start - load)
        if wanted("coldfire"):
            executed = [(at + lo - va, hi - lo) for va, at, n, image in code_chunks if va not in DATA_ONLY
                        for lo, hi in code_ranges().get(va, [(va, va + n)])]
            rc, out = run("coldfire_main", [sys.executable, "scripts/check_coldfire.py",
                                            bdir / "section_3_MAIN_OS.bin", "--base", hex(MAIN_BASE),
                                            "--against", work / "stock_section_3_MAIN_OS.bin"], logs)
            if rc == 2:
                gate("ColdFire: MAIN OS", False, "no objdump: unchecked is not passing")
            hits = [int(h, 16) for h in HIT.findall(out)] if rc else []
            stock_end = MAIN_BASE + len(stock3)
            bad = [h for h in hits if h < stock_end or any(
                MAIN_BASE + at <= h < MAIN_BASE + at + n for at, n in executed)]
            gate("ColdFire: MAIN OS", not bad,
                 f"{len(hits)} hit(s), all in appended data that never executes" if not bad
                 else f"{len(bad)} in executed code, first at {bad[0]:#x}")
            ok, detail = tas_control(work, logs)
            gate("ColdFire: tas control (1.1.1's try_take, planted, is caught)", ok, detail)

        # 4b. v0.41 (docs/plans/ROADMAP.md 1b, docs/design/system/overbridge.md): no byte the build changes lies in an
        # instruction Overbridge's audio path can run (scripts/gate_overbridge.py: from the mode-6
        # packet builder, the USB input to TX, the USB writer, the mode getter, and the audio
        # interrupt up to the link's hook, followed through every branch and call); and the
        # detector's negative control, rooted at a site the build patches, must find it
        # 2026-11-21 (docs/design/system/safe-mode.md): SAFE MODE runs stock 1.12: the kernel is the area's first CODE chunk, its
        # code the sources', and its unpatch table applied to this MAIN OS gives stock 1.12 byte for byte except the
        # two runs the loader is running in; every override site stock under it (scripts/safeboot_table.py)
        if wanted("safeboot-table"):
            rc_sb, out_sb = run("safeboot-table", [a.venv, "-u", "scripts/safeboot_table.py", a.stock, a.build], logs)
            last_sb = out_sb.strip().splitlines()[-1] if out_sb.strip() else ""
            gate("SAFE MODE's table gives stock 1.12", rc_sb == 0 and last_sb.endswith("checks pass"),
                 last_sb if rc_sb == 0 else out_sb[-800:])

        if wanted("overbridge"):
            ob_args = [sys.executable, "scripts/gate_overbridge.py", work / "stock_section_3_MAIN_OS.bin",
                       bdir / "section_3_MAIN_OS.bin"]
            rc_o, out_o = run("overbridge", [*ob_args, "--json", work / "overbridge.json"], logs)
            rc_c, out_c = run("overbridge_control", [*ob_args, "--control", "0x400DB1F6"], logs)
            last = out_o.strip().splitlines()[-1] if out_o.strip() else ""
            good = rc_o == 0 and rc_c == 0 and last.startswith("PASS")
            gate("Overbridge's code untouched", good,
                 last[6:] + " (its negative control found the patched applier)" if good
                 else (out_o[-500:] + " | control: " + out_c[-200:]))

        # 4c. 2026-11-18 (the User: "allow if bit identical yes and add a flag to switch back if needed"): every
        # stocklink site the build edits (csrc/stocklink, DN2_STOCK_LINK_FAST; the only edits the overbridge step
        # allows in Overbridge's path) against the same build with it put back to stock's bytes, under Unicorn:
        # random frames, every USB mode incl. Overbridge's, mode switches, re-installs, every byte and peripheral
        # write, with negative controls (scripts/check_stocklink.py gate). A build without them passes as is.
        if wanted("linkfast"):
            rc_l, out_l = run("linkfast", [a.venv, "-u", "scripts/check_stocklink.py", "gate",
                                           work / "stock_section_3_MAIN_OS.bin", bdir / "section_3_MAIN_OS.bin",
                                           ROOT / "src/dnfw/mods/waverider_code.json"], logs)
            last = out_l.strip().splitlines()[-1] if out_l.strip() else ""
            gate("stock's link passes, the same bytes", rc_l == 0 and last.startswith("PASS"),
                 last[6:] if rc_l == 0 and last.startswith("PASS") else out_l[-800:])

        # 5. boot from reset
        boot_cmd = [a.venv, "-u", "scripts/emu_boot_check.py", bdir / "section_3_MAIN_OS.bin"]
        # v0.37: the build plays the start-up animation (dnfw.bootanim): every frame the stamp
        # shows during the boot, checked bit for bit against his (s!Rwa²'s), all of them shown
        from dnfw.mods import waverider as Wb   # noqa: PLC0415
        # 2026-11-13 (main: the 1.12 gate's blind spots): only when THIS image carries the boot screen, i.e. its intro
        # jumps to the stamp (dnfw.mods.bootscreen.SPEC, this layer's addresses). A NOBOOT build (every 1.12 build:
        # stock's intro, no stamp) has no animation to check: from reset it is held to the boot alone, as stock is
        anim = hasattr(Wb, "_boot") and has_bootscreen(sec3)
        noboot = hasattr(Wb, "_boot") and not anim
        if anim:
            boot_cmd.append("--aniz")

        def boot_body(tdir):
            # 2026-11-16 (7f7e7d6c): from reset with the uncached alias as the same memory, and one stock
            # +Drive read of 64 KiB into an unaligned buffer at power-on (emu_boot_check.bounce_read), from a
            # card whose sectors there read 0xff (erased flash: a Line-F word wherever it lands)
            card = work / "bounce_card.img"
            if not card.exists():
                with open(card, "wb") as f:
                    f.seek(BOUNCE_SECTOR * 512)
                    f.write(b"\xff" * BOUNCE_BYTES)
            rc, out = run("boot_check", boot_cmd, logs, env={"DNFW_CODEGUARD": "1", "DNFW_CARD_IMAGE": str(card),   # remoteui-6
                                                             "DNFW_BOOT_BOUNCE": f"{BOUNCE_SECTOR:#x}:{BOUNCE_BYTES:#x}:{BOUNCE_BUF:#x}"},
                          trace=tdir)
            good = rc == 0 and "booted and drew its UI" in out
            if anim:
                good = good and ", 0 not his" in out
            return good, ("booted and drew its UI, no fault" + ("; the start-up animation's first frame, "
                          "his" if anim else "; a NOBOOT image (stock's intro): no animation" if noboot else "")
                          if good else out[-800:])
        later("boot", "boot from reset", "boot from reset", [boot_cmd], boot_body)

        # 5a. (2026-12-05, the User's cut) SAFE MODE's normal-boot half is gone (csrc/safemode/normal.c keeps only
        # Multitone's probe, bar and healthy report), and the safeboot step with it. Its UI-snapshot environment
        # stays: wsguard runs under it.
        sq_env = {"DT2_MAIN_IMG": str(pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_3_MAIN_OS.bin"),
                  "DNFW_EMU_FLAGS": '{"weakptr": false}'}

        # 5a2. 2026-11-26 (the User: a brick-risk step, blocking, and in the stage-1 profile; csrc/mtdata/boot112.c,
        # docs/design/multitone/shared-data-plan.md 10): Multitone's working-project guard (scripts/emu_wsguard.py). From reset,
        # the +Drive played the whole run: unstamped and own-stamped -> stock reads the image; another firmware's stamp
        # -> held (EMPTY RESET, the image never read, the MRAM request and the power-off bank held back, no write into
        # the banks); hostile stamps and failed reads -> a normal boot. On the UI snapshot: the question opens, YES
        # releases and opens stock's LOAD list, NO releases; the working stamp follows the picked bank; stock's slot
        # write through our exit returns its own result and our code writes only the slot's stamp.
        # 2.2.0 (plan C): a step per part (WSG_STEPS), each its own run of the script with that part only; every part
        # passing is what the one step's PASS was (the script's verdict is the failures of the parts it ran)
        for ws_sid, ws_sel in WSG_STEPS:
            ws_tag = ws_sid.replace(":", "_")
            ws_cmd = [a.venv, "-u", "scripts/emu_wsguard.py", a.stock, a.build, *ws_sel, "--png-dir", work / ws_tag]

            def wsguard_body(tdir, ws_sid=ws_sid, ws_cmd=ws_cmd):
                rc, out = run(ws_sid.replace(":", " "), ws_cmd, logs, env=sq_env, trace=tdir)
                lines = out.strip().splitlines()
                good = rc == 0 and bool(lines) and lines[-1].startswith("PASS")
                return good, ("a foreign working project held: never read, never overwritten, until LOAD / NEW; hostile "
                              "stamps boot normally; the slot write returns stock's result: part "
                              f"{ws_sid.partition(':')[2]}" if good else out[-800:])
            later(ws_sid, EMU_NAMES[ws_sid], ws_sid, [ws_cmd, sorted(sq_env.items())], wsguard_body)

        # 5a3. 2026-12-10 (Multitone's services, csrc/mtdata/services.h; the User: "wishes should understand which version
        # of multitone is installed ... and report an error to the user otherwise"): a SAVE's sample sidecar and USED IN
        # with no Multitone, under stage 1 1.0 (no services), 1.1 (the services of multitone_code.json, under a
        # RAM-guard row) and a broken services chunk: the message once a boot, written only with the services
        # (scripts/emu_wsidecar.py). 2026-12-13 (the User: a Wishes flashed without Multitone keeps the sample record):
        # with Wishes' own engine (dnfw.waverider.cpage SV_OWN) the sidecar is written and USED IN runs in every case,
        # no message, no service called; under 1.1 the cross-check: Wishes' identities and sidecar bytes against stage 1's
        # services and Multitone's reference (conformance/mtkit)
        wsc_cmds = [[a.venv, "-u", "scripts/emu_wsidecar.py", a.stock, a.build, "--case", c,
                     "--json", work / f"wsidecar_{c}.json", "--png-dir", work / f"wsidecar_{c}"]
                    for c in ("alone", "mt10", "mt11", "badcrc")]

        def wsidecar_body(tdir):
            for cmd in wsc_cmds:
                rc, out = run(f"wsidecar {cmd[6]}", cmd, logs, env=sq_env, trace=tdir)
                if rc != 0 or not out.strip().splitlines()[-1].startswith("WSIDECAR PASS"):
                    return False, out[-800:]
            if json.loads((work / "wsidecar_alone.json").read_text()).get("own"):    # 2026-12-13: cpage SV_OWN
                return True, ("Wishes' own engine: under no Multitone, stage 1 1.0, 1.1 and a broken chunk the sidecar "
                              "written (valid by Multitone's reference), USED IN run, no message, no service called; "
                              "1.1: Wishes' identities and sidecar bytes = stage 1's services' = the reference")
            return True, ("no Multitone: 'SIDECAR:NO MULTITONE' / 'USED IN:NO MULTITONE' once; stage 1 1.0: 'NEEDS MT "
                          "1.1' once; a broken chunk: 'MULTITONE DAMAGED'; nothing written; 1.1: the sidecar written, "
                          "no message, the services' chunk never written")
        later("wsidecar", "Multitone's services: a SAVE's sidecar and USED IN under no Multitone, stage 1 1.0, 1.1, a "
              "broken chunk (ColdFire)", "wsidecar", wsc_cmds + [sorted(sq_env.items())], wsidecar_body)

        # 5a0. upstream v0.77 (the pulled v0.73-t1 crashed at start-up on a unit; the emulator maps RAM
        # zeroed, a unit's DRAM powers up with garbage): the same boot with the mod's own RAM
        # (0x46000000..0x48000000) full of seeded random bytes, against stock booted the same way
        bp_cmd = [*boot_cmd, "--poison", "1"]

        def bp_body(tdir):
            rc, out = run("boot_check_poison", bp_cmd, logs, env={"DNFW_CODEGUARD": "1"}, trace=tdir)
            good = rc == 0 and "booted and drew its UI" in out
            if anim:
                good = good and ", 0 not his" in out
            return good, ("booted and drew its UI, no fault, with the mod's RAM (0x46000000..0x48000000) full "
                          "of garbage at power-on (stock booted the same way)" if good else out[-800:])
        later("bootpoison", "boot from reset, the mod's RAM full of garbage",
              "boot from reset, the mod's RAM full of garbage", [bp_cmd], bp_body)

        # 5b. v0.37: the start-up animation, every frame. From reset the intro stops after its
        # first frame under the emulator (stock too), so from the snapshot taken just before
        # it, with this build's intro hook and appended area installed as its loader would:
        # every frame (v0.39: s!Rwa²'s own 38), each bit for bit his, in order, to the intro's last frame
        if anim:
            from dnfw import bootanim as BA      # noqa: PLC0415
            n_anim = len(BA.DURATIONS_MS)
            aniz_cmd = [a.venv, "-u", "scripts/emu_aniz_check.py", a.build]

            def aniz_body(tdir):
                rc, out = run("aniz_check", aniz_cmd, logs, trace=tdir)
                good = (rc == 0 and "in order: PASS" in out and f"{n_anim} of {n_anim} distinct, 0 not his" in out
                        and ", 0 wrong; the label" in out and f"over frame(s) [{n_anim - 1}]" in out)
                return good, (f"all {n_anim} frames, each his, in order, to the intro's end; the panel showed "
                              f"each, the version label over the last only" if good else out[-800:])
            later("aniz", "start-up animation, every frame", "start-up animation", [aniz_cmd], aniz_body)
        elif noboot:                             # (the step stays in the list: it says why nothing ran)
            later("aniz", "start-up animation, every frame", "start-up animation", [],
                  lambda tdir: (True, "a NOBOOT image: its intro is stock's (no jump to the stamp), no animation to check"))

        # 5c. v0.65 (docs/design/system/packer.md): the sections the build changes are packed by the optimal
        # parse (codec.aplibopt); the instrument's own aPLib depacker (the bootstrap's 0x80000432,
        # from stock's untouched section 2, run in digikit's Unicorn machine) must give back
        # exactly what ours does for each, and a stream with one byte flipped must not
        depack_cmd = [a.venv, "-u", "scripts/emu_depack_check.py", a.stock, a.build]

        def depack_body(tdir):
            rc, out = run("depack_check", depack_cmd, logs, trace=tdir)
            good = rc == 0 and out.strip().endswith("DEPACK PASS") and "does not give its content back" in out
            secs = [ln.split(":")[0] for ln in out.splitlines() if "identical to ours" in ln]
            return good, (f"{', '.join(secs)}: the instrument's depacker gives exactly our bytes; a flipped "
                          "byte does not" if good else out[-800:])
        later("depack", "the instrument's own depacker on every repacked section", "repacked sections",
              [depack_cmd], depack_body)

        # 6. engine + LOAD/SAVE
        # PERC (5), the Monomachine's (6, 7, v0.26: 14..) and the sample machines (8..13,
        # v0.13; 13 SLICE, v0.19) are kept by LOAD; the first type past ours still loads as
        # FM Tone
        from dnfw.waverider import coldfire as _cf
        last = _cf.STORED_LAST
        mtypes = sorted({5, 6, 7, 8, 12, 13, *range(14, last + 1), last + 1})
        types = ["--machine-type", "3"] + ([x for t in mtypes for x in ("--machine-type", str(t))]
                                           + ["--machine-max", str(last)]
                                           + ([x for t in (7, 14, 15, 16) for x in ("--machine-as-mono", str(t))]
                                              if "mk2_type" in lay else [])
                                           if dsp_changed else [])
        # v0.27: SHFT (7) and GRAN (8) removed: 7 and 8 load as Multi-Mode now; v0.45: PING (6)
        # removed too, so the LOAD bound is stock again and every type above 5 loads as Multi-Mode.
        # 2026-11-11: the A2 filter machines (dnfw.engines.analog2.filters, 2026-11-10) raise the bound again on purpose
        # (a2f.coldfire LOAD_BOUND: -1..the last built type kept): each built type must come back as
        # itself, the first type past them as Multi-Mode; 6 (PING's, not built) is inside the bound
        # and LOAD turns it into Multi-Mode (a2f.coldfire flt_load, the User's choice)
        from dnfw.engines.analog2.filters import coldfire as _fc
        fmax = _fc.NEW_FILTERS[-1] if _fc.NEW_FILTERS else 5
        ftypes = sorted({6, 7, 8, *_fc.NEW_FILTERS, fmax + 1})
        types += ["--filter-type", "2"] + ([x for t in ftypes for x in ("--filter-type", str(t))]
                                           + ["--filter-max", str(fmax)]
                                           + [x for t in range(6, fmax) if t not in _fc.NEW_FILTERS
                                              for x in ("--filter-reset", str(t))]
                                           if dsp_changed else [])
        if "fx_get" in W.SPEC.get("layout", {}):   # v0.51: FLEX REC's settings in the sound, through SAVE/LOAD
            types += ["--fx-roundtrip"]
        eng_cmd = [a.venv, "-u", "scripts/emu_boot_engine.py", "--build", bdir, "--frames", "8", *types]

        def eng_body(tdir):
            rc, out = run("boot_engine", eng_cmd, logs, trace=tdir)
            clean = rc == 0 and "ran clean" in out and "FAIL" not in out and "corrupt" not in out
            return clean, ("evaluator clean, CODE intact, machine and filter types round-trip"
                           if clean else out[-800:])
        later("engine", "engine + LOAD/SAVE", "engine + LOAD/SAVE", [eng_cmd], eng_body)

        # 6b. the sample link on the ColdFire (v0.16): the +Drive's image loaded over the
        # fast link with a packet lost (resent), the loader stopping when nothing gets
        # through (v0.20: the frame's words are never written), and a recording read back
        # and saved -- each against a Python DSP and +Drive
        # (scripts/emu_waverider_menu.py's link16 step)
        from dnfw.mods import waverider as W        # noqa: PLC0415
        lay = W.SPEC.get("layout", {})
        snap = ROOT.parent / "digikit/out/snapshots/dn2-1.11/ui800M-v014.snap"
        EMU_ENV = {"DT2_MAIN_IMG": str(pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_3_MAIN_OS.bin"),
                   "DNFW_EMU_FLAGS": '{"weakptr": false}',
                   "DNFW_LOWTRAP": "1",   # v0.46: every emulator step traps wild reads (emulib/lowtrap.py)
                   "DNFW_CODEGUARD": "1",   # remoteui-6: ... and writes into the C chunk's code (emulib/codeguard.py)
                   "DNFW_HEAPTRAP": "1"}  # v0.93 (2026-12-05): and bad frees (emulib/heaptrap.py)
        if "smp_tdm_sent" in lay:
            syms = work / "link16_syms.json"
            # (rec_state: linkread's busy check; msel_, mnm_: 2.0 stage 3 item 7, the lamps scenario reads MACHINE SEL's
            # and the pages' tables; item 8: it calls mg_missing and the wishes record's wish_save, wish_put, wish_get)
            syms.write_text(json.dumps({k: v for k, v in lay.items()
                                        if k.startswith(("smp_", "msel_", "mnm_", "lou_"))
                                        or k in ("rec_state", "mg_missing", "wish_save", "wish_put", "wish_get",
                                                 "lc_msg_local", "lc_msg_end", "ins_sel", "fxs_pick", "lc_edits")}))
            # (2026-11-19: late, late_lowram: a DSP that comes up 1,500 periods after the ColdFire, as on the unit)
            scen = (("save", "fast", "dead", "high", "lowram", "late", "late_lowram") if "smp_ram" in lay
                    else ("save", "fast", "dead"))
            if "smp_slices_set" in lay:
                scen += ("slices",)             # v0.23: the slice editor's reading and saving
            if "smp_lib_state" in lay:
                scen += ("lib",)                # v0.31: the +Drive's library, bounded to its region
            if "smp_heads" in lay:
                scen += ("live",)               # v0.38: 22 live adds and 3 recordings, each must play
                scen += ("bulk",)               # LOAD TO PROJECT of 40 at once: all queued, loaded, played
                scen += ("pvlat",)              # +DRIVE preview: periods to playback, short/long/second, bytes exact
            if "smp_lib_state" in lay:
                scen += ("nest",)               # v0.40: folders inside folders over the link, power cuts
            if "smp_lamps_build" in lay:
                scen += ("lamps",)              # 2.0 lamps: their DSP units after the tables, as dnfw.waverider.lamp says
            if "lou_poll" in lay:
                scen += ("lou",)                # 2.0 load on use: the pool's plan, wr_ld's requests, POOL FULL (emu_lou.py)
            if "smp_rs_done" in lay:
                scen += ("recstore",)           # v0.46: a recording into +DRIVE > RECORDED: exact, power cuts, no room
            if "smp_saved" in lay:
                scen += ("norm",)              # v0.41: takes normalised to full scale (last: it leaves takes in the pool)
            # v0.31: "dead" (every packet lost: the RAM check's four seconds, then seven tries
            # three seconds apart before the loader stops) takes about an hour in the emulator
            # on its own, so it is a step of its own, cached on its own: the gate's run fits
            # the two-hour limit, and a run cut off there keeps whichever step passed
            dead = [sc for sc in scen if sc == "dead"]
            scen = tuple(sc for sc in scen if sc != "dead")
            steps = ",".join(f"link16:{syms}:{sc}" for sc in scen)
            l16_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                       "--build", bdir, "--snapshot", snap, "--steps", steps,
                       "--png-dir", work / "link16"]
            if dead:
                ld_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                          "--build", bdir, "--snapshot", snap, "--steps", f"link16:{syms}:dead",
                          "--png-dir", work / "link16dead"]

                def ld_body(tdir):
                    rc, out = run("link16 dead", ld_cmd, logs, env=EMU_ENV, trace=tdir)
                    oks = re.findall(r"link16 dead: .*\"ok\": (true|false)", out)
                    good = rc == 0 and oks == ["true"]
                    return good, ("dead (nothing gets through): the RAM check gives up after four seconds, "
                                  "the loader tries each chunk seven times and stops, nothing reaches the "
                                  "DSP's routing" if good else out[-800:])
                later("link16-dead", "sample link, dead link (ColdFire)", "sample link, dead link (ColdFire)", [ld_cmd, sorted(EMU_ENV.items())], ld_body)

            def l16_body(tdir):
                rc, out = run("link16", l16_cmd, logs, env=EMU_ENV, trace=tdir)
                oks = re.findall(r"link16 (save|fast|dead|high|lowram|late|late_lowram|slices|lib|live|bulk|pvlat|nest|lamps|lou|recstore|norm): .*\"ok\": (true|false)", out)
                good = rc == 0 and len(oks) == len(scen) and all(v == "true" for _, v in oks)
                return good, ("save, fast (a lost packet resent); every byte loaded and saved; the frame's routing words stock's in "
                              "every period; v0.22: the RAM check first, past 128 MB loaded only when it "
                              "passes (high, lowram)"
                              + ("; the RAM check sent once the DSP runs, sent again when lost, its verdict after a "
                                 "DSP 1,500 periods late (late, late_lowram)" if "late" in scen else "")
                              + "; v0.31: the kit's samples first; the +Drive's library written, read back, "
                              "a hole reused, every write inside its region, a small device refused (lib); v0.38: 22 samples "
                              "added live and 3 recordings, one after another, each plays on the DSP by its own rule "
                              "(the count covers it), a recording while it records too (live)"
                              + ("; LOAD TO PROJECT of 40 at once: every one queued, loaded and played (bulk)" if "bulk" in scen else "")
                              + ("; v0.40: folders inside folders: an old flat library read as it was, a path's "
                                 "levels made once, look-alikes apart, six deep at most, DROP refused with a folder "
                                 "inside, one sector a change, a power cut after every sector of making and of a "
                                 "DELETE leaves a sound tree, a v0.39 reads every name (nest)" if "nest" in scen else "")
                              + ("; v0.46: a recording into +DRIVE > RECORDED: its trimmed frames exact, in RECORDED under "
                                 "its name, the slot marked as that sample, a power cut after any pass leaves no entry or "
                                 "all of it, a slot changed mid-copy stops it, no room writes nothing (recstore)"
                                 if "recstore" in scen else "")
                              + ("; v0.41: takes at 4,000, 32,000 and 10 (-70 dBFS) normalised to full scale, every frame "
                                 "exact, none clipped; an all-zero take stays zero (norm)" if "norm" in scen else "")
                              if good else out[-800:])
            later("link16", "sample link (ColdFire)", "sample link (ColdFire)", [l16_cmd, sorted(EMU_ENV.items())], l16_body)

            # 6b2. (2026-12-15, the click) 2.0 load on use: the audio interrupt's own cost (emu_lou.py isr_checks): its plan
            # ran in the interrupt every 8th period, past the USB fill's deadline (USB audio took 4-8 frames of the
            # next-but-one half each time, worse with fewer genies wanted); it plans in the UI pass now
            if "lou_poll" in lay:
                li_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                          "--build", bdir, "--snapshot", snap, "--steps", f"link16:{syms}:louisr",
                          "--png-dir", work / "louisr"]

                def li_body(tdir):
                    rc, out = run("louisr", li_cmd, logs, env=EMU_ENV, trace=tdir)
                    oks = re.findall(r"link16 louisr: .*\"ok\": (true|false)", out)
                    good = rc == 0 and oks == ["true"]
                    return good, ("the audio interrupt's worst period with load on use as without it (0, 1, 2, 3 LIVE, a "
                                  "refused genie, changes in flight), the plans made in the UI pass" if good else out[-800:])
                later("louisr", EMU_NAMES["louisr"], EMU_NAMES["louisr"], [li_cmd, sorted(EMU_ENV.items())], li_body)

            # 6p. v0.38: per-project sample pools (csrc/sampler/pools.c, docs/design/sampling/project-pools.md;
            # scripts/emu_pools.py): the OS's own LOAD, NEW and SAVE AS through the build's
            # detours; each project its own slots, the legacy pool for old projects, the lists
            # across a power cycle, corrupted lists and changed frames falling back safely, a
            # power cut after every sector of a change and of a switch, every write inside its
            # region, the image one v0.37 reads; the DSP's directory checked every period:
            # never another project's sample, never one half sent
            if "smp_pl_on" in lay:
                PL_ENV = {**EMU_ENV, "POOLS_STEREO": "1"} if W.SPEC.get("stereo") else EMU_ENV
                pl_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                          "--build", bdir, "--snapshot", snap, "--steps", f"link16:{syms}:pools",
                          "--png-dir", work / "pools"]

                def pl_body(tdir):
                    rc, out = run("pools", pl_cmd, logs, env=PL_ENV, trace=tdir)
                    res = work / "pools" / "link16_pools.json"
                    why, good = out[-800:], False
                    if rc == 0 and res.exists():
                        r = json.loads(res.read_text())
                        facts = r.get("facts", {})
                        good = bool(r.get("ok")) and len(facts) >= 16 and all(facts.values())
                        why = json.dumps({k: v for k, v in facts.items() if not v})[:800] or out[-800:]
                    return good, ("per-project pools: LOAD / NEW / SAVE AS through the OS's own code, each project "
                                  "its own slots, old projects today's pool, lists kept across a power cycle, a corrupted "
                                  "list its previous copy, changed frames silent, a power cut after every sector safe, "
                                  "every write in its region, the DSP never another project's sample" if good else why)
                later("pools", "per-project pools (ColdFire)", "per-project pools (ColdFire)",
                      [pl_cmd, sorted(PL_ENV.items())], pl_body)

            # 6p2. 2026-12-24: stereo samples (docs/design/sampling/stereo-import.md; scripts/emu_stereo.py). A tree without them
            # (dnfw.switches): the question a computer asks is refused and leaves nothing. With them the whole path, and
            # "pools" above runs with stereo library samples
            if "smp_lib_state" in lay:
                st_syms = work / "stereo_syms.json"          # (with the C chunk's functions, by name)
                st_syms.write_text(json.dumps({**W.SPEC["c_text_symbols"], **lay}))
                st_least = 14 if W.SPEC.get("stereo") else 1
                st_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                          "--build", bdir, "--snapshot", snap, "--steps", f"link16:{st_syms}:stereo",
                          "--png-dir", work / "stereo"]

                def st_body(tdir):
                    rc, out = run("stereo", st_cmd, logs, env=EMU_ENV, trace=tdir)
                    res = work / "stereo" / "link16_stereo.json"
                    why, good, facts = out[-800:], False, {}
                    if rc == 0 and res.exists():
                        r = json.loads(res.read_text())
                        facts = r.get("facts", {})
                        good = bool(r.get("ok")) and len(facts) >= st_least and all(facts.values())
                        why = json.dumps({k: v for k, v in facts.items() if not v})[:800] or out[-800:]
                    return good, ("; ".join(facts) if good else why)
                later("stereo", EMU_NAMES["stereo"], EMU_NAMES["stereo"], [st_cmd, sorted(EMU_ENV.items()), [f"at least {st_least} facts"]], st_body)

            # 6r. link 8 (docs/design/sampling/sampler.md "Reading back (backup)"; scripts/emu_linkread.py): READ inside our
            # region only, its edges refused, busy refusals, POOL LIST (own, shared, owner, 255), a list PUT
            # into its older copy (header last), refusals, a power cut after every sector of a PUT (the old list
            # or the new one, whole), a library sample read back exactly
            if "smp_pl_puts" in lay:
                lr_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                          "--build", bdir, "--snapshot", snap, "--steps", f"link16:{syms}:linkread",
                          "--png-dir", work / "linkread"]

                def lr_body(tdir):
                    rc, out = run("linkread", lr_cmd, logs, env=EMU_ENV, trace=tdir)
                    res = work / "linkread" / "link16_linkread.json"
                    why, good = out[-800:], False
                    if rc == 0 and res.exists():
                        r = json.loads(res.read_text())
                        facts = r.get("facts", {})
                        good = bool(r.get("ok")) and len(facts) >= 20 and all(facts.values())
                        why = json.dumps({k: v for k, v in facts.items() if not v})[:800] or out[-800:]
                    return good, ("reading back: READ == the +Drive inside our region, 0x5FFFFF and the device's end "
                                  "refused, nothing written; busy refusals; POOL LIST own / shared / owner / 255; "
                                  "a 218-sector list PUT into its older copy, header last; refusals; a power cut "
                                  "after every sector of a PUT leaves the old or the new list, whole; a library "
                                  "sample read back exactly" if good else why)
                later("linkread", "reading back over the sample link: READ, POOL LIST, a list PUT with a power cut "
                      "after every sector, a library sample (ColdFire)", "reading back (ColdFire)",
                      [lr_cmd, sorted(EMU_ENV.items())], lr_body)

            # 6q. v0.65 (docs/design/system/banks.md; scripts/emu_banks.py): banks B..D's pages loaded with the image
            # and played by the DSP's own rule; the list's rows through the banks; an edit and a
            # LOAD TO PROJECT into bank B on the +Drive, the DSP and the header; a power cycle.
            # Controls: the header's word for B wrong (B empty), an old recording where the pages go
            # (banks off, nothing written or sent there)
            if "smp_bank_live" in lay:
                bk_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                          "--build", bdir, "--snapshot", snap, "--steps", f"link16:{syms}:banks",
                          "--png-dir", work / "banks"]

                def bk_body(tdir):
                    rc, out = run("banks", bk_cmd, logs, env=EMU_ENV, trace=tdir)
                    res = work / "banks" / "link16_banks.json"
                    why, good = out[-800:], False
                    if rc == 0 and res.exists():
                        r = json.loads(res.read_text())
                        facts = r.get("facts", {})
                        good = bool(r.get("ok")) and len(facts) == 10 and all(facts.values())
                        why = json.dumps({k: v for k, v in facts.items() if not v})[:800] or out[-800:]
                    return good, ("banks B..D: B005 plays from B's page, A005 does not, C and D empty; rows "
                                  "A127 > B001; an edit and a LOAD TO PROJECT into bank B on the +Drive, the DSP "
                                  "and the header; a power cycle; controls: a wrong header word (B empty), a "
                                  "recording where the pages go (off, nothing written)" if good else why)
                later("banks", "PROJECT RAM banks B..D: loaded, played, edited, LOAD TO PROJECT, controls (ColdFire)",
                      "PROJECT RAM banks (ColdFire)", [bk_cmd, sorted(EMU_ENV.items())], bk_body)

            # 6e. v0.39: ERASE MOD DATA (csrc/sampler/erase.c, docs/design/system/erase-mod-data.md;
            # scripts/emu_erase.py): the key path (+DRIVE, RIGHT, two questions; NO at either and
            # LEFT erase nothing), link command 28 (a wrong word refused), on a Python +Drive that
            # logs every eMMC command: TRIM only inside the four regions, covering each exactly,
            # headers first, never a write from the first TRIM on; the stock store, the factory
            # buffer and the gaps byte-identical; every region's sector read back erased (0x00
            # and 0xFF cards); a card that keeps a sector and a TRIM error fail at their sector;
            # a power-on after a cut at seven points boots with the pool empty, writing only in
            # its regions, and after the whole erase exactly as on a +Drive never written
            if "smp_er_state" in lay:
                er_js = work / "erase.json"
                # (2026-11-26: the stock-booted ui1200M, as slotchk: on ui800M-v014, an old build's RAM, the lead-in
                # never opened the browser, on main's build and on the Multitone merge alike)
                er_cmd = [a.venv, "-u", "scripts/emu_erase.py", "--build", bdir, "--snapshot", snap.parent / "ui1200M.snap",
                          "--scenario", "all", "--json", er_js, "--png-dir", work / "erase"]

                def er_body(tdir):
                    rc, out = run("erase", er_cmd, logs, env=EMU_ENV, trace=tdir)
                    why, good = out[-800:], False
                    if rc == 0 and er_js.exists():
                        r = json.loads(er_js.read_text())
                        checks = r.get("checks", {})
                        good = bool(r.get("ok")) and len(checks) >= 35 and all(c["ok"] for c in checks.values())
                        why = json.dumps({k: c for k, c in checks.items() if not c["ok"]})[:800] or out[-800:]
                        if good:
                            c = r["commands"]
                            why = (f"ERASE MOD DATA: NO at each question and LEFT erase nothing; three YES: "
                                   f"{c['trims']} TRIM calls (CMD35/36/38), only in the mod's regions (the inserts' records with them, 2026-11-11) and "
                                   f"covering them exactly, headers first, no write after the first; stock areas "
                                   f"and gaps byte-identical, every region erased and verified ({r['reads']} reads); "
                                   f"link 28 likewise (0xFF card); a kept sector and a TRIM error fail at their "
                                   f"sector; {len(r['boot'])} power-ons after cuts boot empty, the whole erase as a "
                                   f"fresh install; {len(checks)} checks")
                    return good, why
                later("erase", "ERASE MOD DATA (ColdFire)", "ERASE MOD DATA (ColdFire)",
                      [er_cmd, sorted(EMU_ENV.items())], er_body)

        # 6e2. 2026-11-26, Multitone's shared data rule (csrc/mtdata/slotchk*, csrc/sampler/eraseall.c;
        # scripts/emu_slotchk.py): stock's LOAD of a slot made by a firmware not compatible does not begin; stock's
        # ConfirmWindow asks (MADE WITH ... / OPEN READ-ONLY? Y/N); NO loads nothing, YES loads it and the slot reads
        # as write-protected (SAVE ALL: stock's WRITE PROTECTED); compatible, unstamped, untied: loaded as before.
        # ERASE ALL MOD DATA (link 70): only the registry's spans, covered exactly, Multitone's root, stamps and slots
        # kept; REMOVE FIRMWARE (link 71): refused without Multitone's receiver and for the running slot, else
        # FORGET then exactly that slot erased
        if "mt_slotchk_load_hook" in lay:
            sc_js = work / "slotchk.json"
            # (the stock-booted ui1200M beside the snapshot: ui800M-v014's RAM is an old build's, and an exception
            # halts it within 3 M instructions on this build and on its base alike, measured 2026-11-26)
            sc_cmd = [a.venv, "-u", "scripts/emu_slotchk.py", "--build", bdir, "--snapshot", snap.parent / "ui1200M.snap",
                      "--scenario", "all", "--json", sc_js, "--png-dir", work / "slotchk"]

            def sc_body(tdir):
                rc, out = run("slotchk", sc_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and sc_js.exists():
                    r = json.loads(sc_js.read_text())
                    checks = r.get("checks", {})
                    good = (bool(r.get("ok")) and len(checks) >= 20 and all(c["ok"] for c in checks.values())
                            and ("mk2_opened" not in lay or sum(k.startswith("dn2mk2") for k in checks) >= 24))
                    why = json.dumps({k: c for k, c in checks.items() if not c["ok"]})[:800] or out[-800:]
                    if good:
                        why = (f"slot check before LOAD (asked, NO, YES, read-only, SAVE ALL refused), ERASE ALL MOD "
                               f"DATA inside the registry's spans, REMOVE FIRMWARE one slot; {len(checks)} checks")
                return good, why
            later("slotchk", "a slot project from a firmware not compatible asked about before it loads, read-only "
                  "after YES; ERASE ALL MOD DATA; REMOVE FIRMWARE (ColdFire)", "slot check and the erases (ColdFire)",
                  [sc_cmd, sorted(EMU_ENV.items())], sc_body)

        # 6l0. (2.0.1) Multitone's receiver in this build (csrc/multitone/guestrx.c, scripts/emu_mt_route.py; until 2.0.1
        # run only by the stage-1 gate's rx step with --guest): ROUTE, the slot-header recorder, the guest-size limits,
        # and RESTART (scripts/emu_mt_restart.py): kept while a 7D 03 request is at work or the receiver is held (2.0.0
        # dropped it at such a pass: the installer asked for the DN2 off and on), cancelled by an install opened since,
        # the reset after an install's END and after lamp writes
        if "rx_restart" in lay:
            mr_js = work / "mtroute.json"
            mr_cmd = [a.venv, "-u", "scripts/emu_mt_route.py", a.build, "--work", work / "mtroute", "--json", mr_js]

            def mr_body(tdir):
                rc, out = run("mtroute", mr_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and mr_js.exists():
                    r = json.loads(mr_js.read_text())
                    checks = r.get("checks", {})
                    good = bool(r.get("ok")) and len(checks) >= 20 and all(c["ok"] for c in checks.values())
                    why = json.dumps({k: c for k, c in checks.items() if not c["ok"]})[:800] or out[-800:]
                    if good:
                        why = (f"ROUTE, the recorder, the limits; RESTART kept while busy or held, cancelled by an install "
                               f"opened since, reset after an install and after lamp writes; {len(checks)} checks")
                return good, why
            later("mtroute", "Multitone's receiver in this build: ROUTE only under an early stage 1, the slot-header "
                  "recorder, the guest-size limits; RESTART kept while the receiver is at work or held, cancelled by an "
                  "install opened since, reset after an install and after lamp writes (ColdFire)",
                  "Multitone's receiver (ColdFire)", [mr_cmd, sorted(EMU_ENV.items())], mr_body)

        # 6l. 2026-11-28, Multitone's LOCK (7D 03 command 11, docs/design/multitone/lock.md; scripts/emu_lock.py):
        # stock 1.12's own SET for a sound, a kit and a project (set, set again, clear), one write of sector 0x800
        # each, stock's query and listing mask, the toggle's flip for contrast, an empty item refused, stock's boot
        # read of the bitmap; nothing but sector 0x800 written (stock's code alone: no build of ours is run)
        lk_js = work / "lock.json"
        lk_cmd = [a.venv, "-u", "scripts/emu_lock.py", "--snapshot", snap.parent / "ui1200M.snap", "--json", lk_js]

        def lk_body(tdir):
            rc, out = run("lock", lk_cmd, logs, env=EMU_ENV, trace=tdir)
            why, good = out[-800:], False
            if rc == 0 and lk_js.exists():
                r = json.loads(lk_js.read_text())
                checks = r.get("checks", {})
                good = not r.get("failures") and len(checks) >= 50 and all(c["ok"] for c in checks.values())
                why = (f"LOCK: stock's setters on a sound, a kit and a project, sector 0x800 alone; {len(checks)} "
                       "checks") if good else json.dumps(r.get("failures"))[:800]
            return good, why
        later("lock", "LOCK: stock 1.12's protection setters, sector 0x800 alone (ColdFire)",
              "LOCK (ColdFire)", [lk_cmd, sorted(EMU_ENV.items())], lk_body)

        # 6w. 2026-11-11: the wishes record (csrc/wishes, docs/design/system/wishes-record.md; scripts/emu_wishes.py)
        if "wish_load_stub" in lay:
            wi_js = work / "wishes.json"
            wi_cmd = [a.venv, "-u", "scripts/emu_wishes.py", "--build", bdir, "--snapshot", snap, "--json", wi_js]

            def wi_body(tdir):
                rc, out = run("wishes", wi_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and wi_js.exists():
                    r = json.loads(wi_js.read_text())
                    checks = r.get("checks", {})
                    good = bool(r.get("ok")) and len(checks) >= 20 and all(c["ok"] for c in checks.values())
                    why = json.dumps({k: c for k, c in checks.items() if not c["ok"]})[:800] or out[-800:]
                    if good:
                        why = (f"stock's SAVE/LOAD/memcpy/memset through the hooks: lane-only difference, link and "
                               f"cell as the host reference, copy/carry/drop, a cell written and one read; "
                               f"{len(checks)} checks; cost {r.get('cost')}")[:800]
                return good, why
            later("wishes", "the wishes record through stock's SAVE, LOAD, memcpy, memset (ColdFire)",
                  "the wishes record through stock's SAVE, LOAD, memcpy, memset (ColdFire)",
                  [wi_cmd, sorted(EMU_ENV.items())], wi_body)

        # 6w1. 2026-12-12 (the User's (A)): a sound on a machine type this build has no genie for (another member's, a
        # retired or a free one, up to the registry's 62): stock's LOAD keeps it, SAVE writes it back with every other
        # byte as for a sound of ours, past 62 stock's rule; MACHINE SEL on such a track draws "?" after the lamps
        # (scripts/emu_genie_type.py, docs/design/dsp-load/plugins.md section 7)
        if "msel_draw" in lay:
            gt_js, gt_png = work / "genietype.json", work / "genietype"
            gt_cmd = [a.venv, "-u", "scripts/emu_genie_type.py", "--build", bdir, "--snapshot", snap, "--json", gt_js,
                      "--png-dir", gt_png, "--venv", a.venv]

            def gt_body(tdir):
                rc, out = run("genietype", gt_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and gt_js.exists():
                    r = json.loads(gt_js.read_text())
                    good = bool(r.get("ok")) and r.get("checks", 0) >= 16 and not r.get("failures")
                    why = (f"types {sorted(r.get('types', {}))}: LOAD and SAVE as for a sound of ours, the type kept up "
                           f"to 62, stock's rule past it; MACHINE SEL's '?' {r.get('msel')}; {r.get('checks')} checks"
                           if good else json.dumps(r.get("failures"))[:800] or out[-800:])[:800]
                return good, why
            later("genietype", "a type with no genie kept by LOAD and SAVE, '?' in MACHINE SEL (ColdFire)",
                  "a type with no genie kept by LOAD and SAVE, '?' in MACHINE SEL (ColdFire)",
                  [gt_cmd, sorted(EMU_ENV.items())], gt_body)

        # 6w1a. 2026-12-18 (docs/design/dsp-load/wide-types-adoption.md step 3): a sound whose stored machine byte is wide
        # (0x80..0xFE: another firmware's machine, or a lamp's, WTYPE in its record): stock's LOAD puts it on our unknown
        # machine, SAVE gives back the 359 bytes it was loaded from, record read or not, lock free or taken, alone or in
        # a kit; '?' in MACHINE SEL, the silent slot's number in the voices (scripts/emu_widetype.py)
        # 2.2.0 (2.1.0's MACHINE NOT SAVED): case 13, a lamp's machine picked on a sound whose record no cell holds is saved
        # with a record of its own; 39 checks on 2.2.0 (the build before failed case 13)
        if "wish_wide" in lay:
            wt_js, wt_png = work / "widetype.json", work / "widetype"
            wt_cmd = [a.venv, "-u", "scripts/emu_widetype.py", "--build", bdir, "--snapshot", snap, "--json", wt_js,
                      "--png-dir", wt_png, "--venv", a.venv]

            def wt_body(tdir):
                rc, out = run("widetype", wt_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and wt_js.exists():
                    r = json.loads(wt_js.read_text())
                    good = bool(r.get("ok")) and len(r.get("checks", {})) >= 39 and not r.get("failures")
                    why = (f"five owners' sounds saved as loaded (record read or not, edited, in a kit, the lock taken), '?' "
                           f"and silent; {len(r.get('checks', {}))} checks; {r.get('counters')}"
                           if good else json.dumps(r.get("failures"))[:800] or out[-800:])[:800]
                return good, why
            later("widetype", "wide machine types (another firmware's, a lamp's) saved as they were loaded, '?' and silent here (ColdFire)",
                  "wide machine types (another firmware's, a lamp's) saved as they were loaded, '?' and silent here (ColdFire)",
                  [wt_cmd, sorted(EMU_ENV.items())], wt_body)

        # 6w1b. (2.0 stage 3 item 7's fix, 2026-12-14; S8's DN2 round: TRX-SD drawn in its lamp, never under the cursor)
        # MACHINE SEL with TRX-SD's description in after stock copied its list: DOWN / UP through the genie's row, the
        # row under stock's cursor and the row drawn the same, YES picks it (scripts/emu_mgenie_sel.py)
        # (2026-12-14, the DN2 on 486e90ec) and the SRC page's title on 58: '?' with no lamp, the genie's name with it
        # (2026-12-14, the DN2 on S9: "Unused=0.03") and its knobs A, B, G: no lamp, nothing written; with it, the popup
        # names the genie's label, the sound's word moves and the DSP's frame carries it; MACHINEDRUM's knob A the control
        if "msel_list" in lay:
            mg_js, mg_work = work / "mgsel.json", work / "mgsel"
            mg_cmd = [a.venv, "-u", "scripts/emu_mgenie_sel.py", "--build", bdir, "--snapshot", snap, "--json", mg_js,
                      "--work", mg_work, "--python", a.venv]

            def mg_body(tdir):
                rc, out = run("mgsel", mg_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and mg_js.exists():
                    r = json.loads(mg_js.read_text())
                    good = bool(r.get("pass")) and len(r.get("facts", {})) >= 20
                    why = (f"stock's cursor DOWN, DOWN, UP, UP from MACHINEDRUM: {r.get('walk')}, drawn {r.get('drawn')}; "
                           f"YES picks 58; the SRC page's titles {r.get('titles')}; knobs A, B, G: no lamp nothing "
                           f"written, with it (title, sound words, frame word) {json.dumps(r.get('knobs'))[:300]}"
                           if good else json.dumps(r.get("facts"))[:800])
                return good, why
            later("mgsel", "MACHINE SEL's cursor through a machine genie's row, stock's list copied before the lamps (ColdFire)",
                  "MACHINE SEL's cursor through a machine genie's row, stock's list copied before the lamps (ColdFire)",
                  [mg_cmd, sorted(EMU_ENV.items())], mg_body)

        # 6w1c. (2.0, docs/design/dsp-load/wide-types-adoption.md step 5) two wide machines of a lamp in MACHINE SEL: no LAMPS
        # lamp without them; with them their rows last, stock's cursor on them, YES picks one, the SYN page's title and knobs
        # are its description's; ANALOG 2 the control (scripts/emu_wide_sel.py)
        if "smp_wide_d3" in lay:
            ws_js, ws_work = work / "widesel.json", work / "widesel"
            ws_cmd = [a.venv, "-u", "scripts/emu_wide_sel.py", "--build", bdir, "--snapshot", snap, "--json", ws_js,
                      "--work", ws_work, "--python", a.venv]

            def ws_body(tdir):
                rc, out = run("widesel", ws_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and ws_js.exists():
                    r = json.loads(ws_js.read_text())
                    good = bool(r.get("pass")) and len(r.get("facts", {})) >= 10
                    why = (f"rows {r['detail'].get('rows')}, titles {r['detail'].get('titles')}" if good
                           else json.dumps(r.get("facts"))[:800])
                return good, why
            later("widesel", "a lamp's wide machines in MACHINE SEL: the OTHER lamp, the cursor, YES, title and knobs (ColdFire)",
                  "a lamp's wide machines in MACHINE SEL: the OTHER lamp, the cursor, YES, title and knobs (ColdFire)",
                  [ws_cmd, sorted(EMU_ENV.items())], ws_body)

        # 6w1c2. (2026-12-20, the User's DN2 on a47cc1d5: "cannot go past MONOMACHINE") the md, wishes, RIFT and wide
        # machines' descriptions in at once, MACHINE SEL up on MACHINEDRUM before they join and kept up while mg_ready runs:
        # stock's cursor walks every row after it, LIVE SELECT's rests walk on, FUNC + DOWN reaches OTHER
        # (scripts/emu_msel_all.py; csrc/msel/msel.c rows_again)
        if "smp_wide_d3" in lay and "mg3_rift_in" in W.SPEC["c_text_symbols"]:
            ma_js, ma_work = work / "mselall.json", work / "mselall"
            ma_cmd = [a.venv, "-u", "scripts/emu_msel_all.py", "--build", bdir, "--snapshot", snap, "--json", ma_js,
                      "--work", ma_work, "--python", a.venv]

            def ma_body(tdir):
                rc, out = run("mselall", ma_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and ma_js.exists():
                    r = json.loads(ma_js.read_text())
                    good = bool(r.get("pass")) and len(r.get("facts", {})) >= 5
                    why = (f"walk {r['detail'].get('walk')}, lamps {r['detail'].get('lamp walk')}" if good
                           else json.dumps(r.get("facts"))[:800])
                return good, why
            later("mselall", "every lamp kind in at once, MACHINE SEL up while they join: stock's cursor reaches every row and lamp (ColdFire)",
                  "every lamp kind in at once, MACHINE SEL up while they join: stock's cursor reaches every row and lamp (ColdFire)",
                  [ma_cmd, sorted(EMU_ENV.items())], ma_body)

        # 6w1d. (2.0, docs/design/dsp-load/rift-lamp.md) RIFT's own lamp in MACHINE SEL: there only while a RIFT machine's
        # lamp is in, its machines by their whole names, the cursor, YES and the page's title (scripts/emu_rift_sel.py)
        if "mg3_rift_in" in W.SPEC["c_text_symbols"]:
            rs_js, rs_work = work / "riftsel.json", work / "riftsel"
            rs_cmd = [a.venv, "-u", "scripts/emu_rift_sel.py", "--build", bdir, "--snapshot", snap, "--json", rs_js,
                      "--work", rs_work, "--python", a.venv]

            def rs_body(tdir):
                rc, out = run("riftsel", rs_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and rs_js.exists():
                    r = json.loads(rs_js.read_text())
                    good = bool(r.get("pass")) and len(r.get("facts", {})) >= 9
                    why = (f"lamp {r['detail'].get('lamp')}, names {r['detail'].get('names')}" if good
                           else json.dumps(r.get("facts"))[:800])
                return good, why
            later("riftsel", "RIFT's own lamp in MACHINE SEL: only while its lamp is in, whole names, the cursor, YES (ColdFire)",
                  "RIFT's own lamp in MACHINE SEL: only while its lamp is in, whole names, the cursor, YES (ColdFire)",
                  [rs_cmd, sorted(EMU_ENV.items())], rs_body)

            # 6w1e. 2026-12-19 (the DN2: FASCIA swelled, its ATK was the note's velocity): what a pick writes into the sound
            # (scripts/emu_rift_pick.py), and the words the ISR sends for it, struck by MIDI (scripts/emu_rift_vel.py)
            rp_js, rv_js = work / "riftpick.json", work / "riftvel.json"
            rp_cmd = [a.venv, "-u", "scripts/emu_rift_pick.py", "--build", a.build, "--snapshot", snap, "--json", rp_js]
            rv_cmd = [a.coupled_py, "-u", "scripts/emu_rift_vel.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--json", rv_js]

            def rift_words(name, cmd, js, least):
                def body(tdir):
                    rc, out = run(name, cmd, logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not js.exists():
                        return False, out[-1500:]
                    bad = json.loads(js.read_text())["bad"]
                    good = len(bad) >= least and not any(bad.values())
                    return good, f"{len(bad)} groups of checks, none failed" if good else json.dumps(bad)[:1500]
                return body
            later("riftpick", "picking each RIFT machine writes every knob's default, whatever the sound held (ColdFire)",
                  "picking each RIFT machine writes every knob's default, whatever the sound held (ColdFire)",
                  [rp_cmd, sorted(EMU_ENV.items())], rift_words("riftpick", rp_cmd, rp_js, 10))
            later("riftvel", "a RIFT knob on slot 62..64 reaches the DSP at any velocity, with a lock and a slide; DRUM's velocity there (ColdFire)",
                  "a RIFT knob on slot 62..64 reaches the DSP at any velocity, with a lock and a slide; DRUM's velocity there (ColdFire)",
                  [rv_cmd, sorted(EMU_ENV.items())], rift_words("riftvel", rv_cmd, rv_js, 13))

            # 2026-12-20 (docs/design/dsp-load/wide-40.md) a wide machine of 40 knobs on 5 pages: scripts/emu_wide40.py
            w4_js = work / "wide40.json"
            w4_cmd = [a.venv, "-u", "scripts/emu_wide40.py", "--build", a.build, "--snapshot", snap, "--json", w4_js]
            later("wide40", "a wide machine of 40 knobs: the SYN key's 5 pages and dots, each knob its own record, SAVE/LOAD, p-locks on the borrowed records, a 4-knob machine's empty places (ColdFire)",
                  "a wide machine of 40 knobs: the SYN key's 5 pages and dots, each knob its own record, SAVE/LOAD, p-locks on the borrowed records, a 4-knob machine's empty places (ColdFire)",
                  [w4_cmd, sorted(EMU_ENV.items())], rift_words("wide40", w4_cmd, w4_js, 4))

            # (2.2, docs/design/sampling/loop.md "CUST") the shared source selector's CUST picker (csrc/srcsel/pick.c) on
            # LOOP's page: scripts/emu_cust_pick.py
            if "ssp_ui" in lay:
                cp_js = work / "custpick.json"
                cp_cmd = [a.venv, "-u", "scripts/emu_cust_pick.py", "--build", a.build, "--snapshot", snap, "--json", cp_js]
                later("custpick", "the CUST picker: SRC pushed at CUST opens it (not at OFF, not with a turn), its keys and knobs write the machine's CST knobs, NO keeps them, another track or a page key closes it, no other word written (ColdFire)",
                      "the CUST picker: SRC pushed at CUST opens it (not at OFF, not with a turn), its keys and knobs write the machine's CST knobs, NO keeps them, another track or a page key closes it, no other word written (ColdFire)",
                      [cp_cmd, sorted(EMU_ENV.items())], rift_words("custpick", cp_cmd, cp_js, 8))

            # 2026-12-25 (the User: "set the base octave for the first slice on C knob"): scripts/emu_slice_oct.py
            so_js = work / "sliceoct.json"
            so_cmd = [a.venv, "-u", "scripts/emu_slice_oct.py", "--build", a.build, "--snapshot", snap, "--json", so_js]
            later("sliceoct", "SLICE's and GRID's OCT: the knob, both screens, a p-lock, SAVE / LOAD, never moved by an LFO (ColdFire)",
                  "SLICE's and GRID's OCT: the knob, both screens, a p-lock, SAVE / LOAD, never moved by an LFO (ColdFire)",
                  [so_cmd, sorted(EMU_ENV.items())], rift_words("sliceoct", so_cmd, so_js, 8))

            # 2026-12-27 (2.1.1, the User: keep the 1/3 s after a push, fix the wrap): scripts/emu_knob_wrap.py, csrc/knobs/wrap.S
            kw_js = work / "knobwrap.json"
            kw_cmd = [a.venv, "-u", "scripts/emu_knob_wrap.py", "--build", a.build, "--snapshot", snap, "--json", kw_js]
            later("knobwrap", "stock's push guard: a knob deaf 1/3 s after its push, never after the panel tick's wrap (34 s), a pushed knob not 34 s later; control: stock's wrap (ColdFire)",
                  "stock's push guard: a knob deaf 1/3 s after its push, never after the panel tick's wrap (34 s), a pushed knob not 34 s later; control: stock's wrap (ColdFire)",
                  [kw_cmd, sorted(EMU_ENV.items())], rift_words("knobwrap", kw_cmd, kw_js, 8))

            # 2026-12-25 (the User: BARS 16 and 32): scripts/emu_bars16.py, a mark in the low byte through every path of a sound's word
            b16_js = work / "bars16.json"
            b16_cmd = [a.venv, "-u", "scripts/emu_bars16.py", "--build", a.build, "--snapshot", snap, "--json", b16_js]
            later("bars16", "STRETCH's and REPITCH's BARS 16 and 32: the knob, both screens, p-locks, an LFO, SAVE / LOAD, a project, copies, a sound lock (ColdFire)",
                  "STRETCH's and REPITCH's BARS 16 and 32: the knob, both screens, p-locks, an LFO, SAVE / LOAD, a project, copies, a sound lock (ColdFire)",
                  [b16_cmd, sorted(EMU_ENV.items())], rift_words("bars16", b16_cmd, b16_js, 9))

            # 2026-12-25 (the User: an ALGO knob on STRETCH): scripts/emu_algo.py, and the 24 header texts that became one body (fmt.c MFN)
            al_js = work / "algo.json"
            al_cmd = [a.venv, "-u", "scripts/emu_algo.py", "--build", a.build, "--snapshot", snap, "--json", al_js]
            later("algo", "STRETCH's ALGO: the knob, both screens, p-locks, an LFO, SAVE / LOAD, a project, copies, a sound lock, the header's texts (ColdFire)",
                  "STRETCH's ALGO: the knob, both screens, p-locks, an LFO, SAVE / LOAD, a project, copies, a sound lock, the header's texts (ColdFire)",
                  [al_cmd, sorted(EMU_ENV.items())], rift_words("algo", al_cmd, al_js, 10))

            # 2026-12-19 (the DN2: a machine chosen over Overbridge kept values of the one before it): scripts/emu_ob_machine.py
            ob_js = work / "obmachine.json"
            ob_cmd = [a.venv, "-u", "scripts/emu_ob_machine.py", "--build", a.build, "--snapshot", snap, "--json", ob_js]
            later("obmachine", "a machine chosen over Overbridge starts as one picked in MACHINE SEL, and the host's values stay (ColdFire)",
                  "a machine chosen over Overbridge starts as one picked in MACHINE SEL, and the host's values stay (ColdFire)",
                  [ob_cmd, sorted(EMU_ENV.items())], rift_words("obmachine", ob_cmd, ob_js, 62))

            # 2026-12-20 (the User: "the same number of events per second", whatever moves): scripts/emu_obrate.py, switched
            # on (as built) and off (stock's way: every report at once)
            obr_runs = [(sw, work / f"obrate-{sw}.json") for sw in ("on", "off")]
            obr_cmds = [[a.venv, "-u", "scripts/emu_obrate.py", "--build", a.build, "--snapshot", snap, "--switch", sw,
                         "--json", js] for sw, js in obr_runs]

            def obr_body(tdir):
                said = []
                for (sw, js), cmd in zip(obr_runs, obr_cmds):
                    rc, out = run(f"obrate-{sw}", cmd, logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not js.exists() or not json.loads(js.read_text()).get("pass"):
                        return False, f"switched {sw}: " + out[-1500:]
                    knobs = json.loads(js.read_text())["knobs"]
                    said.append(f"{sw}: " + ", ".join(f"{k} {v['reports_per_s']}/s" for k, v in knobs.items()))
                return True, "; ".join(said)
            later("obrate", "a parameter report to the host at one fixed rate (30 a second) with 1, 2 and 8 knobs turned: every last value arrives, the rest of the wire as stock's (ColdFire)",
                  "a parameter report to the host at one fixed rate (30 a second) with 1, 2 and 8 knobs turned: every last value arrives, the rest of the wire as stock's (ColdFire)",
                  [*obr_cmds, sorted(EMU_ENV.items())], obr_body)

            # 6w1f. 2026-12-19 (the DN2: a machine refused by the plan, its page looked playable): scripts/emu_poolpage.py
            pp_js = work / "poolpage.json"
            pp_cmd = [a.venv, "-u", "scripts/emu_poolpage.py", "--build", a.build, "--snapshot", snap, "--json", pp_js]

            def pp_body(tdir):
                rc, out = run("poolpage", pp_cmd, logs, env=EMU_ENV, trace=tdir)
                facts = json.loads(pp_js.read_text())["facts"] if pp_js.exists() else {}
                good = rc == 0 and len(facts) >= 16 and all(facts.values())
                return good, f"{len(facts)} checks, all passed" if good else json.dumps(facts)[:800] + out[-800:]
            later("poolpage", "a machine the pool has no room for: NOT LOADED on its page, its knobs again once it has room (ColdFire)",
                  "a machine the pool has no room for: NOT LOADED on its page, its knobs again once it has room (ColdFire)",
                  [pp_cmd, sorted(EMU_ENV.items())], pp_body)

        # 6w1. 2026-12-17 (lanezero, docs/design/system/wishes-lock.md; scripts/emu_lanezero.py): the table's lock on the
        # DN2's cache (lockcache: 1.1.0..2.0's tas.b left it taken in DDR from boot) and saves/loads that find it taken
        for lz_part, lz_min, lz_title, lz_ok in (
                ("lockcache", 4, "the wishes table's lock on the DN2's copyback cache (a tas modelled): no take refused "
                 "after an edit, every kit read's lane linked; control: 1.1.1's try_take stuck under the model (ColdFire)",
                 "no tas on the lock; a route edit and 60 M instructions of UI without a refused take; three kit reads "
                 "with 16 lanes linked; the model's control (1.1.1's try_take) stuck"),
                ("lanezero", 9, "a save with the table's lock held: the free save's bytes (link, DEP = C), the holder "
                 "settles it; a load queued for the holder; the kit SAVE -> LOAD keeps routes and DEP (ColdFire)",
                 "sound and kit saved with the lock held byte for byte as free, counted; mid-change not linked and "
                 "counted; a held load queued and done at the release; kit LOAD: routes and DEP kept")):
            if "wish_save_busy" not in lay:
                break
            lz_js = work / f"{lz_part}.json"
            lz_cmd = [a.venv, "-u", "scripts/emu_lanezero.py", a.build, snap, "--part", lz_part, "--json", lz_js]

            def lz_body(tdir, lz_part=lz_part, lz_js=lz_js, lz_cmd=lz_cmd, lz_min=lz_min, lz_ok=lz_ok):
                rc, out = run(lz_part, lz_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and lz_js.exists():
                    r = json.loads(lz_js.read_text())
                    checks = r.get("checks", {})
                    good = bool(r.get("ok")) and len(checks) >= lz_min and all(c["ok"] for c in checks.values())
                    why = json.dumps({k: c for k, c in checks.items() if not c["ok"]})[:800] or out[-800:]
                    if good:
                        why = f"{lz_ok}; {len(checks)} checks"[:800]
                return good, why
            later(lz_part, lz_title, lz_title, [lz_cmd, sorted(EMU_ENV.items())], lz_body)

        # 6w2. 2026-11-12: the wishes record on kits, patterns, songs and the project settings (csrc/wishes/item.c,
        # items.S; scripts/emu_wishes_items.py)
        if "wish_item" in lay:                  # (its stubs are in c_text_symbols, not the layout: 2026-11-12)
            wt_js = work / "wishitems.json"
            wt_cmd = [a.venv, "-u", "scripts/emu_wishes_items.py", "--build", bdir, "--snapshot", snap, "--json", wt_js]

            def wt_body(tdir):
                rc, out = run("wishitems", wt_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and wt_js.exists():
                    r = json.loads(wt_js.read_text())
                    checks = r.get("checks", {})
                    good = bool(r.get("ok")) and len(checks) >= 40 and all(c["ok"] for c in checks.values())
                    why = json.dumps({k: c for k, c in checks.items() if not c["ok"]})[:800] or out[-800:]
                    if good:
                        why = (f"kit, pattern, song, project settings: stock's SAVE/LOAD through the hooks, link-only "
                               f"difference, link and cell as the host reference, copy/clear carry and drop; "
                               f"{len(checks)} checks")[:800]
                return good, why
            later("wishitems", "the wishes record on kits, patterns, songs and the project settings (ColdFire)",
                  "the wishes record on kits, patterns, songs and the project settings (ColdFire)",
                  [wt_cmd, sorted(EMU_ENV.items())], wt_body)

        # 6x. 2026-11-12: the matrix's routes (csrc/matrix, docs/design/modulation/matrix.md; scripts/emu_matrix.py): every voice row's
        # route of ours heard frame by frame as stock's route 1 at the same depth (one a row, then three into one
        # slot), and the frame's cost the same with no route and with every route, under its bound
        if "mx_eval" in lay:
            mx_js = work / "matrix.json"
            mx_cmd = [a.venv, "-u", "scripts/emu_matrix.py", "--build", a.build, "--snapshot", snap, "--json", mx_js]

            def mx_body(tdir):
                rc, out = run("matrix", mx_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(mx_js.read_text()) if mx_js.exists() else {}
                return True, (f"{last[6:]}: every row's route heard as stock's route 1 every frame "
                              f"({r.get('exact', {}).get('one_route')}), three into one slot too; cost "
                              f"{r.get('cost')}")[:800]
            later("matrix", "the matrix's routes heard as stock's route 1, at a constant cost (ColdFire)",
                  "the matrix's routes heard as stock's route 1, at a constant cost (ColdFire)",
                  [mx_cmd, sorted(EMU_ENV.items())], mx_body)

        # 2026-12-02 (sram-p0, docs/design/system/sram-pool.md 7.5; csrc/include/sram_pool.h): the SRAM the matrix borrows
        # from stock. O (the link's dead overflow source) and P0 (the free tail) ours alone; F (the DSP frame above its
        # header words) the frame's scratch at order 4, never read by anyone else, rewritten by stock's build before the
        # send (scripts/check_sram_pool.py on the image, then boot, the UI fuzz at the interrupt's rate and the matrix's
        # routes under the SRAM watch, scripts/emulib/srampool.py). Blocking (not a feature step): a misplaced byte
        # there reaches the DSP link or stock's state
        if "mx_eval" in lay:
            sp_js = work / "srampool.json"
            sp_cmd = [a.venv, "-u", "scripts/emu_srampool.py", "--build", a.build, "--build-dir", bdir, "--stock-sec3",
                      work / "stock_section_3_MAIN_OS.bin", "--snapshot", snap, "--venv", a.venv, "--json", sp_js]

            def sp_body(tdir):
                rc, out = run("srampool", sp_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[5:800]
            later("srampool", "the on-chip SRAM the frame borrows from stock: ours alone, the frame's scratch never seen "
                  "(ColdFire)", "the on-chip SRAM the frame borrows from stock: ours alone, the frame's scratch never seen "
                  "(ColdFire)", [sp_cmd, sorted(EMU_ENV.items())], sp_body)

        # 2026-12-27 (cfcold, layer A; the User: "both now"): the C link's cold half (pages.C_COLD_LOAD, cpage.COLD) is
        # the UI task's code; the audio interrupt and the sequencer tick keep theirs resident and pinned (cpage.HOT). In
        # the coupled emulator, three states (emu_isr_cold.py): no PC of either in the cold half. Blocking: an object
        # put in cpage.COLD that the frame runs costs it I-cache fills the frame guard never measured
        if "c_cold_load" in lay:
            ic_snap = snap.parent / "ui1200M.snap"
            ic_cmd = [a.venv, "-u", "scripts/emu_isr_cold.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", ic_snap if ic_snap.exists() else snap]

            def ic_body(tdir):
                rc, out = run("isrcold", ic_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or last != "isrcold: PASS":
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, "; ".join(l.strip() for l in out.splitlines() if l.startswith("  "))[:800]
            later("isrcold", EMU_NAMES["isrcold"], EMU_NAMES["isrcold"], [ic_cmd, sorted(EMU_ENV.items())], ic_body)

        # 2026-11-18: the DEST popup (csrc/matrix/dest_pop.c, routes.c; scripts/emu_destpop.py): stock's DEST value check
        # answered as stock's for every slot with no list built; D's push opens the popup, never stock's list; an LFO's
        # routes edited, muted, deleted (the first route in DEST and DEP, the next one taking its place); LFO controls
        # and LFO4 one route; the pool's 16; a muted first route heard as DEST none, on its track's voices only
        if "ldp_valid" in lay:
            dp_js = work / "destpop.json"
            dp_cmd = [a.venv, "-u", "scripts/emu_destpop.py", "--build", a.build, "--snapshot", snap, "--json", dp_js]

            def dp_body(tdir):
                rc, out = run("destpop", dp_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(dp_js.read_text()) if dp_js.exists() else {}
                return True, (f"DEST check as stock's ({r.get('valid')}); the popup opened, edited, muted, deleted; "
                              f"a muted first route heard as DEST none ({r.get('frame')}); open {r.get('open')}")[:800]
            later("destpop", "the DEST popup: an LFO's routes, first route in DEST/DEP, mute and delete; stock's DEST check "
                  "unchanged (ColdFire)", "the DEST popup: an LFO's routes, first route in DEST/DEP, mute and delete; "
                  "stock's DEST check unchanged (ColdFire)", [dp_cmd, sorted(EMU_ENV.items())], dp_body)

        # 2026-12-08: LFO 4 as the MOD key's 4th page (csrc/matrix/l4mod.c, env2_page.c; scripts/emu_lfo4_page.py): stock's
        # page list swapped for a track whose LFO 4 is on (MOD (n/4), the dots), our picture on the 4th page, ENV2's E as
        # OFF, a track switch off the page goes to LFO 1, a track without LFO 4 draws stock's pages as before, the MOD view
        # kept at one address, the MIDI view never written; the LFO 4 DEST popup, SAVE and LOAD of the record
        if "l4m_poll" in lay:
            l4_js = work / "lfo4page.json"
            l4_cmd = [a.venv, "-u", "scripts/emu_lfo4_page.py", "--build", a.build, "--snapshot", snap, "--json", l4_js]

            def l4_body(tdir):
                rc, out = run("lfo4page", l4_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(l4_js.read_text()) if l4_js.exists() else {}
                return True, (f"MOD (1/5)..(5/5) with LFO 4 on, four pages without (2.2.0 FOLLOW last); page 4 draws LFO 4's "
                              f"knobs; FOLLOW's knobs write the FOL field; track switch to LFO 1; view at {r.get('view')}; "
                              f"wr_screen cost {r.get('cost')}")[:800]
            later("lfo4page", "LFO 4 as the MOD key's 4th page: stock's own list and title, ENV2's E as OFF, tracks without "
                  "LFO 4 as stock (ColdFire)", "LFO 4 as the MOD key's 4th page: stock's own list and title, ENV2's E as OFF, "
                  "tracks without LFO 4 as stock (ColdFire)", [l4_cmd, sorted(EMU_ENV.items())], l4_body)

        # 2026-11-21: the routes popup's MOD SETUP rows (csrc/matrix/setup.c, setup.S; scripts/emu_setuprows.py): stock's
        # entries edited through stock's own MOD SETUP objects (a turn, YES at +32 in the first free place, FULL at 4, a
        # long NO frees the place, two entries merged, FUNC + NO), NOT IN SETUP as stock's list, a muted entry heard as
        # that entry at depth 0 with the sound unchanged (both of stock's copies into the voices)
        if "mxs_copy" in lay:
            sr_js = work / "setuprows.json"
            sr_cmd = [a.venv, "-u", "scripts/emu_setuprows.py", "--build", a.build, "--snapshot", snap, "--json", sr_js]

            def sr_body(tdir):
                rc, out = run("setuprows", sr_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, "MOD SETUP's rows edited through stock's objects; NOT IN SETUP as stock's list; a muted entry heard as depth 0"
            later("setuprows", "the routes popup's MOD SETUP rows: stock's entries edited through stock's objects, mute heard as 0 "
                  "(ColdFire)", "the routes popup's MOD SETUP rows: stock's entries edited through stock's objects, mute heard "
                  "as 0 (ColdFire)", [sr_cmd, sorted(EMU_ENV.items())], sr_body)

        # 2026-11-19: PARA on the VOICE key's LED (csrc/para/led.c, docs/research/coldfire/leds.md; scripts/emu_voiceled.py):
        # stock's compose on the build's own snapshot, the panel UART's bytes recorded: WaveTone and ANALOG 2 PARA OFF as
        # stock's (against stock's bytes put back at the site), PARA ON magenta (2, 91) `b9 07 5b`, the VOICE menu's
        # white kept, VOICE claimed above left alone, the refresh through the UI loop on a PARA, machine or track change
        if "pu_led_marks" in lay:
            vl_js = work / "voiceled.json"
            vl_cmd = [a.venv, "-u", "scripts/emu_voiceled.py", "--build", a.build, "--snapshot", snap,
                      "--json", vl_js, "--png-dir", work / "voiceled"]

            def vl_body(tdir):
                rc, out = run("voiceled", vl_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(vl_js.read_text()) if vl_js.exists() else {}
                return True, (f"stock's VOICE LED on stock's tracks, magenta on PARA ON ({r.get('on')}), the VOICE "
                              f"menu's white, refreshes {r.get('marks')}")[:800]
            later("voiceled", "PARA on the VOICE key's LED: magenta on a PARA ON track, stock's teal/backlight/white "
                  "elsewhere, refreshed on a change (ColdFire)", "PARA on the VOICE key's LED: magenta on a PARA ON "
                  "track, stock's teal/backlight/white elsewhere, refreshed on a change (ColdFire)",
                  [vl_cmd, sorted(EMU_ENV.items())], vl_body)

        # 2026-12-23: [TRK] red while TRK SELECT is SILENT (csrc/modeled/led.c, scripts/emu_trkred.py): stock 1.12 and the
        # build through the same keys from the stock-booted ui1200M: NORMAL every LED and TRACK's writes stock's; SILENT
        # TRACK (2, 17) where stock leaves it unlit, stock's where a stock view lights it; the double tap within one UI pass
        if "ml_led" in lay and "tsl_toggles" in lay:
            tr_snap = snap.parent / "ui1200M.snap"
            tr_js = work / "trkred.json"
            tr_cmd = [a.venv, "-u", "scripts/emu_trkred.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", tr_snap if tr_snap.exists() else snap, "--json", tr_js]

            def tr_body(tdir):
                rc, out = run("trkred", tr_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not last_line_pass(out):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, "[TRK] red where stock leaves it unlit while SILENT, stock's lights kept, NORMAL stock's, the toggle within one UI pass"
            later("trkred", "[TRK] red while TRK SELECT is SILENT: stock's lights kept (held, mute mode), NORMAL exactly stock's, the double tap's change within one UI pass (ColdFire)", "[TRK] red while TRK SELECT is SILENT (ColdFire)",
                  [tr_cmd, sorted(EMU_ENV.items())], tr_body)

        # 2026-11-30: CUE to USB (csrc/cue/cue.c, scripts/emu_cue.py): from the stock-booted ui1200M (as livectl), the build
        # installed: with no cue nothing of the cue's writes stock's words; FUNC held + [TRIG] BRIGHT (TO MAIN bit in the frame,
        # the slot's sends 0, the USB pair L:Tn R:Tn, stock's quick mute untouched), FUNC tapped then [TRIG] DIM, off, moved,
        # the headphone mix in mode 5, CUE SET 76 and LIVE STATUS protocol 14 (bytes 125..130)
        if "cue_state" in lay:
            cu_js = work / "cue.json"
            cu_snap = snap.parent / "ui1200M.snap"
            cu_cmd = [a.venv, "-u", "scripts/emu_cue.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", cu_snap if cu_snap.exists() else snap, "--json", cu_js, "--png-dir", work / "cue-screens"]
            ml_cmd = [a.venv, "-u", "scripts/emu_modeled.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", cu_snap if cu_snap.exists() else snap, "--json", work / "modeled.json"]

            def cu_body(tdir):
                rc, out = run("cue", cu_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(cu_js.read_text()) if cu_js.exists() else {}
                # 2026-12-02: the play mode dim on PTN / SONG (csrc/modeled/led.c, scripts/emu_modeled.py): stock 1.12
                # and the build through the same keys, PATTERN / SONG stock's but the mode's key where stock leaves it unlit
                if "ml_led" in lay:
                    rc, out = run("cue modeled", ml_cmd, logs, env=EMU_ENV, trace=tdir)
                    last = out.strip().splitlines()[-1] if out.strip() else ""
                    if rc != 0 or not last.startswith("PASS"):
                        return False, "modeled: " + ("\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
                return True, (f"quick mute stock's, cue mode, DIM / BRIGHT / knobs / off / moved / late, the headphone mix, CUE SET as designed; cost {r.get('cost')}; PTN / SONG mode dim, stock's lights kept; Overbridge's cue as designed")[:800]
            later("cue", "CUE to USB: cue mode (FUNC clicked, then held), [TRIG] tap DIM / hold BRIGHT, TO MAIN, the sends, the headphone mix and the no-cue fader on the USB pair, knobs A / B, CUE SET 76; no stock word written with no cue (ColdFire)", "CUE to USB: cue mode (FUNC clicked, then held), [TRIG] tap DIM / hold BRIGHT, TO MAIN, the sends, the headphone mix and the no-cue fader on the USB pair, knobs A / B, CUE SET 76; no stock word written with no cue (ColdFire)", [cu_cmd, ml_cmd, sorted(EMU_ENV.items())], cu_body)

        # 2026-12-02: the USB link's notes (in live control's MESSAGE box) and LIVE ON's DAC role (csrc/usbfs/usbnote.c, csrc/livectl/live.c protocol 15,
        # scripts/emu_usb_notice.py): from the stock-booted ui1200M (as livectl and cue), the build installed
        if "un_poll" in lay:
            un_js = work / "usbnote.json"
            un_snap = snap.parent / "ui1200M.snap"
            un_cmd = [a.venv, "-u", "scripts/emu_usb_notice.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", un_snap if un_snap.exists() else snap, "--json", un_js]

            def un_body(tdir):
                rc, out = run("usbnote", un_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(un_js.read_text()) if un_js.exists() else {}
                return True, (f"each change shown once, debounced, none under a dialog; shown {r.get('shown')}; USB CONFIG label columns {r.get('menu_label_cols')}")[:800]
            later("usbnote", "the USB link's notes drawn in the MESSAGE box (HOST CONNECTED / LAUNCHPAD / HOST DISCONNECTED, USB AUDIO+MIDI and back, USB CLOCK IN), none over a dialog; LIVE ON's DAC role; USB CONFIG while switched (ColdFire)", "the USB link's notes drawn in the MESSAGE box (HOST CONNECTED / LAUNCHPAD / HOST DISCONNECTED, USB AUDIO+MIDI and back, USB CLOCK IN), none over a dialog; LIVE ON's DAC role; USB CONFIG while switched (ColdFire)", [un_cmd, sorted(EMU_ENV.items())], un_body)

        # 2.0 (plugins.md 10.9): the missing-lamp dialog after a project LOAD (csrc/msel/lmiss.c, scripts/emu_lmiss.py): from
        # the stock-booted ui1200M (as usbnote), the build installed
        if "lm_poll" in lay:
            lm_js = work / "lmiss.json"
            lm_snap = snap.parent / "ui1200M.snap"
            lm_cmd = [a.venv, "-u", "scripts/emu_lmiss.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", lm_snap if lm_snap.exists() else snap, "--json", lm_js]

            def lm_body(tdir):
                rc, out = run("lmiss", lm_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(lm_js.read_text()) if lm_js.exists() else {}
                return True, (f"one box after a LOAD, lines {r.get('lines')}, last line {r.get('back')!r}; keys, unsaved, dialog")[:800]
            later("lmiss", "the missing-lamp dialog after a LOAD: one box, the missing genies named once each, UP/DOWN, YES / NO, never over a stock dialog (ColdFire)", "the missing-lamp dialog after a LOAD: one box, the missing genies named once each, UP/DOWN, YES / NO, never over a stock dialog (ColdFire)", [lm_cmd, sorted(EMU_ENV.items())], lm_body)

        # 2026-12-18: an Overbridge Total Recall with our records (csrc/recall, docs/design/system/recall-records.md): the GET of a
        # project with every kind of record and wide machines, then that answer on another DN2, in RECALL_STEPS' parts
        if "trc_get" in lay:
            rc_syms = work / "recall_syms.json"
            rc_syms.write_text(json.dumps(lay))

            def rc_step(sid, parts):
                rc_dir = work / sid
                rc_get = rc_dir / "get" / "get.bin"
                ours = [x for x in parts.split(",") if x != "panel"]
                base = [a.venv, "-u", "scripts/emu_recall.py", "--root", ROOT, "--build", bdir, "--snapshot", snap,
                        "--syms", rc_syms, "--out"]
                runs = [("get", [*base, rc_get.parent], {"RECALL_CASE": "get"}),
                        ("set", [*base, rc_dir / "set"], {"RECALL_CASE": "set", "RECALL_GET": str(rc_get),
                                                         "RECALL_PART": ",".join(ours)})]
                if "panel" in parts:
                    runs.append(("panel", [a.venv, "-u", "scripts/emu_recall_panel.py", "--build", bdir, "--snapshot", snap.parent / "ui1200M.snap",
                                           "--layout", rc_syms, "--get", rc_get, "--out", rc_dir / "panel"], {}))

                def rc_body(tdir):
                    n = 0
                    for name, cmd, env in runs:
                        (rc_dir / name).mkdir(parents=True, exist_ok=True)
                        rc, out = run(f"{sid} {name}", cmd, logs, env={**EMU_ENV, **env}, trace=tdir)
                        js = rc_dir / name / f"{name}.json"
                        facts = json.loads(js.read_text()).get("facts", {}) if js.exists() else {}
                        bad = [k for k, v in facts.items() if not v]
                        if rc != 0 or not facts or bad:
                            return False, f"{name}: " + ("; ".join(bad)[:900] or out[-900:])
                        n += len(facts)
                    return True, f"{n} facts hold ({', '.join(x for x, _c, _e in runs)}: {parts})"
                later(sid, EMU_NAMES[sid], f"Total Recall, {parts} (ColdFire)",
                      [c for _n, c, _e in runs] + [[parts], sorted(EMU_ENV.items())], rc_body)
            for sid, (parts, _what) in RECALL_STEPS.items():
                rc_step(sid, parts)

        # 2026-11-19: knob notches (csrc/knobs, scripts/emu_knobnotch.py, docs/design/ui/knob-notch.md): a knob-driven write of a
        # bipolar value (stock's sound and kit setters, p-locks, our popups, ENV2's H) that crosses its 0 lands on it and
        # is held KN_HOLD counts; fast turns pass; CC, NRPN and Overbridge writes (no knob item, or another task) exact;
        # unipolar values exactly as stock writes them; the popups' slow turns 1 unit every KN_POP_DIV counts
        if "kn_value" in lay:
            kn_js = work / "knobnotch.json"
            kn_cmd = [a.venv, "-u", "scripts/emu_knobnotch.py", "--build", a.build, "--snapshot", snap, "--json", kn_js]

            def kn_body(tdir):
                rc, out = run("knobnotch", kn_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(kn_js.read_text()) if kn_js.exists() else {}
                return True, (f"notches caught, held and passed as knob.h says ({r.get('constants')}); CC/NRPN/Overbridge "
                              f"writes exact ({r.get('outside')}); unipolar as stock ({r.get('unipolar')})")[:800]
            later("knobnotch", "knob notches on bipolar values (CC, NRPN, Overbridge exact; unipolar as stock), our popups' "
                  "slow turns (ColdFire)", "knob notches on bipolar values (CC, NRPN, Overbridge exact; unipolar as "
                  "stock), our popups' slow turns (ColdFire)", [kn_cmd, sorted(EMU_ENV.items())], kn_body)

        # 2026-11-25: SPREAD (the VOICE menu's H) as the matrix's destination (csrc/matrix/spread.S, matrix.c MX_SP_DEST,
        # csrc/para/vmenu.c; docs/design/modulation/matrix.md; scripts/emu_spread.py), the ColdFire's real interrupt (coupled, no DSP): with
        # no route every frame bit for bit the same build's with stock's getter put back (UNISON on, V.AMNT 1..15, SPREAD
        # 0 64 127; UNISON off); stock's VOICE menu turns the same with and without the popup; the popup on H only with
        # UNISON on; an LFO route moves the held copies' pitch and pan, stock's own values at SPREAD 0, 64, 127
        if "sp_get" in lay:
            sp_js = work / "spreadmod.json"
            sp_cmd = [a.coupled_py, "-u", "scripts/emu_spread.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--json", sp_js]

            def sp_body(tdir):
                rc, out = run("spreadmod", sp_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(sp_js.read_text()) if sp_js.exists() else {}
                return True, (f"{r.get('frames')} frames with no route bit for bit stock's getter's; the popup on H with "
                              f"UNISON on only; a route heard ({r.get('heard')})")[:800]
            later("spreadmod", "SPREAD as a matrix destination: with no route every frame stock's (V.AMNT 1..15, SPREAD 0/64/127, UNISON off), the routes popup on H with UNISON on only, an LFO route heard on the held copies (ColdFire)",
                  "SPREAD as a matrix destination: with no route every frame stock's (V.AMNT 1..15, SPREAD 0/64/127, UNISON off), the routes popup on H with UNISON on only, an LFO route heard on the held copies (ColdFire)",
                  [sp_cmd, sorted(EMU_ENV.items())], sp_body)

        # 2026-11-15: ANALOG 2's PARA on the VOICE menu's knob B (csrc/para, docs/design/dsp-load/paraphonic.md;
        # scripts/emu_para_vmenu.py): on a stock machine's track the menu as stock's after turns of B and C; on an
        # ANALOG 2 track only B's label row differs (PARA OFF), and B steps PARA 2 3 4 (capped) and back to OFF
        if "vm_sets" in lay:
            pv_js = work / "para_vmenu.json"
            pv_cmd = [a.venv, "-u", "scripts/emu_para_vmenu.py", "--build", a.build, "--snapshot", snap,
                      "--json", pv_js, "--png-dir", work / "para_vmenu"]

            def pv_body(tdir):
                rc, out = run("paravmenu", pv_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(pv_js.read_text()) if pv_js.exists() else {}
                return True, (f"stock's places untouched, B right {r.get('right')}, left {r.get('left')}, "
                              f"vm_sets {r.get('vm_sets')}")[:800]
            later("paravmenu", "PARA on the VOICE menu's B: stock's places as stock's, B OFF / ON on ANALOG 2 and JUNO (ColdFire)",
                  "PARA on the VOICE menu's B: stock's places as stock's, B OFF / ON on ANALOG 2 and JUNO (ColdFire)",
                  [pv_cmd, sorted(EMU_ENV.items())], pv_body)

            # 2026-11-12: ENV1/ENV2 (the User: ENV1 is stock's AMP envelope, ENV2 its clone): the clone's model against
            # stock's own envelope in Elektron's DSP code, block by block (scripts/sharc_matrix_env.py --quick); the
            # target's C against the model is the matrix step's env scenario
            ec_js = work / "envclone.json"
            ec_cmd = [a.venv, "-u", "scripts/sharc_matrix_env.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--quick", "--json", ec_js]

            def ec_body(tdir):
                rc, out = run("envclone", ec_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("envclone", "ENV1/ENV2's clone against stock's own AMP envelope (SHARC runner)",
                  "ENV1/ENV2's clone against stock's own AMP envelope (SHARC runner)",
                  [ec_cmd, sorted(EMU_ENV.items())], ec_body)

            # 2026-11-20 (the User): AMP ON/OFF's bypass in Elektron's DSP code (scripts/sharc_ampsw_step.py, the
            # tree's DSP image, which dsp-identity ties to the build): a drum slot OFF leaves VOL's loop bit for bit as
            # it reached the AMP stage; ON, the other slots and a word without the magic as stock's (stockout's
            # declaration, scripts/sharc_stockout_step.py)
            ad_js = work / "ampdsp.json"
            ad_cmd = [a.venv, "-u", "scripts/sharc_ampsw_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", ad_js]

            def ad_body(tdir):
                rc, out = run("ampdsp", ad_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("ampdsp", "AMP ON/OFF: OFF unity bit for bit, ON and every other slot stock's (SHARC runner)",
                  "AMP ON/OFF in Elektron's DSP code (SHARC runner)", [ad_cmd, sorted(EMU_ENV.items())], ad_body)

            # (2.2.0) CMP3 (scripts/sharc_cmp3_step.py): its unit's code (u_cmp3.asm's text, dnfw.cmp3.program unit_program)
            # in the master's compressor slot of an image of its own: one real master block, 48 blocks bit for bit to the
            # model (the READY page's words, the block count), every register back; without MAGIC every output, register
            # and word as the stock image's. The build's own path (the host, wr_cm3_gnone, the stock compressor while the
            # unit is not LIVE) is stockout's
            c3_js = work / "cmp3dsp.json"
            c3_cmd = [a.venv, "-u", "scripts/sharc_cmp3_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", c3_js]

            def c3_body(tdir):
                rc, out = run("cmp3dsp", c3_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, (out.strip().splitlines()[-2] if len(out.strip().splitlines()) > 1 else last)[:800]
            later("cmp3dsp", "CMP3, the 3-band master compressor: its unit's code bit for bit to its model, every register back; "
                  "without MAGIC every word the stock compressor's (SHARC runner)",
                  "CMP3 in the master compressor's slot (SHARC runner)", [c3_cmd, sorted(EMU_ENV.items())], c3_body)

            # 2026-12-27 (2.1.x, the Voyce genie, stage 2): Voyce's engine as a genie (dnfw.voyce, its reference vendored
            # in third_party/voyce): the unit relocates within the loader's limit with every compute + move form proven
            # (scripts/mf_moves.py, on stock's own words), its sound's first pieces unpack byte for byte into the 16-bit
            # bank, and a Scat note and a chord play bit for bit as Voyce's Python reference with that bank
            # (scripts/voyce_genie_check.py gate)
            vy_js = work / "voyce.json"
            vy_cmd = [a.venv, "-u", "scripts/voyce_genie_check.py", "gate", "--digikit", a.digikit_sharc, "--json", vy_js]

            def vy_body(tdir):
                rc, out = run("voyce", vy_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, last[:900] or out[-900:]
                return True, last[5:][:800]
            vy_what = ("the Voyce genie: its unit, its move forms on stock's words, the sound unpacked byte for byte, "
                       "notes bit for bit to Voyce's reference (SHARC runner)")
            later("voyce", vy_what, vy_what, [vy_cmd, sorted(EMU_ENV.items())], vy_body)

            # (2.2, THRU) the THRU genie (dnfw.thru): the unit relocates within the loader's limit with every compute + move
            # form proven; the lamp (its ColdFire module, HOOK_FRAME, built for this build) goes through lamp.library and
            # cflamp.load; the module's host test (MIX's cut, the layering, refusals, one voice); its cases (a track and
            # IN through the chain with GAIN, MIX and MONO moving, the refused sources as a negative control, two slots on
            # one track, 16 THRU slots at once) give every output word, right word, MASK and track/slot word of its model
            # and what each case is for against the sources themselves (scripts/thru_genie_check.py gate); then THRU in
            # the whole DSP image, coupled: track 0's WaveTone through THRU on track 1 (SRC T1) is track 0's tap of the
            # block before (the measured lag, 32 samples), through track 1's chain; SRC OFF silent (the negative
            # control); MONO; the walk's return every block (scripts/thru_chain_check.py)
            th_js = work / "thru.json"
            th_cmd = [a.venv, "-u", "scripts/thru_genie_check.py", "gate", "--digikit", a.digikit_sharc, "--json", th_js]
            thc_cmd = [a.venv, "-u", "scripts/thru_chain_check.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                       "--json", work / "thru_chain.json"]
            # and its ColdFire module's instructions a frame in the audio interrupt, the worst of 8 THRU tracks layering
            # (docs/design/system/cf-pool.md 2: a module hook in the interrupt is measured by its lamp's gate)
            thf_cmd = [a.venv, "-u", "scripts/thru_cf_cost.py", "--json", work / "thru_cf.json"]

            def th_body(tdir):
                said = []
                for name, cmd in (("thru", th_cmd), ("thru-chain", thc_cmd), ("thru-cf", thf_cmd)):   # (each its own log)
                    rc, out = run(name, cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                    last = out.strip().splitlines()[-1] if out.strip() else ""
                    if rc != 0 or not last.startswith("PASS"):
                        return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                    said.append("\n".join(l[5:] for l in out.splitlines()
                                         if l.startswith("PASS {") or l in ("PASS chain", "PASS thru-cf")))
                return True, "\n".join(said)[-800:]
            th_what = ("the THRU genie: unit, lamp, ColdFire module, bit for bit to its model, worst block; in the whole "
                       "image one block late; the module's worst frame (SHARC runner, ColdFire)")
            later("thru", th_what, th_what, [th_cmd, thc_cmd, thf_cmd, sorted(EMU_ENV.items())], th_body)

            # 2026-12-28 (2.2, the User: Waverider back as a lamp): dn2mk2 v0.10's wavetable machine as a genie
            # (dnfw.wavegenie; v0.10's model and tables vendored in src/dnfw/wavegenie/v010): the unit relocates within the
            # loader's limit and its lamp is taken by the library, a note, 16 voices on every table and shape, every word
            # random with odd note cells, osc 2 switched under a note: bit for bit to v0.10's live.render_blocks, the model
            # v0.10's own gate held its DSP code to; the release's lamps with it at one power-on (scripts/waverider_genie_check.py gate)
            wv_js = work / "waverider.json"
            wv_cmd = [a.venv, "-u", "scripts/waverider_genie_check.py", "gate", "--digikit", a.digikit_sharc, "--json", wv_js]

            def wv_body(tdir):
                rc, out = run("waverider", wv_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, last[:900] or out[-900:]
                return True, last[5:][:800]
            wv_what = ("the Waverider genie (dn2mk2 v0.10's wavetable machine): its unit and lamp, notes, knobs and odd note "
                       "cells bit for bit to v0.10's model, the release's lamps with it (SHARC runner)")
            later("waverider", wv_what, wv_what, [wv_cmd, sorted(EMU_ENV.items())], wv_body)

            # 2026-12-14 (wish_voice_type: an all-MIDI kit sends MIDI as every voice's type): a voice slot back from
            # MIDI to FM TONE / WAVETONE with its note in the same block, fresh and with stale state, against the
            # frames stock's ColdFire sends (the synth all along): bit for bit from the note on
            # (scripts/sharc_midiv_step.py, the tree's DSP image)
            mvd_js = work / "midivdsp.json"
            mvd_cmd = [a.venv, "-u", "scripts/sharc_midiv_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                       "--json", mvd_js]

            def mvd_body(tdir):
                rc, out = run("midivdsp", mvd_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            mvd_what = "a voice back from MIDI with a note in the same block: bit for bit as stock's, fresh and stale (SHARC runner)"
            later("midivdsp", mvd_what, mvd_what, [mvd_cmd, sorted(EMU_ENV.items())], mvd_body)

            # 2026-11-29 (the User): TB-303, JUNO and ANALOG 2 skip stock's filter 1 (scripts/sharc_ownfilter_step.py,
            # dnfw.waverider.ownfilter, the tree's DSP image): on stock's six filter types their slots play, bit for bit,
            # as on type 6 (no filter) from the next block; WaveTone keeps stock's mapping. Stock machines only never
            # meet the rewrite (stockout)
            of_js = work / "ownfilter.json"
            of_cmd = [a.venv, "-u", "scripts/sharc_ownfilter_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", of_js]

            def of_body(tdir):
                rc, out = run("ownfilter", of_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("ownfilter", "TB-303 / JUNO / ANALOG 2 skip stock's filter 1: as on no filter, bit for bit; WaveTone keeps it (SHARC runner)",
                  "own-filter machines skip stock's filter 1 (SHARC runner)", [of_cmd, sorted(EMU_ENV.items())], of_body)

            # 2026-11-28 (the User): the debug monitor's DSP peek and stack read (scripts/sharc_mbx_step.py, the tree's DSP image): the hook in
            # entry_mark and the packet code in smp's idle / link choice change nothing without a request (the transmit pages, the main mix, the
            # track buffers, L1's state: bit for bit), and with one the answer is what the runner holds, once
            px_js = work / "mbxdsp.json"
            px_cmd = [a.venv, "-u", "scripts/sharc_mbx_step.py", "--image", a.stock, "--digikit", a.digikit_sharc, "--json", px_js]

            def px_body(tdir):
                rc, out = run("mbxdsp", px_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("mbxdsp", "the debug monitor's DSP peek: answers what is asked, once, in a packet; stock's outputs and packets as without it (SHARC runner)",
                  "the debug monitor's DSP peek (SHARC runner)", [px_cmd, sorted(EMU_ENV.items())], px_body)

            # 2026-12-12 (stage 2, plugins.md 9): the DSP loader (scripts/sharc_loader_step.py): the library the lamps bring
            # lands after the DSP is up; TRX-SD's unit goes LIVE and renders bit for bit as the built-in; the boot before's
            # library kept in DDR (M3's DN2 round) is waited out; hostile libraries refused, the built-in plays on
            # (2026-12-14, load on use: docs/design/dsp-load/load-on-use.md) wr_ld serves requests: units copied into L2's
            # pool when a track uses them, removed when none does; MDMA1 modelled at wr_ld's own MDMA instructions
            # (2026-12-18) a step per case: each makes the references it is compared with itself (--own-refs), so each runs alone
            def ld_step(case):
                ld_cmd = [a.venv, "-u", "scripts/sharc_loader_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                          "--only", case, "--own-refs", "--json", work / f"loader-{case}.json"]

                def ld_body(tdir):
                    rc, out = run(f"loader-{case}", ld_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                    last = out.strip().splitlines()[-1] if out.strip() else ""
                    facts = [ln[5:] for ln in out.splitlines() if ln.startswith(f"PASS [{case}] ")]
                    if rc != 0 or not last.startswith("PASS") or len(facts) < 2:
                        return False, "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)[-900:] or out[-900:]
                    return True, f"{len(facts)} checks: {'; '.join(facts[2:] or facts)}"[:800]
                later(f"loader-{case}", EMU_NAMES[f"loader-{case}"], f"the 2.0 DSP loader, case {case} (SHARC runner)",
                      [ld_cmd, sorted(EMU_ENV.items())], ld_body)
            for case in LOADER_STEPS:
                ld_step(case)

            # 2026-11-22 (the User): FILTER 2 in Elektron's per-slot chain (scripts/sharc_f2dsp_step.py, the tree's DSP
            # image): no words or no MAGIC leave every slot as it reached wr_f2; ON, the model bit for bit (SER and PAR);
            # wr_f2 gives back every register; 16 slots DIOD at RES 127 finite (stockout's declaration)
            f2_js = work / "f2dsp.json"
            f2_cmd = [a.venv, "-u", "scripts/sharc_f2dsp_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", f2_js]

            def f2_body(tdir):
                rc, out = run("f2dsp", f2_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("f2dsp", "FILTER 2: OFF leaves the chain as it is, ON the model bit for bit, registers given back (SHARC runner)",
                  "FILTER 2 in Elektron's DSP code (SHARC runner)", [f2_cmd, sorted(EMU_ENV.items())], f2_body)

            # 2026-11-25 (the User, "FILTER 2 like filter 1"): FILTER 2's own envelope, a clone of stock's filter envelope
            # (section 7's 0xb80896, its tables read where stock keeps them): every slot's level and stage after wr_f2 ==
            # stock's filter envelope's, bit for bit, every block, over knob sweeps per stage, DEL, RSET, retriggers and
            # gate offs; stock's own == the law as read (dnfw.filter2.live.Env) (scripts/sharc_f2env_step.py)
            fe_js = work / "f2env.json"
            fe_cmd = [a.venv, "-u", "scripts/sharc_f2env_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", fe_js]

            def fe_body(tdir):
                rc, out = run("f2env", fe_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("f2env", "FILTER 2's envelope: stock's filter envelope cloned, bit for bit, block by block (SHARC runner)",
                  "FILTER 2's envelope against stock's filter envelope (SHARC runner)", [fe_cmd, sorted(EMU_ENV.items())],
                  fe_body)

            # 2026-11-26 (the User: "FILTER 2 = a full copy of filter 1"): every slot a case, filter 1 and FILTER 2 with
            # the same TYPE and values: Elektron's six (LEGACY's TYPE 0, 1, 2) on the same input, output and state bit
            # for bit; TYPE 7..11 against filter 1's ANALOG machine (a2f.asm's slot work), output and state; a comb's
            # ring zero from the image's load, a comb taken running at once, never dry (scripts/sharc_f2stock_step.py)
            fs_js = work / "f2stock.json"
            fs_cmd = [a.venv, "-u", "scripts/sharc_f2stock_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", fs_js]

            def fs_body(tdir):
                rc, out = run("f2stock", fs_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("f2stock", "FILTER 2 = filter 1: Elektron's six, the ANALOG machines and the base-width band bit for bit against filter 1, a comb taken runs at once (SHARC runner)",
                  "FILTER 2 against filter 1, every type (SHARC runner)", [fs_cmd, sorted(EMU_ENV.items())], fs_body)

            # 2026-12-10 (the User's DN2: FILTER 2 SEL's preview passed LEGACY LP/HP, then the whole unit silent, the send
            # FX holding a NaN): the TYPE stepped as the preview steps it, with FILTER 2's DDR words NaN at the start (a
            # unit's memory is not zeros): no NaN or infinity in what FILTER 2 writes nor in the send returns
            # (scripts/sharc_f2switch_step.py)
            fw_js = work / "f2switch.json"
            fw_cmd = [a.venv, "-u", "scripts/sharc_f2switch_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--fill", "nan", "--json", fw_js]

            def fw_body(tdir):
                rc, out = run("f2switch", fw_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[6:][:800]
            later("f2switch", "FILTER 2's TYPE switched as FILTER 2 SEL's preview does, its DDR words NaN at the start: every word it writes and the send returns finite (SHARC runner)",
                  "FILTER 2's TYPE switched, DDR NaN at the start (SHARC runner)", [fw_cmd, sorted(EMU_ENV.items())], fw_body)

            # 2026-12-29 (F2ATK, the User's DN2: FILTER 2 LOWPASS 4 with a slow ATK, every note a burst of ~150 ms, one
            # recording not filtered at all): a slot taking LOWPASS 4 afresh on a note's first block starts at its own
            # cutoff (stock's init passed 1.0), and the filter envelope's trigger waits until the voice's words carry its
            # track (design.TAG_SHIFT): late and fresh slots against the settled reference, filter 1 the stock control,
            # untagged late words the negative control (scripts/sharc_f2atk_step.py)
            fa_js = work / "f2atk.json"
            fa_cmd = [a.venv, "-u", "scripts/sharc_f2atk_step.py", "--image", a.stock, "--digikit", a.digikit_sharc,
                      "--json", fa_js]

            def fa_body(tdir):
                rc, out = run("f2atk", fa_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[5:][:800]
            later("f2atk", "FILTER 2 at a note's start: a slot taking LOWPASS 4 afresh starts settled (no burst), a trigger waits for its voice's own words (SHARC runner)",
                  "FILTER 2 at a note's start (SHARC runner)", [fa_cmd, sorted(EMU_ENV.items())], fa_body)

            # 2026-12-24: FILTER 2 with our voice chain (F2_CHAIN_STEPS): each script says PASS or FAIL a case
            def f2c_step(sid, script, least):
                cmd = [a.venv, "-u", f"scripts/{script}", "--image", a.stock, "--digikit", a.digikit_sharc]

                def body(tdir):
                    rc, out = run(sid, cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                    rows = [ln for ln in out.splitlines() if ln.startswith(("PASS", "FAIL"))]
                    if rc != 0 or len(rows) < least or any(ln.startswith("FAIL") for ln in rows):
                        return False, "\n".join(ln for ln in rows if ln.startswith("FAIL"))[-900:] or out[-900:]
                    return True, f"{len(rows)} cases"
                later(sid, EMU_NAMES[sid], EMU_NAMES[sid], [cmd, sorted(EMU_ENV.items()), [f"at least {least} cases"]], body)
            for sid, (_sw, script, least, _what) in F2_CHAIN_STEPS.items():
                f2c_step(sid, script, least)

            # 2026-12-27 (2.1.1, HITS and ONSET): STRETCH's search and reader with every ALGO (scripts/sharc_stretch_step.py):
            # every case's words as the model's, tolerance 0, and SMOOTH's, BEATS' and PADS' output as main played it before the
            # two new ALGOs (scripts/stretch_golden.json, a sha256 a case)
            str_cmd = [a.venv, "-u", "scripts/sharc_stretch_step.py", "--image", a.stock, "--digikit", a.digikit_sharc, "--jobs", str(STRETCH_LANES)]

            def str_body(tdir):
                rc, out = run("stretch", str_cmd, logs, env={"PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                rows = [ln for ln in out.splitlines() if ln.startswith(("PASS", "FAIL"))]
                if rc != 0 or len(rows) < STRETCH_CASES or any(ln.startswith("FAIL") for ln in rows):
                    return False, "\n".join(ln for ln in rows if ln.startswith("FAIL"))[-900:] or out[-900:]
                return True, f"{len(rows)} cases"
            later("stretch", EMU_NAMES["stretch"], EMU_NAMES["stretch"], [str_cmd, sorted(EMU_ENV.items()), [f"at least {STRETCH_CASES} cases"]],
                  str_body)

        # 6c. the RECORDER screen (v0.22): FUNC+VOICE opens it over any page, its knobs
        # change the recorder and never the track's sound, NO closes it, and the UI keeps
        # drawing throughout (scripts/emu_waverider_menu.py, keys and knob as the panel)
        if "rec_overlay" in lay:
            ov, src = hex(lay["rec_overlay"]), hex(lay["rec_src"])
            # v0.59: then C (MON) on and off, each time the next command's channel word read
            mon, sch = hex(lay["rec_mon"]), hex(lay["rec_sent_chan"])
            # (2026-11-13, the 1.12 gate's blind spots: 1.12 redraws later in the emulator; the stock page came back
            # 60..300 M instructions after NO on clean 1.12, so the waits are longer: the checks are the same)
            # The first screen is taken once the first frame is composed, at most 40 M after the
            # resume (it was a fixed 25 M, which the first frame reached within 0.5 M on some builds)
            steps = (f"firstframe:40,png:p0,mem:{ov}:4,press:17,wait:3,tap:49,wait:3,release:17,"
                     f"wait:60,mem:{ov}:4,png:a1,spin:0:3,wait:15,mem:{src}:4,spin:0:9,wait:15,mem:{src}:4,png:a2,"
                     f"spin:2:3,wait:15,mem:{mon}:4,mem:{sch}:4,png:m1,spin:2:-3,wait:15,mem:{mon}:4,mem:{sch}:4,no,"
                     f"wait:300,mem:{ov}:4,png:a3,wait:15,png:a4")
            js = work / "recorder.json"
            rec_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                                       "--build", bdir, "--snapshot", snap, "--steps", steps,
                                       "--png-dir", work / "recorder", "--json", js]

            def rec_body(tdir):
                rc, out = run("recorder", rec_cmd, logs, env=EMU_ENV, trace=tdir)
                why = out[-800:]
                good = False
                if rc == 0 and js.exists():
                    r = json.loads(js.read_text())
                    ff = r.get("first_frame_at")
                    if ff is None:
                        return False, "no frame composed within 40 M instructions of the resume"
                    m = r["memory"]
                    seen = [int(m[k], 16) for k in (ov, f"{ov}@1", f"{ov}@8")]
                    srcs = [int(m[k], 16) for k in (src, f"{src}@3")]     # v0.41: 3 detents, then 9 more
                    mons = [int(m[k], 16) for k in (mon, f"{mon}@6")]      # v0.59: C on, then off
                    chans = [int(m[k], 16) >> 30 & 1 for k in (sch, f"{sch}@7")]   # MON's bit in the next command
                    shots = [pathlib.Path(r["screens"][n]).read_bytes() for n in ("p0", "a2", "a4", "m1")]
                    good = (seen == [0, 1, 0] and srcs == [0, 3] and mons == [1, 0] and chans == [1, 0]
                            and not r["setter_writes"] and r["screen_frames"] > 0
                            and shots[1] != shots[0] and shots[1] != shots[2] and shots[3] != shots[1])
                    why = (f"overlay {seen}, src {srcs}, MON {mons}, its bit sent {chans}, setter writes "
                           f"{len(r['setter_writes'])}, frames {r['screen_frames']}, first frame at {ff / 1e6:.0f} M")
                return good, ("FUNC+VOICE opens it, knob A moves SRC four detents a choice (3: none, 12: three; v0.41) with no write to the sound, "
                 "C turns MON on and off, the next command carrying it (v0.59), NO closes it, "
                 f"the screen drawn throughout (first frame at {ff / 1e6:.0f} M)"
                              if good else why)
            later("recorder", "recorder screen (ColdFire)", "recorder screen (ColdFire)", [rec_cmd, sorted(EMU_ENV.items())], rec_body)

        # 6d. after a recording (v0.22; v0.25 as the DT2's): SAVING/NORMALIZING (phase 4) on to
        # TRIM once saved; TRIM's ends move (E, H); FUNC + YES plays the preview while held
        # (a command each way, FUNC's release seen); YES on to FILE NAME (spelt by knob and
        # arrows; FUNC + YES inserts, FUNC + NO deletes), YES on to ASSIGN, a [TRIG] key
        # makes track 3 ONESHOT playing the slot (stock's MACHINE SEL commit and setValue)
        # v0.40: the preview's playhead (the owner: it never moved): held, the frame counter
        # moved on 150 twice (6,400 audio frames, as the audio interrupt would count them), the column drawn moves right each time and the
        # screen with it; let go, none (trim_head_x -1, the screen changed again). 2.1 (2026-12-27): the first column is read
        # after one whole redraw pass (pass:20), not a fixed wait:3: on 2.1.0 (177b2f96) wait:3 ended before the UI loop's
        # next redraw, so the column read -1 and p0 was TRIM's screen before the press; after one pass it is drawn (16)
        if "rec_phase" in lay and "rec_pv_on" in lay:
            g = {k: hex(lay.get(k, 0)) for k in ("rec_overlay", "rec_phase", "trim_slot", "trim_n", "trim_s",
                                                  "trim_e", "nm_text", "rec_pv_on", "smp_func_held", "smp_cmds",
                                                  "smp_saved", "trim_head_x", "sn_opens", "sn_results")}
            kit = 0x4210D08C                    # the snapshot's live kit ([0x800052a0])
            snd = hex(kit + 52 + 1163 * 2)      # track 3's sound
            steps = (f"wait:3,mem:0x800052a0:4,mem:{snd}:256,poke:{g['trim_slot']}:00000004,"
                     f"poke:{g['trim_n']}:00017700,poke:{g['trim_s']}:00000000,poke:{g['trim_e']}:00017700,"
                     f"poke:{g['smp_saved']}:00000000,poke:{g['rec_overlay']}:00000001,"
                     f"poke:{g['rec_phase']}:00000004,wait:10,mem:{g['rec_phase']}:4,"
                     f"poke:{g['smp_saved']}:00000001,wait:10,mem:{g['rec_phase']}:4,png:t1,spin:4:5,wait:5,"
                     f"mem:{g['trim_s']}:4,spin:7:-3,wait:5,mem:{g['trim_e']}:4,png:t2,spin:5:2,wait:5,png:tz,"
                     f"mem:{g['smp_cmds']}:4,"
                     f"press:17,wait:2,press:10,pass:20,mem:{g['rec_pv_on']}:4,mem:{g['smp_cmds']}:4,"
                     f"mem:{g['trim_head_x']}:4,png:p0,addl:0x4058f8d4:150,wait:10,mem:{g['trim_head_x']}:4,png:p1,"
                     f"addl:0x4058f8d4:150,wait:10,mem:{g['trim_head_x']}:4,png:p2,"
                     f"release:10,wait:3,release:17,wait:3,mem:{g['rec_pv_on']}:4,mem:{g['smp_func_held']}:4,"
                     f"mem:{g['smp_cmds']}:4,mem:{g['trim_head_x']}:4,png:pr,yes,wait:10,mem:{g['rec_phase']}:4,png:n0,"
                     # v0.54: FILE NAME is the DN2's own NAME screen (NameView, docs/design/sampling/name-screen.md),
                     # spelt with its own keys: UP gives A, RIGHT, UP twice gives B
                     f"mem:{g['sn_opens']}:4,up,wait:5,right,wait:5,up,wait:5,up,wait:5,"
                     f"png:n1,yes,wait:10,mem:{g['rec_phase']}:4,mem:{g['sn_results']}:4,mem:{g['nm_text']}:8,png:a1,tap:27,"
                     f"wait:20,mem:{g['rec_phase']}:4,mem:{snd}:256,png:r1,mem:{lay['trim_zoom']:#x}:4")
            js = work / "recflow.json"
            flow_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                                            "--build", bdir, "--snapshot", snap, "--steps", steps,
                                            "--png-dir", work / "recflow", "--json", js]

            # the harness keys a repeated read of an address by its place among all reads
            # (emu_waverider_menu.py's mem:): the n-th read of VA, worked out from the steps
            reads = [st.split(":")[1] for st in steps.split(",") if st.startswith("mem:")]

            def nth(va, n):
                k = [i for i, x in enumerate(reads) if x == va][n]
                return va if not n else f"{va}@{k}"

            def flow_body(tdir):
                rc, out = run("recorder flow", flow_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and js.exists():
                    r = json.loads(js.read_text())
                    m = r["memory"]
                    ph, cm, pv = g["rec_phase"], g["smp_cmds"], g["rec_pv_on"]
                    phases = [int(m[nth(ph, k)], 16) for k in range(5)]
                    cmds = [int(m[nth(cm, k)], 16) for k in range(3)]
                    before, after = bytes.fromhex(m[snd]), bytes.fromhex(m[nth(snd, 1)])
                    s0, e0 = int(m[g["trim_s"]], 16), int(m[g["trim_e"]], 16)
                    name = bytes.fromhex(m[g["nm_text"]])[:4]
                    nshot = {k: pathlib.Path(r["screens"][k]).read_bytes() for k in ("pr", "n0", "n1")}
                    hx = g["trim_head_x"]
                    heads = [struct.unpack(">i", bytes.fromhex(m[nth(hx, k)]))[0] for k in range(4)] \
                        if "trim_head_x" in lay else None
                    shot = {k: pathlib.Path(r["screens"][k]).read_bytes() for k in ("p0", "p1", "p2", "pr")}
                    facts = {"kit": m["0x800052a0"] == f"{kit:08x}",
                             "phases (v0.54: FILE NAME is the stock NAME screen, phase 5)": phases == [4, 1, 5, 3, 0],
                             "trim": 0 < s0 < e0 < 0x17700,
                             "preview": int(m[pv], 16) == 1 and int(m[nth(pv, 1)], 16) == 0
                             and cmds[1] == cmds[0] + 1 and cmds[2] == cmds[1] + 1
                             and int(m[g["smp_func_held"]], 16) == 0,
                             "v0.40: the preview's playhead moves with it (held: drawn, further on each "
                             "time, the screen changing) and is gone once let go":
                             heads is not None and 4 <= heads[0] < heads[1] < heads[2] <= 123 and heads[3] == -1
                             and shot["p0"] != shot["p1"] != shot["p2"] != shot["pr"],
                             "v0.54: YES on TRIM opens the stock NAME screen (once), drawn, and its keys spell "
                             "the name (UP, RIGHT, UP UP: AB); its YES names the recording and goes on to ASSIGN":
                             int(m[g["sn_opens"]], 16) == 1 and int(m[g["sn_results"]], 16) == 1
                             and name == b"AB\0\0" and nshot["n0"] != nshot["pr"] and nshot["n1"] != nshot["n0"],
                             "oneshot": before[0xDE] != 8 and after[0xDE] == 8,
                             "samp": after[0x6A] == 5,
                             "frames": r["screen_frames"] > 0,
                             "v0.33: F zooms TRIM (drawn)": int(m[f"{lay['trim_zoom']:#x}"], 16) >= 1
                             and pathlib.Path(r["screens"]["tz"]).read_bytes() != pathlib.Path(r["screens"]["t2"]).read_bytes()}
                    good = all(facts.values())
                    why = str(facts) + f" phases {phases} cmds {cmds} name {name} heads {heads}"
                return good, ("SAVING on to TRIM; TRIM's ends move; FUNC + YES previews while held, its playhead "
                              f"moving (columns {heads[:3]}), gone at release; YES on to "
                              "FILE NAME, the stock NAME screen (spelt AB with its keys), YES on to ASSIGN, "
                              "a [TRIG] key makes track 3 ONESHOT on the slot" if good else why)
            later("recflow", "recorder flow (ColdFire)", "recorder flow (ColdFire)", [flow_cmd, sorted(EMU_ENV.items())], flow_body)

        # 6d2. v0.54: the stock NAME screen (docs/design/sampling/name-screen.md). After TRIM's YES the DN2's
        # own NameView is up (phase 5, opened once, drawn); its NO closes it without a name:
        # the recording keeps the one it has and goes on to ASSIGN (phase 3, no result). The
        # negative control: the same keys with the main screen's view pointer (SN_MAIN_VIEW)
        # cleared, which leaves our own naming screen in use (phase 2, nothing opened): the
        # fallback, and proof the facts above see the stock screen and not ours.
        if "sn_opens" in lay and "rec_phase" in lay:
            g2 = {k: hex(lay[k]) for k in ("rec_overlay", "rec_phase", "trim_slot", "trim_n", "trim_s",
                                           "trim_e", "smp_saved", "sn_opens", "sn_results")}
            pre = (f"wait:3,poke:{g2['trim_slot']}:00000004,poke:{g2['trim_n']}:00017700,"
                   f"poke:{g2['trim_s']}:00000000,poke:{g2['trim_e']}:00017700,poke:{g2['smp_saved']}:00000000,"
                   f"poke:{g2['rec_overlay']}:00000001,poke:{g2['rec_phase']}:00000004,wait:10,"
                   f"poke:{g2['smp_saved']}:00000001,wait:10,png:t0,")
            tail = (f"yes,wait:10,mem:{g2['rec_phase']}:4,mem:{g2['sn_opens']}:4,png:s0,no,wait:10,"
                    f"mem:{g2['rec_phase']}:4,mem:{g2['sn_results']}:4,png:s1")
            sn_runs = {}
            for kind, extra in (("stock", ""), ("control", "poke:0x44648980:00000000,")):
                js_ = work / f"stockname_{kind}.json"
                sn_runs[kind] = (js_, [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                                       "--build", bdir, "--snapshot", snap, "--steps", pre + extra + tail,
                                       "--png-dir", work / f"stockname_{kind}", "--json", js_])

            def sn_body(tdir):
                seen = {}
                for kind, (js_, cmd) in sn_runs.items():
                    rc, out = run(f"stock name {kind}", cmd, logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not js_.exists():
                        return False, f"{kind}: " + out[-600:]
                    r = json.loads(js_.read_text())
                    m = r["memory"]
                    ph = g2["rec_phase"]
                    seen[kind] = {"phase_up": int(m[ph], 16), "opens": int(m[g2["sn_opens"]], 16),
                                  "phase_after": int(m[f"{ph}@2"], 16), "results": int(m[g2["sn_results"]], 16),
                                  "drawn": pathlib.Path(r["screens"]["s0"]).read_bytes()
                                  != pathlib.Path(r["screens"]["t0"]).read_bytes(),
                                  "faults": [f for f in r.get("fault_reports", [])]}
                st, ct = seen["stock"], seen["control"]
                facts = {"YES on TRIM: the stock NAME screen up (phase 5), opened once, drawn":
                         st["phase_up"] == 5 and st["opens"] == 1 and st["drawn"],
                         "its NO: closed without a name, on to ASSIGN (phase 3), no result":
                         st["phase_after"] == 3 and st["results"] == 0,
                         "no fault report": not st["faults"] and not ct["faults"],
                         "negative control (no main screen view): our own naming screen (phase 2), "
                         "nothing opened; its NO on to ASSIGN too":
                         ct["phase_up"] == 2 and ct["opens"] == 0 and ct["phase_after"] == 3}
                good = all(facts.values())
                return good, ("the stock NAME screen opens on TRIM's YES and its NO leaves the name, "
                              "on to ASSIGN; with no main view our own screen stands in (control)"
                              if good else f"{facts} {json.dumps({k: {x: y for x, y in v.items() if x != 'faults'} for k, v in seen.items()})}")
            later("stockname", "stock NAME screen: NO, and its fallback (ColdFire)",
                  "stock NAME screen: NO, and its fallback (ColdFire)",
                  [c for _j, c in sn_runs.values()] + [sorted(EMU_ENV.items())], sn_body)

        # 6e. v0.23, SLICE: its menus drawn over the page (the menu, the grid dialog, the
        # editor with a slice table), the editor's keys and knobs moving the picked slice;
        # and in KEYBOARD mode on a SLICE track (SLCE NOTE) each key plays its own note's slice,
        # as the DT2 (v0.48; v0.26..v0.47 ranked the keys' notes): trig 9 C, 10 D, 2 C#
        if "slc_state" in lay:
            import struct as _st                # noqa: PLC0415
            g = {k: hex(lay[k]) for k in ("slc_state", "slc_nfr", "slc_ns", "slc_cur", "slc_sl", "wr_draws")}
            from dnfw.sampler import machines as SMx    # noqa: PLC0415
            hires = hex(SMx.MIRROR + 0x78000)
            pat = bytes((k * 37) % 200 for k in range(1024)).hex()
            tb = _st.pack(">9I", 0, 30000, 0, 36000, 70000, 40000, 72000, 140000, 72000).hex()
            kit = 0x4210D08C
            pk = ",".join(f"poke:{kit + 52 + 1163 * t + 0xDE:#x}:0d,poke:{kit + 52 + 1163 * t + 108:#x}:0000"
                          for t in range(16))
            # v0.42: the menus poked over the SLICE track's page itself (slice.c closes a menu whose
            # page the screen does not draw: NiKo's GRID report), not over the snapshot's page
            steps = (f"wait:2,{pk},tap:2,wait:10,png:p0,poke:{g['slc_state']}:00000001,wait:6,png:m,"
                     f"poke:{g['slc_state']}:00000002,wait:6,png:g,"
                     f"poke:{hires}:{pat},poke:{g['slc_nfr']}:00023280,poke:{g['slc_ns']}:00000003,"
                     f"poke:{g['slc_cur']}:00000000,poke:{g['slc_sl']}:{tb},poke:{g['slc_state']}:00000004,"
                     f"wait:6,png:e1,right,wait:5,spin:4:6,wait:5,png:e2,mem:{g['slc_cur']}:4,"
                     f"mem:{g['slc_sl']}:36,"
                     # v0.26: FUNC + RIGHT splits the picked slice in two, FUNC + LEFT removes it
                     f"press:17,wait:2,right,wait:3,release:17,wait:3,mem:{g['slc_ns']}:4,mem:{g['slc_sl']}:48,"
                     f"press:17,wait:2,left,wait:3,release:17,wait:3,mem:{g['slc_ns']}:4,"
                     # v0.27: FUNC held, E moves the start at its normal step (FUNC + YES's preview between moves)
                     f"mem:{g['slc_cur']}:4,mem:{g['slc_sl']}:36,press:17,wait:2,spin:4:3,wait:5,release:17,wait:3,"
                     f"mem:{g['slc_sl']}:36,"
                     f"no,wait:6,mem:{g['slc_state']}:4,"
                     # v0.33: YES on the SLICE track's page answers (the menu, or NO SAMPLE ON
                     # SAMP) after MACHINE SEL (FUNC + SRC, NO: its keys' releases never reach the
                     # mod, so SRC stayed "held" and every YES went to stock: the owner's dead
                     # SLICE/GRID menus, reproduced) and a FUNC combo on the page (FUNC + LEFT)
                     f"{pk},tap:2,wait:10,func-src,wait:20,no,wait:10,png:y0,press:17,wait:2,left,wait:3,release:17,wait:6,mark:{g['wr_draws']}:4,press:10,until-shown:{g['wr_draws']}:10,png:y1,release:10,wait:6,"
                     f"no,wait:6,tap:18,wait:6,press:33,wait:6,release:33,wait:6,press:34,wait:6,release:34,wait:6,"
                     f"press:26,wait:6,release:26,wait:6")
            js = work / "slice.json"
            slc_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                                          "--build", bdir, "--snapshot", snap, "--steps", steps,
                                          "--regs-at", "0x400576ca", "--frame-clock",
                                          "--png-dir", work / "slice", "--json", js]
            # 2026-11-15: --frame-clock (FRAMES moves as the UI runs; the menu emulator runs no audio ISR, so
            # it stood at 0). Without it the editor's COULD NOT SAVE (the poked editor's slot is slice.c's -1)
            # stayed up for good, and YES's answer here, NO SAMPLE ON SAMP (the SAMP slot is empty on our
            # snapshots), was drawn only by chance (page.c redraws a note only once FRAMES has moved). y1 is
            # taken while YES is held, inside the answer's 1.5 s: `yes` (a 2 M tap, a 10 M settle) outlasted it.
            # 2026-11-20: y1 is taken once the first screen draw after YES's press has gone to the panel (until-shown
            # on wr_draws: a frame sent with the draw counter moved; 0.25 M steps, at most 10 M), not at a fixed
            # +4 M. The UI draws on its own pass cycle (about every 4.25 M here) and the note is up for about
            # 3.75 M, so a fixed sample saw it only by the cycle's phase, which
            # moves with every build's code: from 736e511a (LFO4 off by default) the first draw after the press came
            # at +4.25 M and y1 at +4.0 M saw the page unchanged, though the box was drawn as before (measured: the
            # draw after the press brings it in every build; shifting the press by 0.5 M brought it back in time).
            # The fact now also wants that draw, and the box pixel for pixel as v0.59 drew it (SLICE_NOTE_REF; the track box SYN since v0.79,
            # knob C the OCT box since 2026-12-25: the only pixels that changed then).

            # v0.40 (a user: "sometimes EDIT SLICE POINTS or CREATE SLICE GRID returns CANNOT
            # READ IT"): the menus opened again and again, TR.DET OFF and ON, after CLEAR SLICE
            # GRID and not, while other link work is in flight (the loader, TRIM's read of another
            # slot, LOAD TO PROJECT, a preview, refused chunk reads, a take saving and
            # normalising into the slot, a project switch): each must reach the editor with the
            # slot's waveform and its grid kept; and the editor's LINKED points (the DT2's, knob
            # A): START moves the previous END, END the next START, bounded; UNLINKED as before
            # (emu_waverider_menu.py's link16 scenario slicebusy, the +Drive and DSP played)
            busy_cmd = None
            if "slc_linked" in lay:
                bsyms = work / "slicebusy_syms.json"
                bsyms.write_text(json.dumps({k: v for k, v in lay.items() if k.startswith(("smp_", "slc_")) or k == "wr_draws"}))
                busy_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT,
                            "--build", bdir, "--snapshot", snap, "--steps", f"link16:{bsyms}:slicebusy",
                            "--png-dir", work / "slicebusy"]

            def slc_note_is_ref(png):
                """The screen at PNG is the reference's, pixel for pixel (lit or not, as the glass shows it)."""
                import numpy as np                      # noqa: PLC0415
                from PIL import Image                   # noqa: PLC0415

                def lit(f):                             # (v0.80.1: below the title strip, rows 10.. of 64: stock's
                    im_ = np.array(Image.open(f).convert("L")) > 128   # page-name pop-up, "Slice (1/2)", is now
                    return im_[im_.shape[0] * 10 // 64:]                # drawn over our pages there, upstream v0.80)
                a_, b_ = lit(png), lit(SLICE_NOTE_REF)
                return a_.shape == b_.shape and bool((a_ == b_).all())

            def slc_body(tdir):
                rc, out = run("slice menus", slc_cmd, logs, env=EMU_ENV, trace=tdir)
                busy_ok, busy_why = True, ""
                if busy_cmd:
                    brc, bout = run("slice busy", busy_cmd, logs, env=EMU_ENV, trace=tdir)
                    busy_ok = brc == 0 and re.findall(r"link16 slicebusy: .*\"ok\": (true|false)", bout) == ["true"]
                    busy_why = "" if busy_ok else " slicebusy: " + bout[-1500:]
                why, good = out[-800:] + busy_why, False
                if rc == 0 and js.exists():
                    r = json.loads(js.read_text())
                    m = r["memory"]
                    shots = {n: pathlib.Path(r["screens"][n]).read_bytes() for n in ("p0", "m", "g", "e1", "e2", "y0", "y1")}
                    table = list(_st.unpack(">9I", bytes.fromhex(m[g["slc_sl"]])))
                    notes = [int(x["D4"], 16) for x in r["regs_at"].get("0x400576ca", [])]
                    split = list(_st.unpack(">12I", bytes.fromhex(m[f"{g['slc_sl']}@3"])))
                    facts = {"drawn": len({shots[n] for n in ("p0", "m", "g", "e1", "e2")}) >= 4,
                             "v0.33: YES after FUNC + LEFT answers on a SLICE page": shots["y0"] != shots["y1"]
                             and [u[3] for u in r.get("until", []) if u[:2] == ["shown", g["wr_draws"]]] == [True]
                             and slc_note_is_ref(r["screens"]["y1"]),
                             "picked": int(m[g["slc_cur"]], 16) == 1,
                             "start moved": table[3] > 36000 and table[:3] == [0, 30000, 0],
                             # slice 2 (start s, end 70000) split at its middle: s..mid, mid..70000
                             "split": int(m[g["slc_ns"]], 16) == 4 and split[3] == table[3]
                             and split[6] == split[3] + (70000 - split[3]) // 2 == split[4]
                             and split[7] == 70000
                             and split[9:12] == [72000, 140000, 72000],   # slice 3, as it was
                             "removed": int(m[f"{g['slc_ns']}@4"], 16) == 3,
                             "FUNC + E: the normal step": (lambda c, a, b: b[3 * c] - a[3 * c] >= 3 * (0x23280 // 128))(
                                 int(m[f"{g['slc_cur']}@5"], 16),
                                 _st.unpack(">9I", bytes.fromhex(m[f"{g['slc_sl']}@6"])),
                                 _st.unpack(">9I", bytes.fromhex(m[f"{g['slc_sl']}@7"]))),
                             "closed": int(m[g["slc_state"]], 16) == 0,
                             # v0.48 (the owner: the DT2's stock behaviour): each key its own
                             # note, the DSP the slice (note - C1) wrapped. The notes are
                             # stock's: the same snapshot, keys (trig 9, 10, 2) and call site
                             # on stock OS 1.11 give 60, 63, 75 (its project's KEYBOARD is a
                             # scale, not chromatic; measured 2026-11-10)
                             "slice notes": notes == [60, 63, 75]}
                    good = all(facts.values()) and busy_ok
                    why = str(facts) + f" notes {notes}" + busy_why
                return good, ("menu, grid dialog and editor drawn; RIGHT picks slice 2, E moves its start, NO "
                 "closes; FUNC + RIGHT splits slice 2, FUNC + LEFT removes it; FUNC + E moves at the normal step; KEYBOARD on a SLICE track: each key its own note, stock's (trig 9, 10, 2: 60, 63, 75, as stock OS 1.11 gives), the slice that note's, as the DT2's"
                              + ("; v0.40: EDIT SLICE POINTS and CREATE SLICE GRID (TR.DET OFF, ON, after CLEAR) reach the "
                                 "editor every time while the loader, TRIM's read, LOAD TO PROJECT, a preview, refused reads, "
                                 "a take saving and normalising, a project switch are in flight; LINKED START/END move the "
                                 "neighbour, bounded; UNLINKED as before" if busy_cmd else "")
                              if good else why)
            later("slice", "SLICE menus and SLICES keys (ColdFire)", "SLICE menus and SLICES keys (ColdFire)",
                  [slc_cmd, busy_cmd, sorted(EMU_ENV.items()), hashlib.sha256(SLICE_NOTE_REF.read_bytes()).hexdigest()],
                  slc_body)

        # 6f2. v0.90 (the owner, 2026-12-06: the slice keys "sequentially (and across pages)" with
        # KEYBOARD folded in C chromatic): emu_slices_fold.py calls slc_keynotes against stock's
        # KEYNOTES: GRID 4..64 and SLICE 5, 7, 40 slices in order, pages by octave, none past the
        # last; every other state (NORMAL, another scale, root D, SLCE at a slice, no slices, FM,
        # ONESHOT) byte for byte stock's notes
        if "slc_fold_n" in lay:
            fsyms = work / "slices_fold_syms.json"
            fsyms.write_text(json.dumps({k: lay[k] for k in ("slc_keynotes", "slc_fold_n", "slc_sl", "smp_dir_ok")}))
            fold_cmd = [a.venv, "-u", "scripts/emu_slices_fold.py", "--root", ROOT, "--build", bdir,
                        "--snapshot", snap, "--syms", fsyms, "--work", work / "slices_fold",
                        "--python", a.venv]

            def fold_body(tdir):
                rc, out = run("slices fold", fold_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and re.findall(r'slices-fold: \{"ok": (true|false)', out) == ["true"]
                return good, ("[TRIG] k is slice k (+16 an octave, none past the last) when folded in C "
                              "chromatic; every other state stock's notes" if good else out[-1500:])
            later("slices-fold", "slice keys in order, KEYBOARD folded in C chromatic (ColdFire)",
                  "slice keys in order, KEYBOARD folded in C chromatic (ColdFire)",
                  [fold_cmd, sorted(EMU_ENV.items())], fold_body)

        # 6g. v0.25, GRID's ALLOCATE SLICE (YES on a GRID track's page): trigs placed on steps
        # 1, 3, 5 in GRID RECORDING; CREATE LINEAR LOCKS locks slices 1, 2, 3 on them (the
        # stock's own lock calls, read back through its GET); RANDOM twice, then NO exits with
        # RANDOM's locks kept (v0.60, impbox: as the DT2; NO used to put the linear ones back)
        if "slc_alloc_n" in lay:
            from dnfw.sampler import machines as SMx    # noqa: PLC0415
            sid = SMx.SLICE_REC
            kit = 0x4210D08C
            get = ",".join(f"call:0x40037c52:0:{sid}:{k},wait:2" for k in (0, 2, 4))
            steps = (f"wait:3,poke:{kit + 52 + 0xDE:#x}:0c,wait:4,tap:2,wait:6,tap:19,wait:6,tap:25,wait:4,"
                     f"tap:27,wait:4,tap:29,wait:4,tap:19,wait:6,yes,wait:6,png:m,yes,wait:6,"
                     f"mem:{lay['slc_alloc_n']:#x}:4,{get},yes,wait:6,down,wait:3,yes,wait:6,yes,wait:6,{get},"
                     f"no,wait:6,mem:{lay['slc_state']:#x}:4,{get}")
            # v0.42 (NiKo, v0.40): CREATE RANDOM LOCKS stays open after its YES; another track
            # (TRACK + [TRIG 2]) must close it, YES there must not open it again, and back on the
            # GRID track YES opens it, a page key (tap 5) closes it, YES there not again
            letgo = "slc_letgo" in lay
            if letgo:
                st_, lg_ = f"{lay['slc_state']:#x}", f"{lay['slc_letgo']:#x}"
                steps += (f",yes,wait:6,down,wait:3,yes,wait:6,mem:{st_}:4,"
                          f"press:16,wait:2,press:26,wait:3,release:26,wait:2,release:16,wait:10,"
                          f"mem:0x42432a6c:1,mem:{st_}:4,mem:{lg_}:4,png:t2,yes,wait:8,mem:{st_}:4,png:t2y,no,wait:6,yes,wait:8,mem:{st_}:4,no,wait:6,"
                          f"press:16,wait:2,press:25,wait:3,release:25,wait:2,release:16,wait:10,"
                          f"yes,wait:6,mem:{st_}:4,tap:5,wait:10,mem:{st_}:4,yes,wait:8,mem:{st_}:4,png:p5y,"
                          f"no,wait:4,tap:2,wait:8")
            js = work / "alloc.json"
            al_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", steps, "--png-dir", work / "alloc", "--json", js]

            def al_body(tdir):
                rc, out = run("grid allocate", al_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and js.exists():
                    r = json.loads(js.read_text())
                    m = r["memory"]
                    d0 = [c["d0"] for c in r["direct_calls"]]
                    sts = [int(v, 16) for k, v in m.items() if k.split("@")[0] == hex(lay["slc_state"])]
                    facts = {"three trigs locked": int(m[hex(lay["slc_alloc_n"])], 16) == 3,
                             "linear: slices 1, 2, 3": d0[:3] == [512, 1024, 1536],
                             "closed": sts[:1] == [0],
                             # v0.60 (impbox): NO exits and keeps RANDOM's locks, as the DT2 does
                             "RANDOM changed the locks": d0[3:6] != [512, 1024, 1536],
                             "RANDOM's locks are slices": all(v % 512 == 0 and 512 <= v <= 63 * 512 for v in d0[3:6]),
                             "NO keeps RANDOM's locks": len(d0) >= 9 and d0[6:9] == d0[3:6]}
                    if letgo:
                        trk = [int(v, 16) for k, v in m.items() if k.split("@")[0] == "0x42432a6c"]
                        lgv = [int(v, 16) for k, v in m.items() if k.split("@")[0] == hex(lay["slc_letgo"])]
                        facts.update({"RANDOM stays open after YES": sts[1:2] == [5],
                                      "on track 2": trk == [1],
                                      "another track closes it": sts[2:3] == [0] and lgv[:1] >= [1],
                                      "YES on track 2 opens nothing": sts[3:4] == [0],
                                      "YES again on track 2 opens nothing": sts[4:5] == [0],
                                      "back: YES opens it": sts[5:6] == [5],
                                      "a page key closes it": sts[6:7] == [0],
                                      "YES off the page opens nothing": sts[7:8] == [0]})
                    good = all(facts.values())
                    why = str(facts) + f" {d0} states {sts}"
                return good, ("GRID's ALLOCATE SLICE: LINEAR locks slices 1..3 on three placed trigs; RANDOM "
                              "changes them and NO exits keeping them" + ("; v0.42: open RANDOM lets go on another track and on another "
                              "page, and YES there opens nothing" if letgo else "") if good else why)
            later("alloc", "GRID allocate slice locks (ColdFire)", "GRID allocate slice locks (ColdFire)", [al_cmd, sorted(EMU_ENV.items())], al_body)

        # 6f. v0.25: the sample pages' playhead (the DSP's positions, poked as the link would
        # leave them), the DT2-style sample list (it opens on SAMP's change; DOWN moves SAMP,
        # NO puts it back and closes it), the folder browser (FUNC + YES: a folder entered, a
        # sample picked sets SAMP and closes both), and modulation on SAMP moved through the
        # loaded slots (smp_mod_apply, called on the parameter mirror)
        if "smp_mod_apply" in lay:
            from dnfw.sampler import machines as SMx    # noqa: PLC0415
            M = SMx.MIRROR
            kit = 0x4210D08C
            snd0 = kit + 52
            samp0 = snd0 + 0x6A

            def samp_all(v):                    # (2026-11-14: and a redraw asked, as a load of the value asks one: 1.12
                # redraws a poked value only when asked, so the list's NO put back a slot it had not seen drawn)
                return [f"poke:{kit + 52 + 1163 * t + 0x6A:#x}:{v:02x}00" for t in range(16)] + [
                    f"poke:{lay['smp_overlay_dirty']:#x}:00000001"]
            d = bytearray(0x1000)
            struct.pack_into("<II", d, 0, 0x31504D53, 4)
            for k, (fr, nm) in enumerate([(48000, "KICK"), (96000, "SHS_HAU"), (0, ""), (24000, "SNARE")]):
                if fr:
                    struct.pack_into("<IIfI", d, 8 + 16 * k, 0x84001000 + 0x40000 * k, fr, 1.0, 1)
                d[0x808 + 8 * k:0x808 + 8 * k + len(nm)] = nm.encode()
            ov = bytes((40 + (j * 7) % 150) for j in range(100))
            fb, sb = SMx.META_FOLDER_BYTES, SMx.META_SLOT_BYTES
            mt = bytearray(SMx.META_BYTES)
            struct.pack_into("<III", mt, 0, SMx.META_MAGIC, 1, 2)
            mt[12:22] = b"drum_loops"
            mt[12 + fb:12 + fb + 5] = b"loops"
            for k in range(128):
                mt[12 + SMx.META_FOLDERS * fb + sb * k] = 0xFF
            for k, f, nm in ((0, 0, "kick"), (1, 1, "shs_haunt_tape_56_drum_lo"), (3, 0xFF, "snare")):
                r0 = 12 + SMx.META_FOLDERS * fb + sb * k
                mt[r0] = f
                mt[r0 + 4:r0 + 4 + len(nm)] = nm.encode()
            cell = 0x800068E4 + 34 + 86
            mem = lambda va, n=4: f"mem:{va:#x}:{n}"          # noqa: E731
            st = ["wait:2"] + [f"poke:{kit + 52 + 1163 * t + 0xDE:#x}:08" for t in range(16)] + samp_all(2)
            st += [f"poke:{M:#x}:{d[:0xC10].hex()}"] + [f"poke:{M + 0x1000 + 100 * k:#x}:{ov.hex()}" for k in (0, 1, 3)]
            st += [f"poke:{M + 0x80000:#x}:{mt.hex()}", f"poke:{lay['smp_dir_ok']:#x}:00000001",
                   f"poke:{lay['smp_meta_ok']:#x}:00000001"]
            base = list(st)                     # (the pool as loaded: 6i starts from it too)
            st += ["wait:6", "tap:2", "wait:6", "png:p2", f"poke:{lay['smp_periods']:#x}:00000000",
                   f"poke:{lay['smp_pos_at']:#x}:00000000", f"poke:{lay['smp_pos']:#x}:" + "8000" * 16,
                   "wait:12", "png:ph1", f"poke:{lay['smp_pos']:#x}:" + "C000" * 16, "wait:36", "png:ph2"]
            # v0.40 (owner: "the slice machine's on-screen indicators are a little slow to catch
            # up"): the DSP's packets through smp_pos_in, two voices on the page's track (the
            # snapshot's table gives every voice to track 1, the active one): a note at 0x2000,
            # then a second at 0xA000 while the first still sounds -- the playhead is the NEWER
            # note's (v0.30..v0.39: the lower position's, the older note's until it ended);
            # then the first voice retriggered at 0xE000: that one. Each moved column is drawn by the
            # next UI pass after 40 frames (the emulator's frame counter moves only by addl);
            # a playhead that stays in its column asks for no redraw
            # (2026-11-16, v0.56.2: "the next UI pass" is one pass of the redraw routine, `pass:`, not a wait:3.
            # Measured on v0.56.1 and v0.56.2 alike: the loop wakes about every 4.4 M here and draws at every
            # wake (stock asks it), so wait:3 held a pass or none by its phase alone -- v0.56.1 passed by it, and
            # lfo4's code moved the phase ~1 M -- and "a still one not redrawn" was never measured by the draw
            # count. The playhead's own part is its redraw ask, smp_wants_redraw(), read after each packet: asked
            # when the column moved, not when it stayed; and a moved one is drawn by the next pass)
            ph_sym = W.SPEC.get("c_text_symbols", {})
            ph_new = "smp_pos_in" in lay       # (and smp_wants_redraw beside it: a build without it fails here)
            ph_cmd, phjs = None, work / "playhead.json"
            if ph_new:                          # (a run of its own: the list's steps below are timed)
                F_ = "0x4058f8d4"
                pkt = 0x46A23000                 # (above the harness's call stack: SENTINEL + 0x2C00)
                per = f"{lay['smp_periods']:#x}"

                def packet(n, v0, v1):
                    return [f"poke:{per}:{n:08x}", f"poke:{pkt:#x}:{v0:04x}{v1:04x}" + "ffff" * 14,
                            f"call:{lay['smp_pos_in']:#x}:{pkt:#x}", f"addl:{F_}:40",
                            f"call:{ph_sym['smp_wants_redraw']:#x}", mem(lay["wr_draws"]), "pass:30"]
                ps = base + ["wait:6", "tap:2", "wait:6", "png:v0", "mem:0x42432a6c:1"]
                for n, v0, v1, nm in ((100, 0x2000, 0xFFFF, "v1"), (101, 0x2100, 0xA000, "v2"),
                                      (102, 0x2108, 0xA008, "v3"), (103, 0xE000, 0xA010, "v4")):
                    ps += packet(n, v0, v1) + [f"call:{lay['smp_playhead']:#x}:0", f"png:{nm}", mem(lay["wr_draws"])]
                ph_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                          "--snapshot", snap, "--steps", ",".join(ps), "--png-dir", work / "playhead", "--json", phjs]
            st += ["tap:2", "wait:6"]
            # v0.27: SAMP set without a turn (TRACK + PLAY's clear, a load) leaves the list
            # closed; a turn of SAMP (encoder D) opens it
            # (the emulator's encoders do not move a stock page's value, so a turn is the stock
            # setter's own call of smp_quant on SAMP's slot, then the value it writes)
            def turn(v):                        # (and a redraw asked for, as the turn's own would)
                return [f"call:{lay['smp_quant']:#x}:sound0:{SMx.RECORDS[SMx.SAMP_REC][0]}:{v << 8:#x}",
                        f"poke:{samp0:#x}:{v:02x}00", f"poke:{lay['smp_overlay_dirty']:#x}:00000001"]
            st += samp_all(3) + [f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:10", "png:l0",
                                 mem(lay["smp_lst_open"])]      # (redrawn: the change is seen, and opens nothing)
            st += samp_all(2) + ["wait:10"] + turn(4) + ["wait:10", "png:l1", mem(lay["smp_lst_open"]), "down",
                                 "wait:8", "png:l2", mem(samp0, 2), "no", "wait:8", "png:l3", mem(samp0, 2),
                                 mem(lay["smp_lst_open"])]
            st += samp_all(2) + ["wait:10"] + turn(3) + ["wait:10", "png:l4", "press:17", "wait:2", "yes", "wait:2", "release:17",
                                 "wait:8", "yes", "wait:6", "png:b1", mem(lay["smp_fb_open"]), "yes", "wait:8", "png:b2",
                                 mem(lay["smp_fb_folder"]), "down", "wait:2", "yes", "wait:8", "png:b3t",
                                 mem(samp0, 2), mem(lay["smp_fb_open"]),
                                 "right", "wait:6", "yes", "wait:8", "png:b3",
                                 mem(samp0, 2), mem(lay["smp_fb_open"]), mem(lay["smp_lst_open"])]
            # (v0.33: YES on a sample in PROJECT RAM ticks it, as the DT2's; RIGHT, LOAD TRK assigns)
            # (v0.31: FUNC + YES opens on the two stores, the cursor on PROJECT RAM: YES enters it)
            # the SAMPLE ACTION menu: into "loops", RIGHT on its sample, DELETE, asked, YES
            st += samp_all(3) + ["wait:10"] + turn(2) + ["wait:10", "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:8",
                                 "yes", "wait:6", "down", "wait:4", "yes", "wait:6", "right", "wait:6", "png:m1", "down", "wait:3",
                                 "down", "wait:3", "yes", "wait:6", "png:m2", "yes", "wait:8", "png:m3",
                                 mem(M + 8 + 16 + 4, 4)]
            # (v0.30: the reach scaled by depth over the loaded samples, held at the ends. The
            # DELETE above emptied slot 1, so two are loaded: slots 0 and 3. SAMP 1 (slot 0):
            # +43 one sample on (SAMP 4), +125 to the last and no further (SAMP 4), +1 none
            # (SAMP 1). v0.29's first form set SAMP 2, the slot just deleted, and counted three)
            # (v0.40: the reference is the voice's target cell, the sound's value or the trig's
            # lock: SAMP 1 there as the sound's, as stock's sync puts it)
            st += [f"poke:0x800052a8:{snd0:08x}", f"poke:{samp0:#x}:0100", f"poke:{cell - 0x800068E4 + 0x80003AF0:#x}:0100",
                   f"onpc:0x400db390:{cell:#x}:2c00",
                   f"call:{lay['smp_mod_apply']:#x}:0x800068e4", mem(cell, 2),
                   f"onpc:0x400db390:{cell:#x}:7e00", f"call:{lay['smp_mod_apply']:#x}:0x800068e4", mem(cell, 2),
                   f"onpc:0x400db390:{cell:#x}:0200", f"call:{lay['smp_mod_apply']:#x}:0x800068e4", mem(cell, 2)]
            # (v0.45: smp_mod_apply sets SAMP to the target first -- a slot never glides -- and
            # then runs the stock apply, which adds the modulation: the modulated value goes in
            # where that apply adds it, on its entry, not before the call)
            js = work / "samplist.json"
            sl_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(st), "--png-dir", work / "samplist", "--json", js]

            def sl_body(tdir):
                rc, out = run("sample list", sl_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and js.exists():
                    r = json.loads(js.read_text())
                    m = r["memory"]
                    shots = {n: pathlib.Path(r["screens"][n]).read_bytes() for n in ("p2", "ph1", "ph2", "l1", "b1", "b2")}
                    lo, fo, ff = (hex(lay[k]) for k in ("smp_lst_open", "smp_fb_open", "smp_fb_folder"))
                    sp, ce = hex(samp0), hex(cell)
                    o = 0
                    facts = {"playhead drawn and moving": len({shots["p2"], shots["ph1"], shots["ph2"]}) == 3,
                             "v0.27: SAMP set without a turn leaves the list closed": int(m[lo], 16) == 0,
                             "list opens on a turn": int(m[f"{lo}@{1 + o}"], 16) == 1,
                             "DOWN moves SAMP": m[sp] == "0500",
                             "NO puts it back and closes": m[f"{sp}@{3 + o}"] == "0200" and int(m[f"{lo}@{4 + o}"], 16) == 0,
                             "browser opens, a folder entered": int(m[fo], 16) == 1 and int(m[ff], 16) == 0
                             and shots["b1"] != shots["b2"],
                             "v0.33: YES on a sample ticks it: SAMP kept, the browser up":
                             m[f"{sp}@{7 + o}"] == "0300" and int(m[f"{fo}@{8 + o}"], 16) == 1,
                             "RIGHT, LOAD TRK: SAMP, both closed": m[f"{sp}@{9 + o}"] == "0100" and int(m[f"{fo}@{10 + o}"], 16) == 0
                             and int(m[f"{lo}@{11 + o}"], 16) == 0,
                             "DELETE in the SAMPLE ACTION menu empties the slot": m[hex(M + 28)] == "00000000"
                             and len({pathlib.Path(r["screens"][n]).read_bytes() for n in ("m1", "m2", "m3")}) == 3,
                             "modulated SAMP through the loaded slots, by depth, held at the last":
                             [m[ce], m[f"{ce}@{14 + o}"], m[f"{ce}@{15 + o}"]] == ["0400", "0400", "0100"]}
                    if ph_new:
                        prc, pout = run("playhead", ph_cmd, logs, env=EMU_ENV, trace=tdir)
                        pr = json.loads(phjs.read_text()) if prc == 0 and phjs.exists() else {"memory": {}, "screens": {}}
                        newest, drawn, why_ph = gate_playhead.playhead_fact(
                            pr, lay["smp_playhead"], ph_sym["smp_wants_redraw"], lay["wr_draws"])
                        facts["v0.40: the newest note's playhead (0x2000, then 0xA000 over 0x2100, 0xA008, the first voice again at 0xE000)"] = newest
                        facts["v0.40: a moved playhead drawn at the next pass, a still one not redrawn"] = drawn
                    else:
                        why_ph = ""
                    good = all(facts.values())
                    why = str(facts) + why_ph
                return good, ("the playhead drawn where the DSP says"
                              + ("; v0.40: the newest note's, drawn at the next pass when its column moves, no redraw when it does not"
                                 if ph_new else "") + "; SAMP set without a turn opens nothing, a turn opens the list, DOWN moves it, NO "
                              "puts it back; FUNC + YES's browser enters a folder, YES ticks a sample and RIGHT, LOAD TRK assigns it; "
                              "its SAMPLE ACTION menu deletes; modulation on SAMP steps through the loaded slots" if good else why)
            later("samplist", "sample list, browser, playhead (ColdFire)", "sample list, browser, playhead (ColdFire)", [sl_cmd, ph_cmd, sorted(EMU_ENV.items())], sl_body)

            # 6i. v0.29: multi-select in the browser (a user's report: no way to delete all the
            # samples sent in). At the top, FUNC + YES marks every sample of "drum_loops"
            # (kick); RIGHT on "loops" opens its menu, SELECT ALL marks its sample; RIGHT,
            # DELETE: "DELETE 2?", YES: slots 0 and 1 emptied, the snare (no folder) kept; the
            # marks cleared, the browser still up, and the two emptied folders no longer shown
            if "smp_fb_mark_count" in lay:
                fbc, fbm = lay["smp_fb_count"], lay["smp_fb_mark_count"]
                lead = ["wait:6", "tap:2", "wait:6", f"poke:{lay['smp_periods']:#x}:00000000",     # (as 6f: the
                        f"poke:{lay['smp_pos_at']:#x}:00000000", "wait:12", "tap:2", "wait:6"]      # clock set)
                ms = base + lead + samp_all(3) + [f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:10"] + turn(2) + [
                    "wait:10", "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:8", "yes", "wait:6",
                    f"call:{fbc:#x}",
                    "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:6", "png:s1", f"call:{fbm:#x}",
                    "down", "wait:4", "right", "wait:6", "png:s2", "yes", "wait:6", f"call:{fbm:#x}",
                    "right", "wait:6", "down", "wait:3", "png:s3", "yes", "wait:6", "png:s4", "yes", "wait:10",
                    "png:s5", mem(M + 8), mem(M + 24), mem(M + 56), f"call:{fbm:#x}", mem(lay["smp_fb_open"]),
                    f"call:{fbc:#x}"]
                mjs = work / "multisel.json"
                ms_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                          "--snapshot", snap, "--steps", ",".join(ms), "--png-dir", work / "multisel", "--json", mjs]

                def ms_body(tdir):
                    rc, out = run("multi-select", ms_cmd, logs, env=EMU_ENV, trace=tdir)
                    why, good = out[-800:], False
                    if rc == 0 and mjs.exists():
                        r = json.loads(mjs.read_text())
                        m, calls = r["memory"], [c.get("d0") for c in r.get("direct_calls", [])]
                        shots = [pathlib.Path(r["screens"][n]).read_bytes() for n in ("s1", "s2", "s3", "s4", "s5")]
                        d0 = [int(str(x), 0) if x is not None else None for x in calls][1:]   # (the first: the turn's smp_quant)
                        facts = {"the top: three items (two folders, INCOMING)": d0[:1] == [3],
                                 "FUNC + YES on a folder marks its sample": d0[1:2] == [1],
                                 "SELECT ALL on the second folder: two marked": d0[2:3] == [2],
                                 "DELETE 2: slots 0 and 1 emptied, the snare kept": m[hex(M + 8)] == "00000000"
                                 and m[hex(M + 24)] == "00000000" and m[hex(M + 56)] != "00000000",
                                 "the marks cleared, the browser up, only INCOMING left":
                                 d0[3:5] == [0, 1] and int(m[hex(lay["smp_fb_open"])], 16) == 1,
                                 "each step drawn": len(set(shots)) == 5}
                        good = all(facts.values())
                        why = f"{facts} d0={d0}"
                    return good, ("FUNC + YES marks a folder's samples; SELECT ALL a folder's; DELETE takes the "
                                  "marked ones (DELETE 2?), keeps the rest, clears the marks, hides emptied folders"
                                  if good else why)
                later("multisel", "multi-select delete (ColdFire)", "multi-select delete (ColdFire)", [ms_cmd, sorted(EMU_ENV.items())], ms_body)

            # 6i2. v0.45: SELECT UNUSED (the DT2's 13.6.6; Wolljamin). Slots 0..7 loaded. Used: pattern
            # 0's kit, track 0 (ONESHOT) on SAMP 2 (slot 1); pattern 5's kit, track 3 on SAMP 4
            # (slot 3); a SAMP p-lock in pattern 5's table, track 3, step 0, on SAMP 7 (slot 6).
            # A decoy: pattern 7's track 0 is an FM machine whose slot-43 byte is 8 (slot 7):
            # not a sample machine, so not a use. Every other kit's types poked to 0 (FM).
            # SELECT UNUSED marks {0, 2, 4, 5, 7} (5); UNLOAD empties exactly those
            if "smp_fb_mark_unused" in lay:
                P0, PSTR, KSTR = 0x4121998C, 122478, 23921
                d2 = bytearray(d[:0xC10])
                for k in range(8):
                    struct.pack_into("<IIfI", d2, 8 + 16 * k, 0x84001000 + 0x40000 * k, 24000, 1.0, 1)
                us = list(base) + [f"poke:{M:#x}:{d2.hex()}"]
                for n in range(128):
                    for t in range(16):
                        if n == 0 or (n, t) == (5, 3):
                            continue
                        us.append(f"poke:{kit + KSTR * n + 52 + 1163 * t + 0xDE:#x}:00")
                us += [f"poke:{kit + 52 + 1163 * t + 0x6A:#x}:0000" for t in range(1, 16)]
                us += [f"poke:{kit + 52 + 0x6A:#x}:0200",
                       f"poke:{kit + KSTR * 5 + 52 + 1163 * 3 + 0xDE:#x}:08",
                       f"poke:{kit + KSTR * 5 + 52 + 1163 * 3 + 0x6A:#x}:0400",
                       f"poke:{kit + KSTR * 7 + 52 + 0xDE:#x}:00",
                       f"poke:{kit + KSTR * 7 + 52 + 0x6A:#x}:0800"]
                for n in range(128):                    # every pattern's SAMP index: no lock
                    tb = P0 + PSTR * n + 97872
                    us.append(f"poke:{tb + 20640:#x}:" + "ff" * (101 * 16))
                tb5 = P0 + PSTR * 5 + 97872
                us += [f"poke:{tb5 + 258 * 79:#x}:2b03" + "0700" + "ffff" * 127,
                       f"poke:{tb5 + 20640 + 101 * 3 + 43:#x}:4f",
                       "wait:4", f"call:{lay['smp_fb_mark_unused']:#x}"]
                us += [f"call:{lay['smp_fb_marked']:#x}:{k}" for k in range(8)]
                us += [f"call:{lay['smp_fb_delete']:#x}:0:0xffffffff", "wait:4"] + [mem(M + 8 + 16 * k + 4) for k in range(8)]
                ujs, usf = work / "unused.json", work / "unused.steps"
                usf.write_text(",".join(us))
                us_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                          "--snapshot", snap, "--steps", f"@{usf}", "--png-dir", work / "unused", "--json", ujs]

                def us_body(tdir):
                    rc, out = run("select unused", us_cmd, logs, env=EMU_ENV, trace=tdir)
                    why, good = out[-800:], False
                    if rc == 0 and ujs.exists():
                        r = json.loads(ujs.read_text())
                        m = r["memory"]
                        d0 = [int(str(c.get("d0")), 0) if c.get("d0") is not None else None
                              for c in r.get("direct_calls", [])]
                        fr = [int(m[hex(M + 8 + 16 * k + 4)], 16) for k in range(8)]
                        facts = {"five unused marked": d0[:1] == [5],
                                 "the marks are 0, 2, 4, 5, 7": [x & 1 for x in d0[1:9]] == [1, 0, 1, 0, 1, 1, 0, 1],
                                 "UNLOAD empties them, keeps 1, 3, 6 (a kit's SAMP, another pattern's kit, "
                                 "another pattern's SAMP lock; an FM track's byte ignored)":
                                 [x != 0 for x in fr] == [False, True, False, True, False, False, True, False]}
                        good = all(facts.values())
                        why = f"{facts} d0={d0} frames={fr}"
                    return good, ("SELECT UNUSED marks the loaded slots no pattern's kit or SAMP lock uses (5 of 8: a "
                                  "kit's SAMP, another pattern's kit, a lock in another pattern, an FM track's byte "
                                  "ignored); UNLOAD empties exactly those" if good else why)
                later("unused", "SELECT UNUSED (ColdFire)", "SELECT UNUSED (ColdFire)", [us_cmd, sorted(EMU_ENV.items())], us_body)

            # 6l. v0.31: the browser's two stores and the +Drive's library. A library of three
            # samples (two in INCOMING, one in DRUMS) put in its RAM as lib.c reads it at
            # power-on; FUNC + YES opens on the two stores, UP to +DRIVE, YES: its folders
            # (2); YES into the first (2 samples); YES ticks one (1 selected); RIGHT, LOAD TO
            # PROJ (the first action), YES: queued (pending); NO: back to +DRIVE's folders;
            # NO: back to the two stores; NO: closed
            if "smp_fb_store" in lay and "smp_lp_queued" in lay:
                import zlib as _z                # noqa: F401
                LRAM = SMx.MIRROR + 0x100000
                LDATA = 0x700000 + 1 + 256 + 4

                def adl(b, s=1):
                    a_, b_ = s & 0xFFFF, s >> 16
                    for x in b:
                        a_ = (a_ + x) % 65521
                        b_ = (b_ + a_) % 65521
                    return b_ << 16 | a_

                def lent(start, frames, folder, name):
                    e = bytearray(64)
                    struct.pack_into("<III", e, 0, start, frames, 0x3F800000)
                    e[12], e[13] = 1, folder
                    struct.pack_into("<I", e, 20, (frames * 2 + 511) // 512)
                    e[24:24 + len(name)] = name.encode()
                    struct.pack_into("<I", e, 60, adl(bytes(e[:60])) ^ 0x4C494245)
                    return bytes(e)
                idx = lent(LDATA, 1000, 0, "inc one") + lent(LDATA + 4, 1000, 0, "inc two") + lent(LDATA + 8, 500, 2, "drum one")
                fold = b"INCOMING".ljust(32, b"\0") + b"RECORDED".ljust(32, b"\0") + b"DRUMS".ljust(32, b"\0")
                lsteps = [f"poke:{LRAM + 0x200:#x}:{idx.hex()}", f"poke:{LRAM + 0x200 + 2048 * 64:#x}:{fold.hex()}",
                          f"poke:{lay['smp_lib_state']:#x}:00000002", f"call:{lay['smp_lib_refresh']:#x}"]
                fbs, pend = lay["smp_fb_store"], lay["smp_lib_pending"]
                ds = base + lead + lsteps + samp_all(3) + [f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:10"] + turn(2) + [
                    "wait:10", "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:8", "png:d0", mem(fbs),
                    "up", "wait:4", "yes", "wait:6", "png:d1", mem(fbs), f"call:{fbc:#x}",
                    "yes", "wait:6", "png:d2", f"call:{fbc:#x}", "yes", "wait:6", "png:d3", f"call:{fbm:#x}",
                    # v0.33: FUNC + YES on a sample previews it (+DRIVE's: asked of the loader).
                    # Auto preview: in +DRIVE it is a toggle, so let go it plays on; FUNC + YES
                    # again stops it
                    "press:17", "wait:2", "press:10", "wait:6", mem(lay["smp_pv_state"]),
                    "release:10", "wait:2", "release:17", "wait:4", mem(lay["smp_pv_state"])]
                ds += ([mem(lay["smp_fb_auto"]), "png:auto_on", "press:17", "wait:2", "press:10", "wait:4", "release:10", "wait:2",
                        "release:17", "wait:4", mem(lay["smp_pv_state"]), mem(lay["smp_fb_auto"]), "png:auto_off"]
                       if "smp_fb_auto" in lay else [])
                ds += [f"call:{fbm:#x}",
                    "right", "wait:6", "png:d4", "yes", "wait:6", mem(lay["smp_lp_queued"]),
                    "no", "wait:6", mem(lay["smp_fb_folder"]), mem(fbs), "no", "wait:6", mem(fbs),
                    "no", "wait:6", mem(lay["smp_fb_open"]),
                    # v0.33: MOVE SELECTED, then MOVE HERE (the DT2's 13.6.5): open again (on
                    # +DRIVE now), INCOMING, tick "inc one", RIGHT, MOVE SELECT (the fourth),
                    # NO up to the folders, DOWN twice to DRUMS, RIGHT, MOVE HERE (the third): DRUMS
                    # then holds two
                    "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:8", "yes", "wait:6", "yes", "wait:6",
                    "yes", "wait:4", "right", "wait:4", "down", "wait:2", "down", "wait:2", "down", "wait:2", "yes", "wait:4",
                    "no", "wait:6", "down", "wait:4", "down", "wait:4", "right", "wait:4", "png:mv", "down", "wait:2", "down", "wait:2",
                    "yes", "wait:6", "yes", "wait:6", f"call:{fbc:#x}", "png:mv2"]
                djs = work / "drive.json"
                d_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                         "--snapshot", snap, "--steps", ",".join(ds), "--png-dir", work / "drive", "--json", djs]
                # v0.40: folders inside folders (takton: a pack's nested folders flattened into
                # many top-level "TRANCE STARTER PAC"s): a three-level library with look-alike
                # names at different levels and an old import's flat folder, driven through
                # every level (scripts/emu_drive_nest.py: its facts; v0.39's code fails them)
                nest = "smp_fb_titletext" in lay
                njs_ = work / "drive_nest.json"
                dn_cmd = [a.venv, "-u", "scripts/emu_drive_nest.py", "--build", bdir, "--snapshot", snap,
                          "--json", njs_, "--png-dir", work / "drive_nest"]

                def d_body(tdir):
                    rc, out = run("+drive browser", d_cmd, logs, env=EMU_ENV, trace=tdir)
                    why, good = out[-800:], False
                    if rc == 0 and djs.exists():
                        r = json.loads(djs.read_text())
                        m = r["memory"]
                        d0 = [int(str(c.get("d0")), 0) for c in r.get("direct_calls", [])][2:]   # (the refresh's, the turn's)
                        sh = [pathlib.Path(r["screens"][n]).read_bytes() for n in ("d0", "d1", "d2", "d3", "d4")]
                        S = hex(fbs)
                        ash = 3 if "smp_fb_auto" in lay else 0    # auto preview: three more reads before
                        facts = {"opens on the two stores": int(m[S], 16) == 0xFFFFFFFF,
                                 "UP, YES: +DRIVE, its three folders (v0.33: RECORDED shows, named, though empty)":
                                 int(m[f"{S}@1"], 16) == 1 and d0[0:1] == [3],
                                 "YES: INCOMING's two samples": d0[1:2] == [2],
                                 "YES ticks one": d0[2:3] == [1],
                                 ("auto preview: FUNC + YES turns it on (it plays, let go too, AUTO in the title), again off (it stops, AUTO gone)"
                                  if "smp_fb_auto" in lay else "v0.33: FUNC + YES held previews it; let go, it stops"):
                                 int(m[hex(lay["smp_pv_state"])], 16) in (1, 2, 3)
                                 and (int(m[f"{hex(lay['smp_pv_state'])}@3"], 16) in (1, 2, 3)
                                      and int(m[hex(lay["smp_fb_auto"])], 16) == 1
                                      and int(m[f"{hex(lay['smp_pv_state'])}@5"], 16) == 0
                                      and int(m[f"{hex(lay['smp_fb_auto'])}@6"], 16) == 0
                                      and pathlib.Path(r["screens"]["auto_on"]).read_bytes()
                                      != pathlib.Path(r["screens"]["auto_off"]).read_bytes()
                                      if "smp_fb_auto" in lay else int(m[f"{hex(lay['smp_pv_state'])}@3"], 16) == 0),
                                 "the preview ticks nothing (still one)": d0[3:4] == [1],
                                 "v0.33: MOVE SELECTED, MOVE HERE: DRUMS holds two": d0[4:5] == [2],
                                 "LOAD TO PROJ queues it": int(m[hex(lay["smp_lp_queued"])], 16) == 1,
                                 "NO: +DRIVE's folders": int(m[hex(lay["smp_fb_folder"])], 16) == 0xFFFFFFFF
                                 and int(m[f"{S}@{6 + ash}"], 16) == 1,
                                 "NO: the two stores": int(m[f"{S}@{7 + ash}"], 16) == 0xFFFFFFFF,
                                 "NO: closed": int(m[hex(lay["smp_fb_open"])], 16) == 0,
                                 "each step drawn": len(set(sh)) == 5}
                        good = all(facts.values())
                        why = f"{facts} d0={d0} mem={m}"
                    if good and nest:
                        rc, out = run("+drive nested folders", dn_cmd, logs, env=EMU_ENV, trace=tdir)
                        r = json.loads(njs_.read_text()) if njs_.exists() else {}
                        good = rc == 0 and bool(r.get("ok")) and len(r.get("facts", {})) >= 24
                        why = (json.dumps({k: v for k, v in r.get("facts", {}).items() if not v})[:900]
                               + " " + json.dumps(r.get("seen", {}))[:600]) if r else out[-800:]
                    return good, ("the two stores, +DRIVE's folders and samples, a tick, LOAD TO PROJECT "
                                  "queued, NO back up a level each time and closed at the top"
                                  + ("; v0.40: folders inside folders, three levels (look-alike names, an old "
                                     "flat folder): each level's folders then samples, the path in the title, "
                                     "preview, LOAD TO PROJECT, NO up onto the folder left, MOVE, a folder's "
                                     "FUNC + YES all it holds, SELECT ALL a list's own, CREATE FOLDER inside, "
                                     "DELETE of a folder with folders inside, the rest untouched" if nest else "")
                                  if good else why)
                later("drive", "+DRIVE browser (ColdFire)", "+DRIVE browser (ColdFire)",
                      [d_cmd] + ([dn_cmd] if nest else []) + [sorted(EMU_ENV.items())], d_body)

                # 6l1. upstream v0.80 AUTO-PREVIEW (the DT2's), merged into ours (rec.c fb_pv_poll: one setting,
                # smp_fb_auto; a start only once the cursor has rested FB_AUTO_REST, 113 ticks). INCOMING with six
                # samples. RIGHT, the menu's last row (the eighth since USED IN, 2026-12-10: the list scrolls), YES: ticked, the menu stays;
                # NO: the cursor's sample plays at once (the toggle counts as rested). DOWN: nothing until it rests,
                # then the next. YES let go does not stop it. DOWN held: the row it lands on plays once rested (the
                # 0.4 s before the hold steps on); stepping on by itself (lrpt_reps, upstream's): nothing new; let
                # go and rested, the one it stopped on. Unticked: it stops, and a move plays nothing. The setting is
                # WSET's bit 11 in set_bits (jump.c), on when ticked, off when unticked
                if "smp_fb_auto" in lay and "smp_fb_auto_starts" in lay:
                    TICK_ = 0x4058F8D4                                 # 1.11 0x4058e8d4
                    aidx = b"".join(lent(LDATA + 4 * k, 1000, 0, f"inc {k}") for k in range(6))
                    asteps = [f"poke:{LRAM + 0x200:#x}:{aidx.hex()}", f"poke:{LRAM + 0x200 + 2048 * 64:#x}:{fold.hex()}",
                              f"poke:{lay['smp_lib_state']:#x}:00000002", f"call:{lay['smp_lib_refresh']:#x}"]
                    AP, AS, PV = lay["smp_fb_auto"], lay["smp_fb_auto_starts"], lay["smp_pv_state"]
                    SB = lay["set_bits"]
                    look_ = [mem(AP), mem(AS), mem(PV), mem(lay["smp_fb_cur"]), mem(SB)]

                    def clk(t):
                        return [f"poke:{TICK_:#x}:{t:08x}", "wait:20"]   # (as drivenav's clock: 20 frames a poke)
                    aps = base + lead + asteps + samp_all(3) + [f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:10"] + turn(2) + [
                        "wait:10", "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:8",
                        "up", "wait:4", "yes", "wait:6", "yes", "wait:6"] + look_                  # 0: in INCOMING, off
                    aps += clk(50) + ["right", "wait:4"] + ["down", "wait:2"] * 7 + ["png:m1", "yes", "wait:4", "png:m2"] + look_  # 1
                    aps += [mem(lay["smp_fb_menu"])] + clk(100) + ["no", "wait:6"] + look_      # 2: menu shut: row 0 plays
                    aps += clk(300) + ["down", "wait:6"] + look_                                # 3: moved, not rested
                    aps += clk(500) + look_                                                     # 4: rested: row 1
                    aps += ["yes", "wait:6"] + look_                                            # 5: YES (a tick) let go
                    aps += clk(600) + ["press:14", "wait:16"] + clk(900) + look_                # 6: DOWN held, rested
                    aps += clk(1200) + clk(1320) + clk(1440) + clk(1560) + look_                # 7: stepping on by itself
                    aps += ["release:14", "wait:16"] + clk(1900) + look_                        # 8: let go, rested
                    aps += ["right", "wait:4"] + ["down", "wait:2"] * 7 + ["yes", "wait:4", "no", "wait:6"] + look_   # 9
                    aps += clk(1700) + ["up", "wait:6"] + clk(2000) + look_                     # 10: off, a move
                    ajs = work / "autopv.json"
                    ap_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                              "--snapshot", snap, "--steps", ",".join(aps), "--png-dir", work / "autopv", "--json", ajs]

                    def ap_body(tdir):
                        rc, out = run("auto-preview", ap_cmd, logs, env=EMU_ENV, trace=tdir)
                        if rc != 0 or not ajs.exists():
                            return False, out[-800:]
                        r = json.loads(ajs.read_text())
                        m = r["memory"]

                        seen_, vals_ = set(), {}          # each mem step's key: the address, then "@<its place>"
                        for i_, st_ in enumerate(x for x in aps if x.startswith("mem:")):
                            a_ = hex(int(st_.split(":")[1], 16))
                            key_ = a_ if a_ not in seen_ else f"{a_}@{i_}"
                            seen_.add(a_)
                            vals_.setdefault(a_, []).append(int(m[key_], 16))

                        def col(va):
                            return vals_[hex(va)]
                        on, st, pv, cu = col(AP), col(AS), col(PV), col(lay["smp_fb_cur"])
                        sb = [x & 0x800 for x in col(SB)]
                        s0 = st[0]
                        sh = r["screens"]
                        facts = {"off: nothing plays in the list": on[0] == 0,
                                 "the menu's eighth row (AUTO-PREVIEW, below USED IN), YES: ticked, the menu still up": on[1] == 1 and st[1] == s0
                                 and col(lay["smp_fb_menu"])[0] == 1,
                                 "its tick box drawn (the row changed)": pathlib.Path(sh["m1"]).read_bytes()
                                 != pathlib.Path(sh["m2"]).read_bytes(),
                                 "menu shut: the cursor's sample plays at once": st[2] == s0 + 1 and pv[2] != 0,
                                 "DOWN: nothing before the cursor rests": st[3] == s0 + 1 and cu[3] == 1,
                                 "rested: the next plays": st[4] == s0 + 2 and pv[4] != 0,
                                 "YES let go: it plays on": st[5] == s0 + 2 and pv[5] != 0,
                                 "DOWN held: the row it lands on, once rested": st[6] == s0 + 3 and cu[6] == 2,
                                 "held, stepping on by itself: nothing new": cu[7] > 2 and st[7] == s0 + 3,
                                 "let go and rested: the one it stopped on": st[8] == s0 + 4 and cu[8] == cu[7] and pv[8] != 0,
                                 "unticked: it stops": on[9] == 0 and pv[9] == 0,
                                 "off, a move plays nothing": st[10] == s0 + 4 and pv[10] == 0,
                                 "the setting: WSET's bit 11 on when ticked, off when unticked":
                                 sb[0] == 0 and sb[1] == 0x800 and sb[9] == 0}
                        good = all(facts.values())
                        return good, ("AUTO-PREVIEW: ticked in the action menu, each sample the cursor rests on plays; "
                                      "a held arrow plays only where it stops; unticked, nothing"
                                      if good else f"{facts} on={on} starts={st} pv={pv} cur={cu}")
                    later("autopv", "+DRIVE AUTO-PREVIEW (ColdFire)", "+DRIVE AUTO-PREVIEW (ColdFire)",
                          [ap_cmd, sorted(EMU_ENV.items())], ap_body)


                # 6l2. v0.39 (the owner, v0.38): +DRIVE's keys as Elektron's lists, and long names
                # as the DT2's. A folder of 17: "SHORT ONE.WAV", then 16 hi-hats whose names are
                # one but for their last two characters (his "AT HIHAT": six rows of "AT BIRDHOUSE
                # HI-HA"). Held DOWN steps on by itself, in the list and in the action menu;
                # FUNC + DOWN a page; a knob turned pushed in a page a detent, unpushed one; D
                # pushed leaves +DRIVE up (stock took it); NO still goes up. An unselected long
                # name is head...tail; the selected one scrolls from its start to its end; moved
                # off, it is head...tail again and the new one starts from its start
                if "smp_fb_rowtext" in lay and "smp_mq_off" in lay:
                    hh = [f"AT BIRDHOUSE HI-HAT CLOSED VEL {k:02d}" for k in range(16)]
                    # v0.41: a user's v0.38 INCOMING folder (his video: hands off, the cursor going
                    # between the top two rows by itself)
                    pab = ["LC_FTR_100_FX_IMPACT_01.WAV", "LC_FTR_100_FX_RISE_01.WAV", "LC_FTR_BASS_A#_02.WAV",
                           "LC_FTR_BASS_G.WAV", "LC_FTR_PERC_01.WAV", "LC_FTR_PERC_07_01.WAV"]
                    nidx = lent(LDATA, 1000, 2, "SHORT ONE.WAV") + b"".join(
                        lent(LDATA + 4 + 4 * k, 1000 + k, 2, nm) for k, nm in enumerate(hh)) + b"".join(
                        lent(LDATA + 4 + 64 + 4 * k, 1000 + k, 0, nm) for k, nm in enumerate(pab))
                    nfold = b"INCOMING".ljust(32, b"\0") + b"RECORDED".ljust(32, b"\0") + b"AT HIHAT".ljust(32, b"\0")
                    TICK = 0x4058F8D4
                    rt, mq, cur, mcur = lay["smp_fb_rowtext"], lay["smp_mq_off"], lay["smp_fb_cur"], lay["smp_fb_mcur"]
                    snap_ = [mem(rt, 144), mem(mq), mem(cur), mem(TICK)]
                    ns = base + lead + [f"poke:{LRAM + 0x200:#x}:{nidx.hex()}", f"poke:{LRAM + 0x200 + 2048 * 64:#x}:{nfold.hex()}",
                                        f"poke:{lay['smp_lib_state']:#x}:00000002", f"call:{lay['smp_lib_refresh']:#x}"]
                    ns += samp_all(3) + [f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:10"] + turn(2) + [
                        "wait:10", "press:17", "wait:2", "yes", "wait:2", "release:17", "wait:8", "up", "wait:4", "yes", "wait:6",
                        f"poke:{lay['smp_fb_folder']:#x}:00000002", f"poke:{cur:#x}:00000000",
                        f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:6", "png:n0"] + snap_      # 0: the folder
                    # (the emulator's clock, the 1.5 kHz ticks at 0x4058f8d4, does not run: it is set
                    # as time would move it: the repeat's 0.4 s then 0.08 s steps, the marquee's 1 s
                    # rest and 0.2 s a character). 2026-11-14 (the 1.12 gate's blind spots): each clock step
                    # waits 20 M, about four UI passes. Idle, the UI loop passes once in about 4.5 M instructions
                    # on 1.11 and 1.12 alike (jmp_poll entries over 100 M, clean v0.53), so 2 M held a pass or
                    # none by the snapshot's phase: 1.11's per-build snapshot held one, 1.12's none (one repeat seen)
                    def clock(t):
                        return [f"poke:{TICK:#x}:{t:08x}", "wait:20"]
                    ns += clock(100) + ["press:14", "wait:2"] + clock(700) + clock(850) + clock(1000) + snap_   # 1: held DOWN
                    ns += ["release:14", "wait:2"] + clock(1300) + snap_ + clock(1600) + snap_                  # 2, 3: let go
                    # 4-19: the marquee of the row it stopped on (selected at tick 1000)
                    MQT = (1100, 1900, 2600, 2900, 3200, 4100, 5000, 6200, 7400, 7700, 8200, 8700, 8850, 9000, 9500, 10900)
                    for t in MQT:
                        ns += clock(t) + snap_
                    ns += ["down", "wait:3"] + snap_                                                               # 20: moved off
                    ns += ["press:17", "wait:2", "down", "wait:2", "release:17", "wait:3"] + snap_                  # 21: FUNC + DOWN
                    ns += [f"poke:{cur:#x}:00000000", "wait:3", "turn:3:1", "wait:3"] + snap_                     # 22: pushed, two detents
                    ns += ["press:44", "wait:3", "release:44", "wait:4", mem(lay["smp_fb_open"]), mem(lay["smp_fb_store"]),
                           mem(lay["smp_fb_folder"]), "png:n1"]
                    # (v0.79: the menu's first press can take ~10 M instructions to be read after the menu opens --
                    # v0.79's SMP tag gone moved it past the old wait:4 -- so the press is read before the
                    # clock runs on; the repeat's own timing is still what is checked)
                    ns += ["right", "wait:4"] + clock(20000) + ["press:14", "wait:16"] + clock(20700) + clock(20850) + clock(21000) + [
                           "release:14", "wait:3", mem(mcur), mem(lay["smp_fb_menu"]),
                           "png:n2", "no", "wait:4", "no", "wait:4", mem(lay["smp_fb_folder"]), mem(lay["smp_fb_open"])]
                    # v0.41: in INCOMING with the cursor on its first row, encoder A jittering (+1, -1,
                    # ... with no key, as a worn encoder resting between detents reports): the cursor
                    # moves once at most and stays; then turned by hand, three detents on and three
                    # back: a row a detent, the turn back losing one
                    jit0 = sum(1 for x in ns if x == mem(cur))
                    jrt = sum(1 for x in ns if x == mem(rt, 144))
                    ns += [f"poke:{lay['smp_fb_folder']:#x}:00000000", f"poke:{cur:#x}:00000000",
                           f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:6", mem(rt, 144), mem(cur), "png:n3"]
                    for _ in range(6):
                        ns += ["spin:0:1", mem(cur), "spin:0:-1", mem(cur)]
                    ns += ["png:n4"]
                    ns += ["spin:5:1", mem(cur), "spin:5:1", mem(cur), "spin:5:1", mem(cur),
                           "spin:5:-1", mem(cur), "spin:5:-1", mem(cur), "spin:5:-1", mem(cur)]
                    # auto preview (FUNC + YES in +DRIVE toggles it): in AT HIHAT, on: the sample under
                    # the cursor plays at once; ten DOWNs with the clock still start nothing; 100 ticks
                    # (66 ms) later still nothing; 300 (200 ms) later exactly one; again for one more
                    # DOWN; FUNC + YES again: off and silent; on again, then NO up and closed: silent, still on
                    # (v0.80.1: a setting kept over power-off, upstream v0.80's AUTO-PREVIEW merged in).
                    # The link: no retries, the loader idle at the end
                    auto = "smp_fb_auto" in lay
                    if auto:
                        A, AS, PV = lay["smp_fb_auto"], lay["smp_fb_auto_starts"], lay["smp_pv_state"]
                        RT_, LS_ = lay["smp_retries"], lay["smp_lstate"]
                        ar = [mem(A), mem(AS), mem(PV), mem(cur), mem(RT_), mem(LS_)]
                        fy = ["press:17", "wait:2", "press:10", "wait:2", "release:10", "wait:2", "release:17", "wait:4"]
                        ns += [f"poke:{lay['smp_fb_folder']:#x}:00000002", f"poke:{cur:#x}:00000001",
                               f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:4"] + clock(30000) + ar      # a0
                        ns += fy + ["wait:4"] + ar                                                         # a1: on
                        for _ in range(10):
                            ns += ["down", "wait:2"]
                        ns += ar                                                                         # a2: scrolled
                        ns += clock(30100) + ["wait:2"] + ar                                           # a3: 66 ms
                        ns += clock(30300) + ["wait:2"] + ar                                           # a4: 200 ms
                        ns += ["down", "wait:2"] + clock(30400) + ["wait:2"] + ar                   # a5: 66 ms
                        ns += clock(30700) + ["wait:2"] + ar                                           # a6: 200 ms
                        ns += fy + ar                                                                    # a7: off
                        ns += fy + ["no", "wait:4", "no", "wait:4", "no", "wait:4"] + ar          # a8: on, closed
                        ns += [mem(lay["smp_fb_open"])]
                    njs = work / "drivenav.json"
                    n_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                             "--snapshot", snap, "--steps", ",".join(ns), "--png-dir", work / "drivenav", "--json", njs]

                    def n_body(tdir):
                        rc, out = run("+drive keys, names", n_cmd, logs, env=EMU_ENV, trace=tdir)
                        why, good = out[-800:], False
                        if rc == 0 and njs.exists():
                            m = json.loads(njs.read_text())["memory"]

                            def at(va, i):          # the I-th read of VA
                                ks = [k for k in m if k == hex(va) or k.startswith(hex(va) + "@")]
                                return m[ks[i]] if i < len(ks) else None

                            def i32(va, i):
                                v = at(va, i)
                                return None if v is None else int.from_bytes(bytes.fromhex(v), "big", signed=True)

                            def rows(i):
                                v = at(rt, i)
                                b = bytes.fromhex(v) if v else bytes(144)
                                return [b[24 * r:24 * r + 24].split(b"\0")[0].decode("ascii", "replace") for r in range(6)]
                            ticks = [i32(TICK, i) for i in range(23)]
                            curs = [i32(cur, i) for i in range(23)]
                            offs = [i32(mq, i) for i in range(23)]
                            r0 = rows(0)

                            W = 21                         # (smp_page.c's FB_W)

                            def ht(nm):                    # head...tail: ten, "...", eight
                                return nm[:10] + "..." + nm[-8:]
                            sel = curs[3]                  # the hi-hat held DOWN stopped on: hh[sel - 1]
                            mq_rows = [rows(i) for i in range(3, 20)]          # (0: let go; 1..16: the marquee)
                            name = hh[sel - 1] if sel and 1 <= sel <= 16 else ""
                            seen = {r for rs in mq_rows for r in rs}
                            top = max(0, min(sel - 2, 17 - 6)) if sel else 0
                            after = rows(20)
                            ntop = max(0, min(curs[20] - 2, 17 - 6)) if curs[20] is not None else 0
                            end = len(name) - W
                            # (selected at tick 1000: a second's rest (1500 ticks), a character each 300 to
                            # its end, a second's rest, then from the start again)

                            def mq_want(t):
                                u = (t - 1000) % (3000 + 300 * end)
                                return 0 if u < 1500 else min(end, (u - 1500) // 300)
                            want = [mq_want(t) for t in MQT]
                            facts = {
                                "a short name whole, its .WAV dropped": r0[0] == "SHORT ONE",
                                "an unselected long name head...tail (\"AT BIRDHOU...D VEL 00\")": r0[1] == ht(hh[0]) and r0[2] == ht(hh[1]),
                                "held DOWN steps on by itself (a press and three repeats)": curs[1] == 4,
                                "let go, it stops": curs[2] == curs[3] == curs[1],
                                "the selected long name starts from its start": bool(name) and mq_rows[1][sel - top] == name[:W],
                                "it scrolls on to its end, a character each 0.2 s, and starts again": offs[4:20] == want
                                and end == 12 and max(want) == end and want[-1] > 0 and 0 in want[want.index(end):]
                                and any(r == name[-W:] for r in mq_rows[1 + want.index(end)]),
                                "only the selected row scrolls": all(r == ht(hh[top + j - 1]) for rs in mq_rows
                                                                     for j, r in enumerate(rs) if top + j != sel and top + j >= 1)
                                and all(rs[sel - top] == name[o:o + W] for rs, o in zip(mq_rows[1:], want)),
                                "DOWN: the next": curs[20] == sel + 1,
                                "moved off: head...tail again": after[sel - ntop] == ht(hh[sel - 1]),
                                "the new one from its start": after[curs[20] - ntop] == hh[curs[20] - 1][:W] and offs[20] == 0,
                                "FUNC + DOWN: a page": curs[21] == min(curs[20] + 6, 16),
                                "a knob pushed in: a page a detent (two)": curs[22] == 12,
                                "D pushed: +DRIVE still up, in its folder": int(m[hex(lay["smp_fb_open"])], 16) == 1
                                and int(m[hex(lay["smp_fb_store"])], 16) == 1 and int(m[hex(lay["smp_fb_folder"])], 16) == 2,
                                "held DOWN in the action menu steps on": i32(mcur, 0) == 4 and int(at(lay["smp_fb_menu"], 0), 16) == 1,
                                "NO: out of the menu, then up a level": i32(lay["smp_fb_folder"], 1) == -1 and i32(lay["smp_fb_open"], 1) == 1}
                            jc = [i32(cur, jit0 + k) for k in range(1 + 12 + 6)]
                            jr = rows(jrt)
                            jit = jc[1:13]
                            facts.update({
                                "INCOMING: the user's six LC_FTR_ samples, the cursor on the first":
                                    jc[0] == 0 and jr[0].startswith("LC_FTR_100") and jr[1].startswith("LC_FTR_100"),
                                "an encoder jittering +1/-1, no key: the cursor moves once at most, then stays (v0.41)":
                                    None not in jit and max(jit) <= 1 and len(set(jit[1:])) == 1,
                                "turned by hand: a row a detent; turned back, the first detent back lost (v0.41)":
                                    None not in jc[13:] and jc[13:16] == [jit[-1] + 1, jit[-1] + 2, jit[-1] + 3]
                                    and jc[16:19] == [jit[-1] + 3, jit[-1] + 2, jit[-1] + 1]})
                            if auto:
                                a_ = [i32(A, i) for i in range(9)]
                                s_ = [i32(AS, i) for i in range(9)]
                                p_ = [i32(PV, i) for i in range(9)]
                                r_ = [i32(RT_, i) for i in range(9)]
                                l_ = [i32(LS_, i) for i in range(9)]
                                facts.update({
                                    "auto preview: FUNC + YES turns it on, the sample under the cursor plays at once":
                                        a_[0] == 0 and a_[1] == 1 and s_[1] == s_[0] + 1 and p_[1] in (1, 2, 3),
                                    "auto preview: ten DOWNs with no time passing start nothing": s_[2] == s_[1],
                                    "auto preview: 66 ms after the last move still nothing": s_[3] == s_[1],
                                    "auto preview: 200 ms after it, exactly one, playing": s_[4] == s_[1] + 1 and p_[4] in (1, 2, 3),
                                    "auto preview: one more DOWN: nothing at 66 ms, one at 200 ms": s_[5] == s_[4] and s_[6] == s_[4] + 1,
                                    "auto preview: FUNC + YES again: off, silent": a_[7] == 0 and p_[7] == 0 and s_[7] == s_[6],
                                    "auto preview: on, then the browser closed: silent, the setting kept (v0.80.1)": a_[8] == 1 and p_[8] == 0
                                        and int(at(lay["smp_fb_open"], 2) or "1", 16) == 0,
                                    "auto preview: the link stays healthy (no retries, the loader idle)":
                                        None not in r_ and r_[8] == r_[0] and l_[8] in (0, 4)})
                            good = all(bool(v) for v in facts.values())
                            why = f"{ {k: v for k, v in facts.items() if not v} } cur={curs} jitter={jc} jrows={jr} off={offs} ticks={ticks} rows0={r0} rows3={rows(3)} rows20={after}"
                        return good, ("held arrows repeat in the list and the action menu, FUNC + DOWN a page, a pushed "
                                      "knob a page a detent, D pushed keeps +DRIVE, NO goes up; long names head...tail, "
                                      "the selected one scrolls to its end and back, moved off it is head...tail again; an encoder jittering +1/-1 moves the cursor once at most (v0.41)"
                                      if good else why[:1500])
                    later("drivenav", "+DRIVE keys and long names (ColdFire)", "+DRIVE keys and long names (ColdFire)",
                          [n_cmd, sorted(EMU_ENV.items())], n_body)

        # 6h. v0.28: the Monomachine machines' pages drawn as the Monomachine's (each machine its
        # own screen, none the stock grid), and their choices' detents (SOPHIE's MODL since the
        # DPRO machines went, 2026-11-08; DPRO-WAVE's WPRS before: four detents a choice, through
        # smp_quant as the stock setter calls it)
        if "smp_quant" in lay:
            from dnfw.mnm import machines as MMx    # noqa: PLC0415
            from dnfw.perc import machines as PMx   # noqa: PLC0415
            kit = 0x4210D08C
            snd0 = kit + 52
            from dnfw.perc import live as PLx      # noqa: PLC0415
            # (2026-11-14, the 1.12 gate's blind spots: 20 M before the stock page's picture, about four UI passes:
            # 2 M held none on 1.12's snapshot, so no frame was composed; and a redraw asked after each poke, as
            # a type chosen in MACHINE SEL asks one: 1.12 redrew only on a change of page)
            st = ["wait:20", "png:stock"]
            for k, ty in enumerate(MMx.TYPES):       # 2026-11-11: MONOMACHINE on each engine (ENGN, page 1 H)
                st += [f"poke:{snd0 + 0xDE:#x}:{ty:02x}"]
                if MMx.NAMES[k] in MMx.MONO_ENGINES:
                    e = MMx.MONO_ENGINES.index(MMx.NAMES[k])
                    w = PLx.knob_word(MMx.mono_knob(e), PMx.PARAMS[7][3], PMx.PARAMS[7][2])
                    st += [f"poke:{snd0 + 0x14 + 2 * PMx.PARAMS[7][1]:#x}:{w:04x}"]
                st += [f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:20", f"png:m{k}"]
            wslot = PMx.PARAMS[7][1]             # SOPHIE's MODL: the eighth place (H, 2026-11-11)
            st += [f"poke:{snd0 + 0xDE:#x}:{MMx.TYPES[MMx.NAMES.index('SOPHIE')]:02x}",
                   f"poke:{snd0 + 0x14 + 2 * wslot:#x}:0000", "wait:4"]
            st += [f"call:{lay['smp_quant']:#x}:sound0:{wslot}:0x100"] * 4
            # v0.60 (zuzsw, Thos Grol on v0.59): the page each Monomachine type gets from the
            # stock page(type, 0) (1.11's 0x400c24ee upstream; 1.12's 0x400c2652 here, wr_page): its own
            # descriptor. v0.59's arithmetic gave FM+ STAT PAR's, PAR DYN's and DYN one past the table (the
            # sample machines' first: its knobs on ONESHOT's records, named "unused"). Ours: every type of
            # the Monomachine's places (CF_TYPES: FM+ 18..20, ours 50..55, the reserved ones), each its place's
            # descriptor, mnm_descriptors + 44 ASM_IX (the reserved types share one place, 2026-11-18)
            from dnfw.waverider import pages as WPx    # noqa: PLC0415
            from dnfw.waverider import coldfire as WCx  # noqa: PLC0415
            mdesc = lay["descriptors"] + 44 * len(WPx.PAGES)
            mp_types = tuple(MMx.CF_TYPES)
            mp_want = [mdesc + 44 * WPx.ASM_IX[WPx.MNM_KINDS.index(ty - 4)] for ty in mp_types]
            for ty in mp_types:
                st += [f"poke:{snd0 + 0xDE:#x}:{ty:02x}", "wait:4", f"call:{WCx.PAGE_SITE - 4:#x}:{ty}:0"]
            js = work / "mnmpages.json"
            mp_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(st), "--png-dir", work / "mnmpages", "--json", js]

            def mp_body(tdir):
                rc, out = run("mnm pages", mp_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and js.exists():
                    r = json.loads(js.read_text())
                    shots = {n: pathlib.Path(r["screens"][n]).read_bytes() for n in r["screens"]}
                    pages = [shots[f"m{k}"] for k in range(len(MMx.TYPES))]
                    d0 = [c["d0"] for c in r["direct_calls"]]
                    lo, top = PMx.PARAMS[7][2], PMx.PARAMS[7][3]
                    n = len(MMx.MACHINES[MMx.NAMES.index("SOPHIE")].MNM.MODELS)
                    on = _mnm_rep(lo, top, n, 1) << 8
                    facts = {"each machine its own page, none the stock grid":
                             len(set(pages)) == len(pages) and shots["stock"] not in pages,
                             "MODL: three detents keep FUSE, the fourth gives STAK": d0[:4] == [0, 0, 0, on],
                             "each Monomachine type its own page record (FM+ and ours included; the reserved "
                             "types their shared place, v0.60)": d0[4:] == mp_want}
                    good = all(facts.values())
                    why = str(facts) + f" d0 {d0} want {mp_want}"
                return good, ("the Monomachine pages drawn, each its own; a choice control four detents a "
                              "choice; each type's page record its own (v0.60)" if good else why)
            later("mnmpages", "Monomachine pages and detents (ColdFire)", "Monomachine pages and detents (ColdFire)", [mp_cmd, sorted(EMU_ENV.items())], mp_body)

            # 6h2. v0.53 (owner: PLAY's four choices took too much turning): PLAY two detents a
            # choice, through smp_quant as the stock setter calls it (sound, slot 41, the value, its
            # record 254): an ONESHOT sound on FWD, one detent keeps FWD, the second gives FFWD loop
            # (32); MODE, a four-choice control too, keeps four (two detents: nothing)
            from dnfw.sampler import machines as SMq    # noqa: PLC0415
            pslot = SMq.RECORDS[SMq.PLAY_REC][0]
            mrec = SMq.MODE_REC
            mslot = SMq.RECORDS[mrec][0]
            pst = ["wait:2", f"poke:{snd0 + 0xDE:#x}:{SMq.TYPE_OF['ONESHOT']:02x}",
                   f"poke:{snd0 + 0x14 + 2 * pslot:#x}:0000", "wait:4"]
            pst += [f"call:{lay['smp_quant']:#x}:sound0:{pslot}:0x100:{SMq.PLAY_REC}"] * 2
            pst += [f"poke:{snd0 + 0xDE:#x}:{SMq.TYPE_OF['WERP']:02x}",
                    f"poke:{snd0 + 0x14 + 2 * mslot:#x}:0000", "wait:4"]
            pst += [f"call:{lay['smp_quant']:#x}:sound0:{mslot}:0x100:{mrec}"] * 2
            pjs = work / "playdet.json"
            pd_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(pst), "--png-dir", work / "playdet", "--json", pjs]

            def pd_body(tdir):
                rc, out = run("play detents", pd_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not pjs.exists():
                    return False, out[-800:]
                d0 = [c["d0"] for c in json.loads(pjs.read_text())["direct_calls"]]
                good = d0 == [0, 32 << 8, 0, 0]
                return good, ("PLAY: one detent keeps FWD, the second moves on (two a choice); MODE keeps four"
                              if good else f"d0 {d0}, want [0, {32 << 8}, 0, 0]")
            later("playdet", "PLAY two detents a choice (ColdFire)", "PLAY two detents a choice (ColdFire)",
                  [pd_cmd, sorted(EMU_ENV.items())], pd_body)

        # 6j. v0.30: a stock question's keys are stock's (a user's report: on a sample track, the
        # OS update's "UPGRADE OS NOW?" answered by our page; v0.29's save question), and a YES
        # with another key held (TRIG + YES) is stock's. On a GRID track's page: TRIG 1 held,
        # YES: no menu. FUNC + SETTINGS's SAVE ALL question (d0 forced at 0x4005f5c6: the
        # emulator's project was never saved, so stock offers the slot list instead) is seen
        # up (smp_question_up 1); its YES is the question's (it closes, no menu); back on the
        # page, YES opens the menu, NO closes it
        if "smp_question_up" in lay:
            kit = 0x4210D08C
            Q, H, S = lay["smp_question_up"], lay["smp_held_lo"], lay["slc_state"]
            # (2026-11-14, the 1.12 gate: stock's popups waited for by state, not time, whatever the snapshot's project
            # and card show: the project's per-slot write protection cleared (stock's own project, 0x4018e0a8; 1.12's
            # per-build snapshot holds the factory PRESETS, slot 0 protected, so the save said WRITE PROTECTED), a
            # further question (OVERWRITE '...'? when the card holds the project) answered YES, and each view
            # waited for: SAVING (0x4020734c) and the message after it (0x40207294, ERROR without a card)
            QV, PV, MV, PROJ = 0x4020671C, 0x4020734C, 0x40207294, 0x4018E0A8
            qs = (f"wait:3,poke-ret:{PROJ:#x}:0x1de79:00,poke:{kit + 52 + 0xDE:#x}:0c,wait:4,tap:2,wait:6,call:{Q:#x},"
                  f"press:25,wait:2,yes,"
                  f"wait:4,mem:{H:#x}:4,release:25,wait:6,mem:{S:#x}:4,mem:{H:#x}:4,press:17,wait:2,tap:8,"
                  f"wait:2,release:17,wait:20,png:q,call:{Q:#x},yes,wait:30,mem:{S:#x}:4,call:{Q:#x},"
                  f"yes-while:{QV:#x}:5,until-class:{MV:#x}:1:300,until-class:{MV:#x}:0:300,tap:2,"
                  f"wait:6,yes,wait:6,png:m,mem:{S:#x}:4,no,wait:6,mem:{S:#x}:4,"
                  # v0.41 (the owner, v0.40: "YES opens the slice menu, sometimes" while saving):
                  # FUNC + SETTINGS, YES, and a YES while SAVING is drawn (its view 0x4020734c at
                  # the list's end), then one on the message after it (0x40207294): both stock's,
                  # no menu; smp_question_up sees both up; the message's YES takes it down
                  f"press:17,wait:2,tap:8,wait:2,release:17,wait:20,yes,wait:3,yes-while:{QV:#x}:5,"
                  f"until-class:{PV:#x}:1:50,png:s,call:{Q:#x},yes,wait:3,"
                  f"mem:{S:#x}:4,until-class:{MV:#x}:1:300,png:e,call:{Q:#x},yes,wait:6,mem:{S:#x}:4,call:{Q:#x},"
                  f"until-class:{MV:#x}:0:300,call:{Q:#x},"
                  # 2026-11-14 (main): a slot write-protected (every slot's bit set): WRITE PROTECTED, the message a
                  # unit on the factory project shows. Measured in the emulator (1.12): YES does not take it down and
                  # opens no menu; it goes down by itself (about 210 M instructions)
                  f"poke-ret:{PROJ:#x}:0x1de79:{'ff' * 16},press:17,wait:2,tap:8,wait:2,release:17,wait:20,yes,"
                  f"until-class:{MV:#x}:1:100,png:w,call:{Q:#x},yes,wait:6,mem:{S:#x}:4,call:{Q:#x},"
                  f"until-class:{MV:#x}:0:300,call:{Q:#x}")
            qjs = work / "question.json"
            q_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--set-d0-at", "0x4005f5c6:0", "--steps", qs,
                     "--png-dir", work / "question", "--json", qjs]

            def q_body(tdir):
                rc, out = run("stock question", q_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and qjs.exists():
                    r = json.loads(qjs.read_text())
                    m = r["memory"]
                    d0 = [c["d0"] for c in r["direct_calls"]]
                    shots = {n: pathlib.Path(r["screens"][n]).read_bytes() for n in ("q", "m")}
                    d0 = d0 + [None] * (10 - len(d0))
                    facts = {"TRIG 1 held: seen held": m[hex(H)] == "02000000",
                             "TRIG 1 + YES: stock's, no menu": int(m[hex(S)], 16) == 0,
                             "let go: nothing held": m[f"{hex(H)}@2"] == "00000000",
                             # v0.41: after the question's YES the save's message is up (ERROR here:
                             # the emulator has no card), and it is a stock popup too, so the
                             # third probe reads 1 (0 on v0.30..v0.40, which saw only the question)
                             "the question seen up; then the save's message": d0[:3] == [0, 1, 1],
                             "its YES the question's: no menu": int(m[f"{hex(S)}@3"], 16) == 0,
                             "then YES on the page opens the menu, NO closes it":
                             int(m[f"{hex(S)}@4"], 16) != 0 and int(m[f"{hex(S)}@5"], 16) == 0,
                             "the question drawn": shots["q"] != shots["m"],
                             # v0.41
                             "SAVING seen up: YES on it is stock's, no menu": d0[3] == 1 and int(m[f"{hex(S)}@6"], 16) == 0,
                             # 2026-11-14 (main): upstream's snapshot has no card, so the message is ERROR, which
                             # its YES takes down. A unit has a card: the save is done and the message is DONE,
                             # which takes no key and goes by itself. Either way its YES opens no menu; a message
                             # its YES takes down is held to ERROR's form, one it does not must go by itself
                             "the message after it seen up: its YES opens no menu; it goes (ERROR: by that YES, "
                             "DONE: by itself)":
                             d0[4] == 1 and int(m[f"{hex(S)}@7"], 16) == 0 and (d0[5] == 0 or d0[6] == 0),
                             "WRITE PROTECTED seen up: its YES opens no menu; it goes by itself":
                             d0[7] == 1 and int(m[f"{hex(S)}@8"], 16) == 0 and d0[9] == 0}
                    good = all(facts.values())
                    why = f"{facts} d0={d0} mem={m}"
                return good, ("a stock question's YES is the question's; TRIG + YES is stock's; the page's "
                              "own YES still opens its menu; SAVING's and its message's keys are stock's, WRITE PROTECTED's too" if good else why)
            later("question", "stock questions and held keys (ColdFire)", "stock questions and held keys (ColdFire)", [q_cmd, sorted(EMU_ENV.items())], q_body)

        # 6j2. upstream v0.79 (step "recdialog" here; our "dialogs" is the OS upgrade's screens): none of
        # our screens draws over a stock dialog (our wr_dialog_up, page.c). Run A: the RECORDER open (FUNC + VOICE), then FUNC + SETTINGS's SAVE ALL question
        # (d0 forced at 0x4005f5c6, as 6j). Run B: the same question with nothing of ours open. The
        # RECORDER drawn (A's screen before the question differs from B's page); the question up in
        # both (smp_question_up); A's screen under the question exactly B's: nothing of ours over it
        if "smp_question_up" in lay and "rec_overlay" in lay:
            Q = lay["smp_question_up"]
            qopen = "press:17,wait:2,tap:8,wait:2,release:17,wait:20"
            da = f"wait:5,press:17,wait:3,tap:49,wait:3,release:17,wait:10,png:rec,{qopen},png:q,call:{Q:#x}"
            db = f"wait:21,png:page,{qopen},png:q,call:{Q:#x}"   # (here: our page composes its first frame later than 5)
            djs = {k: work / f"recdialog{k}.json" for k in "ab"}
            d_cmds = {k: [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                          "--snapshot", snap, "--set-d0-at", "0x4005f5c6:0", "--steps", st,
                          "--png-dir", work / f"recdialog{k}", "--json", djs[k]]
                      for k, st in (("a", da), ("b", db))}

            def dl_body(tdir):
                got = {}
                for k in "ab":
                    rc, out = run(f"recdialog {k}", d_cmds[k], logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not djs[k].exists():
                        return False, out[-800:]
                    r = json.loads(djs[k].read_text())
                    got[k] = ({n: pathlib.Path(p_).read_bytes() for n, p_ in r["screens"].items()},
                              [c["d0"] for c in r["direct_calls"]])
                (sa, qa), (sb, qb) = got["a"], got["b"]
                facts = {"the RECORDER drawn over the page": sa["rec"] != sb["page"],
                         "the question up in both runs": qa == [1] and qb == [1],
                         "under the question, the screen is stock's alone": sa["q"] == sb["q"]}
                good = all(facts.values())
                return good, ("with the RECORDER open, a stock question is drawn exactly as with nothing of ours "
                              "open" if good else f"{facts} q={qa},{qb}")
            later("recdialog", "nothing of ours over a stock dialog: SAVE ALL's question over the RECORDER (ColdFire)",
                  "nothing of ours over a stock dialog: SAVE ALL's question over the RECORDER (ColdFire)", [d_cmds["a"], d_cmds["b"], sorted(EMU_ENV.items())], dl_body)

        # 6j3. v0.80: stock's pop-up strip over our pages (v0.79's known issue: KEYBOARD's "KB Octave" /
        # scale pop-up hidden under a mod page). Run A: the RECORDER open, then KEYBOARD (tap 18); run B:
        # KEYBOARD on the stock page. The strip (x 17..127, the top 10 rows) must be pixel for pixel B's,
        # and must have changed in A (the pop-up drawn). v0.79 fails it: the RECORDER covers the strip.
        # (v0.80.1 here: compared once the strip is fully in, 60 frames after KEYBOARD (p5; at 30 one run still slid). While it slides, its rows
        # not yet covered show each page's own title, and the two runs' frames need not fall on the same slide phase:
        # measured 2026-12-02, run A one phase ahead of B at p1. In A, p1 or p2 shows it on its way: neither the
        # RECORDER's strip nor the full one)
        if "smp_question_up" in lay and "rec_overlay" in lay:
            pa = ("wait:5,press:17,wait:3,tap:49,wait:3,release:17,wait:10,png:rec,tap:18,wait:4,png:p1,wait:6,png:p2,"
                  "wait:10,png:p3,wait:10,png:p4,wait:30,png:p5")
            # (2026-12-04, v1.0.0: B on the AMP page, which has no title mark of ours: on SYN / FLTR our item icon is
            # drawn over the page name's strip again, and stock's title object carries a pop-up exactly as a page
            # name (measured: the same counters, "WaveTone (2/3)" or "Folded: Pentaton. Min"), so it shows over
            # KEYBOARD's pop-up there too, as up to v0.79; A's RECORDER has no icon)
            pb = ("wait:5,tap:4,wait:30,png:page,tap:18,wait:4,png:p1,wait:6,png:p2,wait:10,png:p3,wait:10,png:p4,"
                  "wait:30,png:p5")
            pjs = {k: work / f"popup{k}.json" for k in "ab"}
            p_cmds = {k: [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                          "--snapshot", snap, "--steps", st, "--png-dir", work / f"popup{k}", "--json", pjs[k]]
                      for k, st in (("a", pa), ("b", pb))}

            def pop_body(tdir):
                from PIL import Image                   # noqa: PLC0415
                shots = {}
                for k in "ab":
                    rc, out = run(f"popup {k}", p_cmds[k], logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not pjs[k].exists():
                        return False, out[-800:]
                    shots[k] = json.loads(pjs[k].read_text())["screens"]

                def strip(path):
                    im = Image.open(path).convert("L")
                    sc = im.size[0] // 128
                    return [[im.getpixel((x * sc + sc // 2, y * sc + sc // 2)) > 128 for x in range(17, 128)]
                            for y in range(10)]
                ra, fa = strip(shots["a"]["rec"]), strip(shots["a"]["p5"])
                facts = {"the pop-up drawn over the RECORDER": fa != ra,
                         "pixel for pixel the stock page's pop-up": fa == strip(shots["b"]["p5"]),
                         "seen sliding in": any(strip(shots["a"][f]) not in (ra, fa) for f in ("p1", "p2"))}
                good = all(facts.values())
                return good, ("KEYBOARD's pop-up over the RECORDER is drawn exactly as over a stock page, sliding "
                              "in and up" if good else str(facts))
            later("popup", "stock's pop-up over our pages (ColdFire)",
                  "stock's pop-up over our pages (ColdFire)", [p_cmds["a"], p_cmds["b"], sorted(EMU_ENV.items())], pop_body)

        # 6j4. v0.80: SLCE / LEN read-outs as the Digitakt II's ("Slice Select=7"): track 1 on SLICE, knob E
        # (SLCE) then F (LEN) each call stock's pop-up once, with its own text; knob A (TUNE) calls it not; the
        # title strip shows each and stock's countdown takes it away.
        # (2026-12-05, gate9: the countdown, the pop-up's frames left at P+76 (P = *0x446488c8), moves about 7 every
        # 30 M instructions here: 0x74 when LEN's read-out is up, 0x2b still after the 300 M this step waited, 0 only
        # ~510 M after the last knob, on v1.0.0 and on af5ecb2d alike (measured). The 300 M wait never saw it end: the
        # check passed while the glass still lagged on SLCE's read-out at f2, and failed once a build's timing put
        # LEN's on the glass there (the cue merge). 700 M: the countdown at 0 and the page drawn again, with margin)
        if "sl_readouts" in lay and "smp_question_up" in lay:
            kit_ = 0x4210D08C                                  # 1.11 0x4210c08c
            snd_ = kit_ + 52
            R_ = lay["sl_readouts"]
            ro = (f"wait:3,poke:{snd_ + 0xDE:#x}:0d,poke:{snd_ + 0x6A:#x}:0000,wait:4,tap:2,wait:8,png:page,"
                  f"spin:4:1,wait:4,png:e1,wait:6,png:e2,mem:{R_:#x}:4,spin:5:1,wait:4,png:f1,wait:6,png:f2,"
                  f"mem:{R_:#x}:4,spin:0:1,wait:10,mem:{R_:#x}:4,wait:700,png:gone,mem:{R_:#x}:4")
            rjs = work / "readout.json"
            r_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ro, "--png-dir", work / "readout", "--json", rjs]

            def ro_body(tdir):
                from PIL import Image                   # noqa: PLC0415
                rc, out = run("slice read-outs", r_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not rjs.exists():
                    return False, out[-800:]
                r = json.loads(rjs.read_text())
                m = r["memory"]
                k_ = f"{R_:#x}"
                n = [int(m[k_], 16)] + [int(m[f"{k_}@{i}"], 16) for i in (1, 2, 3)]
                sh = r["screens"]

                def strip(name):
                    im = Image.open(sh[name]).convert("L")
                    sc = im.size[0] // 128
                    return [[im.getpixel((x * sc + sc // 2, y * sc + sc // 2)) > 128 for x in range(17, 128)]
                            for y in range(10)]
                facts = {"SLCE: one read-out": n[0] == 1, "LEN: one more": n[1] == 2,
                         "TUNE: none": n[2] == 2 and n[3] == 2,
                         "SLCE's text in the title bar": strip("e2") != strip("page"),
                         "LEN's, another text": strip("f2") != strip("e2") and strip("f2") != strip("page"),
                         "shown as it slides in": strip("e1") != strip("page"),
                         "stock's countdown ends it": strip("gone") not in (strip("e2"), strip("f2"))}
                good = all(facts.values())
                return good, ("SLCE and LEN each show their read-out in the title bar once a turn, other knobs none"
                              if good else f"{facts} n={n}")
            later("readout", "SLCE / LEN read-outs (ColdFire)", "SLCE / LEN read-outs (ColdFire)",
                  [r_cmd, sorted(EMU_ENV.items())], ro_body)

        # 6k. v0.30: MACHINE SEL from one sample machine to another keeps SAMP (owner: the stock
        # commit resets the sound to the new machine's defaults, SAMP to OFF). Track 1 on
        # ONESHOT with SAMP 5; MACHINE SEL, DOWN, YES: the next sample machine, SAMP still 5
        if "smp_machine_commit" in lay:
            kit = 0x4210D08C
            sa, ty = kit + 52 + 20 + 2 * 43, kit + 52 + 0xDE
            ks = (f"wait:3,poke:{ty:#x}:08,poke:{sa:#x}:0500,wait:4,tap:2,wait:6,func-src,wait:20,down,wait:4,"
                  f"yes,wait:20,types,mem:{sa:#x}:2")
            kjs = work / "keepsamp.json"
            k_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ks, "--png-dir", work / "keepsamp", "--json", kjs]

            def k_body(tdir):
                rc, out = run("keep SAMP", k_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and kjs.exists():
                    r = json.loads(kjs.read_text())
                    m = r["memory"]
                    types = m.get("types@0") or [None]
                    facts = {"the next sample machine chosen": types[0] == 9,
                             "SAMP kept": m.get(hex(sa)) == "0500"}
                    good = all(facts.values())
                    why = f"{facts} types={types} mem={m}"
                return good, ("MACHINE SEL from ONESHOT to the next sample machine keeps SAMP" if good else why)
            later("keepsamp", "SAMP kept across sample machines (ColdFire)", "SAMP kept across sample machines (ColdFire)", [k_cmd, sorted(EMU_ENV.items())], k_body)

        # 6k2. v0.78 (owner): a track switched to PERC or a Monomachine machine starts on VOICES 1
        # (the VOICE SETUP page's own setter); one already there keeps what the user set. Run A:
        # track 1 from a stock machine (type 3) to PERC (5) by MACHINE SEL: DYN (0) before, 1 after,
        # track 2 untouched. Run B (its own emulator: a second MACHINE SEL in one run loses FUNC's
        # release): track 1 on a Monomachine machine (6) with VOICES set to 3 by the page's setter,
        # MACHINE SEL on to the next Monomachine machine (upstream: 7; ours: the entry after 6 in LIST_NEW, 18): still 3
        if "vc_track_voices" in lay:
            kit = 0x4210D08C                                   # 1.11 0x4210c08c
            ty = kit + 52 + 0xDE
            rv, cs, sv = lay["vc_track_voices"], lay["vc_cfg_seen"], 0x40029094
            from dnfw.waverider import coldfire as _cfw          # noqa: PLC0415
            # 2.0 M3 (the User, 2026-12-12): PERC (5, MACHINEDRUM) is the first entry of its lamp (coldfire.MD_LAMP), after DT2; the runs reach
            # it from the first DN2 machine (ST, FM TONE: not one-voice) by FUNC + DOWN, lamp by lamp, and go back by
            # FUNC + UP (msel.lamp_jump); run B goes from FM+ STAT (a Monomachine module's, DN2MK2's first) to the next
            _lamps = _cfw.MACHINE_LAMPS
            st = _lamps[0][1][0]
            n5 = next(k for k, (_n, ts) in enumerate(_lamps) if 5 in ts)
            to5, from5 = ",".join(["func-down,wait:3"] * n5), ",".join(["func-up,wait:3"] * n5)
            mb0 = next(ts[0] for n_, ts in _lamps if n_ == "DN2MK2")      # (FM+ STAT: DN2MK2's since the User's split)
            va = (f"wait:3,poke:{ty:#x}:{st:02x},wait:4,tap:2,wait:6,call:{rv:#x}:0,call:{rv:#x}:1,"
                  f"func-src,wait:20,{to5},wait:4,yes,wait:20,types,call:{rv:#x}:0,call:{rv:#x}:1")
            vb = (f"wait:3,poke:{ty:#x}:{mb0:02x},wait:4,tap:2,wait:6,call:{rv:#x}:0,call:{sv:#x}:long@{cs:#x}:0:3,"
                  f"call:{rv:#x}:0,func-src,wait:20,down,wait:4,yes,wait:20,types,call:{rv:#x}:0")
            # Run C (v0.78, owner 2026-11-29: SLICE too): the rule itself, vc_one_voice (rec.c), asked for
            # every machine type in MACHINE SEL's list on the compiled build. (Reaching SLICE through the
            # menu here is not possible: the harness's power-on snapshot is a v0.14 boot whose MACHINE SEL
            # list has no SLICE or FLEX; the machine sweep, from the build's own power-on, picks both.)
            # Runs A and B hold that the commit gives VOICES 1 where the rule says so.
            # 2.1 (the User, 2026-12-26): every type a track can hold, 0..95 (MACHINE SEL's built-in rows first, then the
            # rest: the reserved places machine genies fill, RIFT's 36..47 and TRX-SD's 58, and the wide machines' 64..95),
            # each with its want from dnfw.mnm.machines ONE_VOICE_TYPES, the list the C is generated from. LIST_NEW alone
            # never asked a lamp's type: the rule gave RIFT one voice (through mnm_index) and this run passed
            from dnfw.engines import machines as _em               # noqa: PLC0415
            _order = list(_cfw.LIST_NEW)
            _order += [t for t in range(_em.WIDE_SLOTS[-1] + 1) if t not in _order]
            vo = lay["vc_one_voice"]
            vc = "wait:3," + ",".join(f"call:{vo:#x}:{t}" for t in _order)
            # v0.79 (owner: "both: code gaps"): the other way and LIVE SELECT. Run D: a track on PERC (5) with VOICES 1 (the
            # page's setter) switched by MACHINE SEL up to the machine before it (FM DRUM, 3: not one-voice): DYN again.
            # Run E: the same with VOICES 3 set by the user: 3 stays. Run F: LIVE SELECT (on by default), track on type 3
            # DYN, the cursor rested on PERC: the preview gives VOICES 1; NO gives DYN back. Run G: the same with VOICES 3
            # set before it opens: the preview gives 1, NO gives 3 back (the saved value, not DYN)
            tick, rest = 0x466768B0, (250 * 120 + 500) // 1000    # msel.c TICK and REST, as step "livesel" reads them
            def setv(n):                                          # VOICES n through the page's own setter
                return f"call:{sv:#x}:long@{cs:#x}:0:{n}"
            rd = f"call:{rv:#x}:0"
            vd = (f"wait:3,poke:{ty:#x}:05,wait:4,tap:2,wait:6,{rd},{setv(1)},{rd},"
                  f"func-src,wait:20,{from5},wait:4,yes,wait:20,types,{rd}")
            ve = (f"wait:3,poke:{ty:#x}:05,wait:4,tap:2,wait:6,{rd},{setv(3)},{rd},"
                  f"func-src,wait:20,{from5},wait:4,yes,wait:20,types,{rd}")

            def vlive(pre):
                return (f"wait:3,poke:{ty:#x}:{st:02x},wait:4,tap:2,wait:6,{rd},{pre}func-src,wait:20,{to5},wait:8,"
                        f"addl:{tick:#x}:{rest + 50},wait:10,types,{rd},no,wait:20,types,{rd}")
            vf, vg = vlive(""), vlive(setv(3) + "," + rd + ",")
            # 1.0.1 (the User: leaving gives back the VOICES the track had; NO undoes it all). Run H: a track on type 3
            # with VOICES 3, LIVE SELECT's cursor rested on PERC (VOICES 1), then back on type 3: VOICES 3 again (v0.79
            # gave DYN), kept by YES. Run I: a PERC track on VOICES 1 whose sound keeps VOICES 3 (rec.c vc_keep, as the
            # rule's switch writes it), the cursor rested on FM DRUM (3: VOICES 3, nothing kept), then NO: PERC, VOICES 1
            # and the kept 3 back (rec.c vc_was), so a later leaving still gives 3. Run J: the sound's other record
            # fields come back with NO too (AMP ON/OFF set ON, ampsw.c as_set / as_on, around a preview on PERC)
            rest_ = f"wait:8,addl:{tick:#x}:{rest + 50},wait:10,types"
            vh = (f"wait:3,poke:{ty:#x}:{st:02x},wait:4,tap:2,wait:6,{rd},{setv(3)},{rd},func-src,wait:20,{to5},{rest_},{rd},"
                  f"{from5},{rest_},{rd},yes,wait:20,types,{rd}")
            vk, vw = lay.get("vc_keep", 0), lay.get("vc_was", 0)
            vi = (f"wait:3,poke:{ty:#x}:05,wait:4,tap:2,wait:6,{rd},{setv(1)},call:{vk:#x}:0:3,{rd},call:{vw:#x}:0,"
                  f"func-src,wait:20,{from5},{rest_},{rd},call:{vw:#x}:0,no,wait:20,types,{rd},call:{vw:#x}:0")
            aon = f"call:{lay['as_on']:#x}:sound0"
            vj = (f"wait:3,poke:{ty:#x}:{st:02x},wait:4,tap:2,wait:6,call:{lay['as_set']:#x}:sound0:1,{aon},func-src,wait:20,"
                  f"{to5},{rest_},{aon},no,wait:20,types,{aon}")
            # 2.2.0 (2.1.0's known issue: the rule held only through MACHINE SEL; rec.c vc_poll). Run K: a track on type 3 with
            # VOICES 3, its type byte written as a KIT LOAD, a PRESET or UNDO writes it (no commit) to PERC: VOICES 1, the 3
            # kept; written back to type 3: VOICES 3 again; the poll ran the rule twice. Run L, the negative control: the
            # same with the poll off (vc_poll_on 0, the build before): VOICES 3 all along, the rule never run. Since the
            # poll, runs D, E and I's PERC written at the start is such a load too: VOICES 1 before their first setter
            vpo, vpr = lay.get("vc_poll_on", 0), lay.get("vc_poll_rules", 0)

            def vload(pre):
                return (f"wait:3,{pre}poke:{ty:#x}:{st:02x},wait:4,tap:2,wait:6,{rd},{setv(3)},{rd},poke:{ty:#x}:05,wait:8,{rd},"
                        f"call:{vw:#x}:0,poke:{ty:#x}:{st:02x},wait:8,{rd},mem:{vpr:#x}:4")
            vk2, vl = vload(""), vload(f"poke:{vpo:#x}:00000000,")
            vjs = {k: work / f"voices1{k}.json" for k in "abcdefghijkl"}
            v_cmds = {k: [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                          "--snapshot", snap, "--steps", st, "--png-dir", work / f"voices1{k}", "--json", vjs[k]]
                      for k, st in (("a", va), ("b", vb), ("c", vc), ("d", vd), ("e", ve), ("f", vf), ("g", vg),
                                    ("h", vh), ("i", vi), ("j", vj), ("k", vk2), ("l", vl))}

            def v_body(tdir):
                got, was, aon_ = {}, [], []
                for k in "abcdefghijkl":
                    rc, out = run(f"one voice {k}", v_cmds[k], logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not vjs[k].exists():
                        return False, out[-800:]
                    r = json.loads(vjs[k].read_text())
                    fn = vo if k == "c" else lay["as_on"] if k == "j" else rv
                    c = [x["d0"] for x in r.get("direct_calls", []) if int(x["fn"], 16) == fn]
                    tys = [v[0] for k_, v in r["memory"].items() if k_.startswith("types@") and v]
                    got[k] = (c + [None] * 5, (tys + [None])[0], (tys + [None, None])[1])
                    if k == "i":
                        was = [x["d0"] for x in r.get("direct_calls", []) if int(x["fn"], 16) == vw] + [None] * 3
                    if k == "h":
                        got["h2"] = ((tys + [None] * 3)[2],)
                    if k in "kl":
                        got[k + "w"] = [x["d0"] for x in r.get("direct_calls", []) if int(x["fn"], 16) == vw] + [None]
                        got[k + "n"] = int(r["memory"].get(hex(vpr)) or "ff" * 4, 16)
                (ca, ta, _), (cb, tb, _), (cc, _tc, _) = got["a"], got["b"], got["c"]
                (cd, td, _), (ce, te, _), (cf, tf, tf2), (cg, tg, tg2) = got["d"], got["e"], got["f"], got["g"]
                (ch, th, th2), (ci, ti, ti2), (cj, tj, tj2) = got["h"], got["i"], got["j"]
                ck, cl = got["k"][0], got["l"][0]
                from dnfw.mnm import machines as _mm                  # noqa: PLC0415
                want = {t: int(t in _mm.ONE_VOICE_TYPES) for t in _order}

                def one(t):
                    return t is not None and t in _mm.ONE_VOICE_TYPES
                rule = {t: (1 if cc[i] else 0) if cc[i] is not None else None for i, t in enumerate(_order)}
                # (2.1) the types the User named as many-voiced, and every lamp's: none of them on one voice
                many = ({t for M, t, _p in _mm._ALL if M in (_em.analog2, _em.juno)} | set(_em.RIFT_TYPES)
                        | set(_em.GENIE_TYPES) | set(_mm.RESERVED) | set(_em.WIDE_SLOTS))
                facts = {"A: before, track 1 and 2 on DYN": ca[0] == 0 and ca[1] == 0,
                         "A: MACHINE SEL to PERC": ta == 5,
                         "A: then track 1 on VOICES 1, track 2 still DYN": ca[2] == 1 and ca[3] == 0,
                         "B: a Monomachine track (written as a LOAD: VOICES 1, 2.2.0) set to VOICES 3 by the page's setter": cb[0] == 1 and cb[1] == 3,
                         "B: MACHINE SEL on to the next Monomachine machine keeps VOICES 3": tb == _order[_order.index(mb0) + 1] and one(tb) and cb[2] == 3,
                         "C: the rule: one voice for MACHINEDRUM, SLICE, MONOMACHINE, FM+, DRUM, TB-303, PLAITS, SOPHIE and DRONE, none for any other type (0..95)": rule == want,
                         "C: none for ANALOG 2, JUNO, RIFT's machines, TRX-SD, a reserved type or a wide machine": all(rule.get(t) == 0 for t in many),
                         "D: a PERC track on VOICES 1, MACHINE SEL to a machine that is not one-voice: DYN again":
                             cd[:3] == [1, 1, 0] and td is not None and not one(td),
                         "E: the same with VOICES 3 set by the user: 3 stays":
                             ce[:3] == [1, 3, 3] and te is not None and not one(te),
                         "F: LIVE SELECT preview of PERC gives VOICES 1, NO gives DYN back":
                             cf[:3] == [0, 1, 0] and tf == 5 and tf2 == st,
                         "G: the same with VOICES 3 before it opens: the preview 1, NO gives 3 back":
                             cg[:4] == [0, 3, 1, 3] and tg == 5 and tg2 == st,
                         "H: VOICES 3, a preview on PERC gives 1, back on type 3 gives 3 (not DYN), YES keeps 3":
                             ch[:5] == [0, 3, 1, 3, 3] and th == 5 and th2 == st and got["h2"][0] == st,
                         "I: PERC on 1 keeping 3, a preview on FM DRUM gives 3, NO gives PERC on 1 with 3 kept again":
                             ci[:4] == [1, 1, 3, 1] and was[:3] == [3, -1, 3] and ti == st and ti2 == 5,
                         "J: the sound's other record fields (AMP ON) are back after a preview on PERC and NO":
                             cj[0] == 1 and cj[2] == 1 and tj == 5 and tj2 == st,
                         "K: VOICES 3, the type written to PERC as a LOAD writes it: VOICES 1, 3 kept; back to type 3: VOICES 3":
                             ck[:4] == [0, 3, 1, 3] and got["kw"][0] == 3 and got["kn"] == 2,
                         "L (negative control, the poll off as the build before): VOICES 3 all along, the rule never run":
                             cl[:4] == [0, 3, 3, 3] and got["ln"] == 0}
                good = all(facts.values())
                return good, ("a track switched to PERC starts on VOICES 1 (track 2 untouched); a Monomachine "
                              "track on VOICES 3 keeps 3 when switched to another; the rule gives one voice to MACHINEDRUM, "
                              "SLICE, MONOMACHINE, FM+, DRUM, TB-303, PLAITS, SOPHIE and DRONE and to no other type (0..95); leaving them for another kind "
                              "gives back the VOICES it had (3 set by the user stays); LIVE SELECT's NO gives back the VOICES it found, the "
                              "VOICES kept and the sound's other record fields; a machine written by a LOAD, a PRESET or UNDO "
                              "follows the same rule (the poll off: it does not)" if good else f"{facts} {got} kept={was}")
            later("voices1", "MACHINEDRUM, SLICE and the one-voice machines start on one voice, and leave it again (ColdFire)",
                  "MACHINEDRUM, SLICE and the one-voice machines start on one voice, and leave it again (ColdFire)", [v_cmds[k] for k in "abcdefghijkl"] + [sorted(EMU_ENV.items())], v_body)

        # 6m. v0.32: FUNC + turn on our machines' controls (a tester's list; the owner: a control
        # that jumps with FUNC goes on jumping to its next value, one that does not stays put).
        # Stock's jump kept where it is right (PERC's first control, by octaves); a control of
        # choices steps one choice a click the way the knob turned; any other control of ours
        # stays where it was; nothing changes without FUNC, with a stale knob, or on a stock
        # machine. (The emulator's encoders do not move a stock page's value: the setter's own
        # call of smp_quant is made, the knob's last turn poked and its time copied from the UI
        # clock by the stock memcpy.)
        if "smp_knob_at" in lay:
            from dnfw.mnm import machines as MMf      # noqa: PLC0415
            from dnfw.perc import machines as PMf     # noqa: PLC0415
            from dnfw.sampler import machines as SMf  # noqa: PLC0415
            kit = 0x4210D08C
            snd0 = kit + 52
            clock, memcpy = 0x4058F8D4, 0x40134770
            ptch, other = PMf.PARAMS[0][1], PMf.PARAMS[2][1]
            # SOPHIE's MODL (seven choices) since DPRO-WAVE (its WPRS) went, 2026-11-08
            wprs, wlo, wtop = PMf.PARAMS[7][1], PMf.PARAMS[7][2], PMf.PARAMS[7][3]   # MODL on H (2026-11-11)
            n_modl = len(MMf.MACHINES[MMf.NAMES.index("SOPHIE")].MNM.MODELS)
            w_on = _mnm_rep(wlo, wtop, n_modl, 1)
            w_off = _mnm_rep(wlo, wtop, n_modl, 0)
            dwave = MMf.TYPES[MMf.NAMES.index("SOPHIE")]
            n_eng = len(MMf.MONO_ENGINES)                # 2026-11-11: MONOMACHINE's ENGN (page 1 H)
            e_0, e_1 = _mnm_rep(wlo, wtop, n_eng, 0), _mnm_rep(wlo, wtop, n_eng, 1)
            q = next(r for r in SMf.QUANT if r[1] == SMf.PLAY_REC and "ONESHOT" in r[0])
            play = SMf.RECORDS[SMf.PLAY_REC][0]
            p_from, p_to = q[3][0], q[3][1]

            rid = {sl: r for r, sl, _lo, _t in PMf.PARAMS}
            rid[play] = SMf.PLAY_REC
            lfo_rec, lfo_slot = 94, 60                # v0.33: an LFO record (stock's, LFO3's first)

            cur_tcb = 0x4664BCDC                      # the running task's TCB (csrc/knobs/notch.c CUR_TCB)

            def fcase(ty, slot, old, held, knob, fresh, value, item=0):
                # item: 1 = the UI loop's own knob item is being handled (kn_item: kn_cur, kn_d of 3 counts, kn_tcb the
                # running task's), 0 = none (a CC, NRPN, a load: kn_cur 0)
                s = [f"poke:{lay['kn_cur']:#x}:{item:08x}", f"poke:{lay['kn_d']:#x}:{(3 * (1 if knob > 0 else -1)) & 0xFFFFFFFF:08x}",
                     f"call:{memcpy:#x}:{lay['kn_tcb']:#x}:{cur_tcb:#x}:4",
                     f"poke:{snd0 + 0xDE:#x}:{ty:02x}", f"poke:{snd0 + 20 + 2 * slot:#x}:{old:04x}",
                     f"poke:{lay['smp_func_held']:#x}:{held:08x}",
                     f"poke:{lay['smp_knob_d']:#x}:{knob & 0xFFFFFFFF:08x}"]
                s += [f"call:{memcpy:#x}:{lay['smp_knob_at']:#x}:{clock:#x}:4"] if fresh else \
                     [f"poke:{lay['smp_knob_at']:#x}:80000000"]   # (half the clock away: stale)
                r = lfo_rec if slot == lfo_slot else rid[slot]       # (the setter passes the record: v0.33 reads it)
                return s + [f"call:{lay['smp_quant']:#x}:sound0:{slot}:{value:#x}:{r}"]
            cases = [("PERC's first control: stock's octave jump kept", (5, ptch, 0x4000, 1, 1, True, 0x4C00), 0x4C00),
                     # 2026-12-10 (the User: "i want our pages to work as stock!"; replaces 2026-12-07's steps of 4): a
                     # control with no jump of its own takes stock FLTR DEC's jump with FUNC held, a knob item handled: to
                     # the record's default, then stays (docs/design/ui/knob-notch.md); a CC (no knob item) is never moved.
                     # (PERC's third control is HOLD, record 254, default 0x7f00 = 127: either way, from anywhere -> 127)
                     ("PERC, another control (HOLD) at 32, FUNC + turn right: its default, 127", (5, other, 0x2000, 1, 1, True, 0x2100, 1), 0x7F00),
                     ("PERC, another control (HOLD) at 32, FUNC + turn left: its default, 127", (5, other, 0x2000, 1, -1, True, 0x1F00, 1), 0x7F00),
                     ("PERC, another control at 126, right: its default, 127", (5, other, 0x7E00, 1, 1, True, 0x7F00, 1), 0x7F00),
                     ("PERC, another control at 1, left: its default, 127", (5, other, 0x0100, 1, -1, True, 0x0000, 1), 0x7F00),
                     ("PERC, another control at 127, right: stays", (5, other, 0x7F00, 1, 1, True, 0x7F00, 1), 0x7F00),
                     ("PERC, another control, a CC while FUNC is held (no knob item): as sent", (5, other, 0x2000, 1, 1, True, 0x5000, 0), 0x5000),
                     ("PERC, another control, FUNC released: the plain turn's value", (5, other, 0x2000, 0, 1, True, 0x2100, 1), 0x2100),
                     ("SOPHIE's MODL, right: the next choice in one click", (dwave, wprs, w_off << 8, 1, 1, True, 0x0000), w_on << 8),
                     ("SOPHIE's MODL, left: back in one click", (dwave, wprs, w_on << 8, 1, -1, True, 0x7F00), w_off << 8),
                     ("ONESHOT's PLAY, right: the next mode in one click", (8, play, p_from << 8, 1, 1, True, 0x0000), p_to << 8),
                     ("MONOMACHINE's ENGN, right: the next engine in one click",
                      (MMf.MONO_TYPE, wprs, e_0 << 8, 1, 1, True, 0x0000), e_1 << 8),
                     ("MONOMACHINE's ENGN, left: back in one click",
                      (MMf.MONO_TYPE, wprs, e_1 << 8, 1, -1, True, 0x7F00), e_0 << 8),
                     ("no FUNC: as it is", (5, other, 0x2000, 0, 1, True, 0x2100), 0x2100),
                     ("a stale knob: as it is", (5, other, 0x2000, 1, 1, False, 0x2100), 0x2100),
                     ("a stock machine: as it is", (1, other, 0x2000, 1, 1, True, 0x2100), 0x2100),
                     ("v0.33: an LFO control on PERC: stock's FUNC jump kept", (5, lfo_slot, 0x2000, 1, 1, True, 0x4000), 0x4000),
                     ("v0.33: an LFO control on a Monomachine track: stock's", (dwave, lfo_slot, 0x2000, 1, 1, True, 0x4000), 0x4000),
                     ("v0.33: an LFO control on ONESHOT: stock's", (8, lfo_slot, 0x2000, 1, 1, True, 0x4000), 0x4000)]
            # v0.66 (owner: FM+ DYN's FRQs "jump when func is held"): FUNC + turn on 1FRQ (x.x, 2 k/128)
            # and 2FRQ (x.xx, 4 (k/128)^2) goes to the next whole ratio the knob's way (knob 0, 64, 127;
            # 0, 64, 91, 111, 127), written as the record value nearest that knob (fmt.c mnm_val_for);
            # without FUNC both stay continuous
            dyn = MMf.TYPES[MMf.NAMES.index("FM+DYN")]

            def kn(j, v):
                lo, top = PMf.PARAMS[j][2], PMf.PARAMS[j][3]
                v = min(max(v - lo, 0), top)
                return (v * 254 + top) // (2 * top)

            def val_for(j, k_, t_, d_):
                lo, top = PMf.PARAMS[j][2], PMf.PARAMS[j][3]
                best, bd = -1, 1000
                for v in range(top + 1):
                    kv = (v * 254 + top) // (2 * top)
                    if (kv <= k_) if d_ > 0 else (kv >= k_):
                        continue
                    dd = abs(kv - t_)
                    if dd < bd or (dd == bd and d_ > 0):
                        bd, best = dd, v
                return lo + best

            def at_knob(j, k_):                       # a record value whose knob is K_
                lo, top = PMf.PARAMS[j][2], PMf.PARAMS[j][3]
                return next(lo + v for v in range(top + 1) if (v * 254 + top) // (2 * top) == k_)
            for j, nm, start, d_, tgt in ((0, "1FRQ", 30, 1, 64), (0, "1FRQ", 64, 1, 127), (0, "1FRQ", 30, -1, 0),
                                          (4, "2FRQ", 64, 1, 91), (4, "2FRQ", 91, 1, 111), (4, "2FRQ", 100, -1, 91),
                                          (4, "2FRQ", 127, 1, None)):
                old_v = at_knob(j, start)
                want = (old_v << 8) if tgt is None else (val_for(j, kn(j, old_v), tgt, d_) << 8)
                cases.append((f"v0.66: FM+ DYN {nm} at knob {start}, FUNC + turn {'right' if d_ > 0 else 'left'}: "
                              + ("stays at the end" if tgt is None else f"knob {tgt}"),
                              (dyn, PMf.PARAMS[j][1], old_v << 8, 1, d_, True, ((old_v + d_) & 0xFF) << 8), want))
            o1 = at_knob(0, 30)
            cases.append(("v0.66: FM+ DYN 1FRQ without FUNC: continuous, as it is",
                          (dyn, PMf.PARAMS[0][1], o1 << 8, 0, 1, True, (o1 + 1) << 8), (o1 + 1) << 8))
            fs = ["wait:3"]
            for _n, args, _w in cases:
                fs += fcase(*args)
            fs += [f"poke:{lay['smp_func_held']:#x}:00000000", f"poke:{snd0 + 0xDE:#x}:01", "wait:4"]
            fjs = work / "functurn.json"
            f_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ",".join(fs), "--png-dir", work / "functurn", "--json", fjs]

            def f_body(tdir):
                rc, out = run("FUNC + turn", f_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and fjs.exists():
                    calls = [c for c in json.loads(fjs.read_text())["direct_calls"]
                             if int(str(c.get("fn", "0")), 0) == lay["smp_quant"]]
                    got = [c["d0"] & 0xFFFF for c in calls]
                    facts = {n: (g == w) for (n, _a, w), g in zip(cases, got)}
                    good = len(got) == len(cases) and all(facts.values())
                    why = f"{facts} got={[hex(g) for g in got]}"
                return good, ("FUNC + turn: PERC's first control keeps stock's octave jumps; other plain controls "
                              "of ours jump to their default, as stock FLTR DEC (a CC is never moved); choices step one a click either way (WPRS, PLAY); no change without FUNC, "
                              "with a stale knob, or on a stock machine" if good else why)
            later("functurn", "FUNC + turn (ColdFire)", "FUNC + turn (ColdFire)", [f_cmd, sorted(EMU_ENV.items())], f_body)

        # 6m2. v0.55 (owner: "add the recorded buffers (1-8) to the end of the project RAM list"):
        # SAMP on a sample machine goes on past 127 to the eight FLEX buffers (their codes,
        # BUF_SAMP0 + 2 b). The knob (the setter's own call of smp_quant, the knob's last turn
        # poked fresh): 127 -> B1, B1 -> B2, B1 -> 127, B8 held, 5 -> 6 and 122 -> 123 as before, a
        # stale knob as before. Knob D at 127 turned right by the panel's encoder (the stock knob
        # stops at the record's 127: smp_ui_pop takes it on): B1, the list up on it, naming the
        # buffer; DOWN B2, UP B1, UP 127 (smp_set_samp's write past the record, through smp_quant)
        if "rt_buf_code" in lay:
            from dnfw.sampler import machines as SMp   # noqa: PLC0415
            kit = 0x4210D08C
            snd0 = kit + 52
            samp0 = snd0 + 20 + 2 * 43
            clock, memcpy = 0x4058F8D4, 0x40134770
            srec = SMp.SAMP_REC
            b1, b2, b8 = SMp.BUF_SAMP0, SMp.BUF_SAMP0 + 2, SMp.BUF_SAMP0 + 14

            def pcase(ty, old, knob, fresh, value):
                q = [f"poke:{snd0 + 0xDE:#x}:{ty:02x}", f"poke:{samp0:#x}:{old:04x}",
                     f"poke:{lay['smp_knob_d']:#x}:{knob & 0xFFFFFFFF:08x}"]
                q += [f"call:{memcpy:#x}:{lay['smp_knob_at']:#x}:{clock:#x}:4"] if fresh else \
                     [f"poke:{lay['smp_knob_at']:#x}:80000000"]
                return q + [f"call:{lay['smp_quant']:#x}:sound0:43:{value:#x}:{srec}"]
            pcases = [("127, a detent right: B1", (8, 0x7F00, 1, True, 0x8000), b1 << 8),
                      ("B1, right: B2", (8, b1 << 8, 1, True, (b1 + 1) << 8), b2 << 8),
                      ("B1, left: 127", (8, b1 << 8, -1, True, (b1 - 1) << 8), 0x7F00),
                      ("B8, right: held", (8, b8 << 8, 1, True, (b8 + 1) << 8), b8 << 8),
                      ("STRETCH 127, right: B1", (10, 0x7F00, 1, True, 0x8000), b1 << 8),
                      ("5, right: 6 (as before)", (8, 0x0500, 1, True, 0x0600), 0x0600),
                      ("122, right: 123 (as before)", (8, 0x7A00, 1, True, 0x7B00), 0x7B00),
                      ("a stale knob: as it is", (8, 0x7F00, 1, False, 0x7F00), 0x7F00)]
            ps = ["wait:3"] + [f"poke:{kit + 52 + 1163 * t + 0xDE:#x}:08" for t in range(16)]
            for _n, args, _w in pcases:
                ps += pcase(*args)
            # the list and the pages, buffer 1 holding a take (its bytes poked), the others empty
            # (rt_on follows the pool's directory: smp_dir_ok set first, then the take's bytes)
            ps += [f"poke:{lay['smp_dir_ok']:#x}:00000001", "wait:4", f"poke:{lay['rt_play']:#x}:" + "00" * 8,
                   f"poke:{lay['rt_rbytes']:#x}:00001000" + "00000000" * 15,
                   f"poke:{snd0 + 0xDE:#x}:08", f"poke:{samp0:#x}:7f00", f"poke:{lay['smp_knob_at']:#x}:80000000",
                   "wait:6", "tap:2", "wait:10", "spin:3:1", "wait:10", "png:list_b1",
                   f"mem:{samp0:#x}:2", f"mem:{lay['smp_lst_open']:#x}:4",
                   "down", "wait:8", "png:list_b2", f"mem:{samp0:#x}:2",
                   "up", "wait:8", f"mem:{samp0:#x}:2", "up", "wait:8", f"mem:{samp0:#x}:2",
                   "no", "wait:8", f"poke:{lay['smp_samp_turned']:#x}:80000000",   # (no turn: the list stays shut)
                   f"poke:{samp0:#x}:{b1:02x}00", f"poke:{lay['smp_overlay_dirty']:#x}:00000001",
                   "wait:10", "png:page1_b1", "tap:2", "wait:10", "png:page2_b1",
                   f"poke:{samp0:#x}:{b2:02x}00", f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:10",
                   "png:page2_b2", f"mem:{lay['rt_on']:#x}:4", f"mem:{lay['rt_rbytes']:#x}:4",
                   f"poke:{snd0 + 0xDE:#x}:01", "wait:4"]
            pjs = work / "flexpool.json"
            p_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ",".join(ps), "--png-dir", work / "flexpool", "--json", pjs]

            def p_body(tdir):
                rc, out = run("FLEX buffers in the list", p_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and pjs.exists():
                    r = json.loads(pjs.read_text())
                    calls = [c for c in r["direct_calls"] if int(str(c.get("fn", "0")), 0) == lay["smp_quant"]]
                    got = [c["d0"] & 0xFFFF for c in calls]
                    facts = {n: (g == w) for (n, _a, w), g in zip(pcases, got)}
                    m = r["memory"]
                    lo, sp = hex(lay["smp_lst_open"]), hex(samp0)
                    sh = {n: pathlib.Path(r["screens"][n]).read_bytes() if n in r["screens"] else b""
                          for n in ("list_b1", "list_b2", "page1_b1", "page2_b1", "page2_b2")}
                    facts["knob D at 127, a detent right (the panel's encoder): B1, the list up on it"] = \
                        m.get(sp) == f"{b1:02x}00" and int(m.get(lo, "0"), 16) == 1
                    facts["DOWN: B2, UP: B1, UP: 127"] = [m.get(f"{sp}@2"), m.get(f"{sp}@3"), m.get(f"{sp}@4")] == \
                        [f"{b2:02x}00", f"{b1:02x}00", "7f00"]
                    facts["each view drawn, B1 and B2 told apart (FLEX BUF 1 holding its take, FLEX EMPTY 2)"] = \
                        all(sh.values()) and len(set(sh.values())) == 5 and \
                        m.get(hex(lay["rt_on"])) == "00000001" and m.get(hex(lay["rt_rbytes"])) == "00001000"
                    good = len(got) == len(pcases) and all(facts.values())
                    why = f"{facts} got={[hex(g) for g in got]} mem={m}"
                return good, ("SAMP past 127 to the FLEX buffers B1..B8 by the knob and in the list, as before "
                              "below; a stale knob as before; the list and both pages name the buffer" if good else why)
            later("flexpool", "FLEX buffers in every sample machine's SAMP (ColdFire)",
                  "FLEX buffers in every sample machine's SAMP (ColdFire)", [p_cmd, sorted(EMU_ENV.items())], p_body)

        # 6n. v0.32: the DSP load meter. smp_dsp_load gives the last half second's peak (the
        # idle packets' unit 18, permille) in percent, rounded, and -1 when none came in the last
        # second; v0.32..v0.43 a PERC page with FUNC held drew it in the tempo's place, v0.44 the
        # system meter draws it (D, with C and H) in the title bar's corner on every page
        # 2026-11-19 (the User: "could the cpu/dsp/memory meters be bigger, and only come on double click + hold (or one
        # click and a half) on the FUNC button?"): the meter is up only while FUNC, tapped and pressed again within
        # 0.35 s, is held, over the page body. The emulator's frame clock stands still: each press is timed by FRAMES
        # poked (FUNC's items are read at once). On SYN (stock's FUNC hold changes nothing there, measured on 1.12):
        # FUNC held alone and a slow double tap (1,000 frames) draw nothing; tap + hold 300 frames apart draws the
        # meter, and its release the page as before; FUNC + SRC with it up is a plain FUNC + SRC (MACHINE SEL) and the
        # meter is gone at the SRC press
        if "smp_dsp_load" in lay:
            fr = lambda v: f"poke:0x4058f8d4:{v:08x}"                     # noqa: E731  FRAMES
            mb = lay.get("mtr_big", lay["smp_func_held"])                 # (a build without it fails "the build has")
            rd = f"mem:{mb:#x}:4"

            def gesture(t, gap):                                          # the old one (FUNC tap + hold): nothing now
                return [fr(t), "press:17", "release:17", fr(t + gap), "press:17", "wait:30"]
            # 2026-11-21..27 [TEMPO] held a second showed it; 2026-11-28 (the User: "[TEMPO] double tap toggles the CPU
            # meter"): [TEMPO] (code 9) tapped twice (the second press within stock's own double-press window) turns it
            # on, the TEMPO screen the first tap opened closed by the second; tapped twice again, off and the page as
            # before; FUNC's gesture shows nothing
            ms = ["wait:3", "tap:2", "wait:150",
                  f"poke:{lay['smp_load_peak']:#x}:00000274",                  # 628 permille
                  # (the emulator runs no audio periods: the clock and the packet's time are set)
                  f"poke:{lay['smp_periods']:#x}:00001000", f"poke:{lay['smp_load_seen']:#x}:00000fff",
                  f"call:{lay['smp_dsp_load']:#x}",
                  "tap:2", "wait:150", "png:base",
                  fr(0x100000), "press:17", "wait:30", "png:hold", rd, "release:17", "wait:20",       # FUNC held alone
                  *gesture(0x110000, 1000), "png:slow", rd, "release:17", "wait:20",                 # a slow double tap
                  *gesture(0x120000, 300), "png:old", rd, "release:17", "wait:20",                   # the old tap + hold
                  "press:9", "release:9", "press:9", "release:9", "wait:30", "png:big", rd,       # [TEMPO] tapped twice
                  "press:9", "release:9", "press:9", "release:9", "wait:30", "png:after", rd,     # ... and again
                  # 2026-11-28 (the User: "pressing any pages should exit it"): [FLTR] (3) alone, the control: its
                  # page; back to SYN (its 1/3, not the 3/3 of base), the meter on, a knob turned: still up; [FLTR]: the meter off, FLTR's page as
                  # without it
                  "press:3", "release:3", "wait:30", "png:fltr", "press:2", "release:2", "wait:30", "png:syn",
                  "press:9", "release:9", "press:9", "release:9", "wait:30", "spin:2:1", "wait:30", rd,
                  "spin:2:-1", "wait:30",
                  "press:3", "release:3", "wait:30", "png:fltr_m", rd,                             # the page key
                  "press:2", "release:2", "wait:30",
                  f"poke:{lay['smp_load_seen']:#x}:00000000",
                  f"call:{lay['smp_dsp_load']:#x}", "wait:4"]
            mjs = work / "meter.json"
            m_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ",".join(ms), "--png-dir", work / "meter", "--json", mjs]

            def m_body(tdir):
                rc, out = run("load meter", m_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and mjs.exists():
                    r = json.loads(mjs.read_text())
                    d0 = [c["d0"] for c in r["direct_calls"] if int(str(c["fn"]), 0) == lay["smp_dsp_load"]]
                    shots = {k: pathlib.Path(v).read_bytes() for k, v in r["screens"].items()}
                    ups = [int(v, 16) for k, v in r.get("memory", {}).items() if k.split("@")[0] == f"{mb:#x}"]
                    facts = {"628 permille reads 63 %": d0[:1] == [63],
                             "none in the last second reads -1": d0[1:2] == [-1],
                             "the build has the big meter (mtr_big)": "mtr_big" in lay,
                             "FUNC held alone: no meter, the page as it was": ups[0:1] == [0]
                             and shots.get("hold") == shots.get("base"),
                             "a slow double tap (1,000 frames): no meter": ups[1:2] == [0]
                             and shots.get("slow") == shots.get("base"),
                             "FUNC tapped then held (the old gesture): no meter now": ups[2:3] == [0]
                             and shots.get("old") == shots.get("base"),
                             "[TEMPO] tapped twice: the meter on over the page": ups[3:4] == [1]
                             and shots.get("big") != shots.get("base"),
                             "tapped twice again: off, the page as before it (the TEMPO screen opened and closed)":
                             ups[4:5] == [0] and shots.get("after") == shots.get("base"),
                             "the control: [FLTR] alone opens its page (not SYN's), [SYN] leaves it (SYN 1/3: "
                             "stock's SYN key from another page)":
                             shots.get("fltr") not in (None, shots.get("base"))
                             and shots.get("syn") not in (None, shots.get("fltr")),
                             "the meter on again, a knob turned: still up (not a page key)": ups[5:6] == [1],
                             "[FLTR] with the meter on: the meter off, FLTR's page as without it":
                             ups[6:7] == [0] and shots.get("fltr_m") == shots.get("fltr")}
                    good = len(d0) == 2 and len(ups) == 7 and all(facts.values())
                    why = f"{facts} d0={d0} mtr_big={ups}"
                return good, ("the DSP load meter: the half second's peak in percent, none when the DSP is "
                              "silent; the system meter toggled by [TEMPO] tapped twice (not FUNC's old gesture), "
                              "the page as before when off; a page key turns it off and opens its page" if good else why)
            later("meter", "DSP load meter (ColdFire)", "DSP load meter (ColdFire)", [m_cmd, sorted(EMU_ENV.items())], m_body)

        # 6n2. 2026-11-17 (the User): FX acts on its release; held a second, every track's two insert slots on one screen
        # (csrc/inserts/ovw.c). scripts/emu_ins_overview.py: the tap on the release, stock's value view while held,
        # all 32 slots against dnfw.inserts.overview pixel for pixel, a FULL XDLY, another key closing it, FUNC + FX
        # stock's, no fault
        if "ovw_up" in lay:
            ow = work / "insovw"
            o_cmd = [a.venv, "-u", "scripts/emu_ins_overview.py", "--venv", a.venv, "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--work", ow]

            def o_body(tdir):
                rc, out = run("inserts overview", o_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "OVERVIEW OK" in out
                return good, ("FX on its release; held a second, the overview, every slot as the model; another key "
                              "closes it; FUNC + FX stock's; a distortion picked with AUTO OFF, FUNC + long push G "
                              "resets AUTO to OFF (2026-11-19)" if good else out[-900:])
            later("insovw", "FX on its release, the inserts overview held a second (ColdFire)",
                  "FX on its release, the inserts overview held a second (ColdFire)", [o_cmd, sorted(EMU_ENV.items())], o_body)

        # 6n3. 2026-11-17 (the User: "lets try them all, we can revert what we dont like"): SYN, FLTR, MOD and AMP held a
        # second show their overviews (csrc/inserts/ovw.c, ovw_draw.c). scripts/emu_overviews.py: each key's tap steps on
        # its release and a 0.5 s hold shows stock's values with no step (stock's behaviour, untouched), held 1.3 s the
        # overview pixel for pixel dnfw.overviews with the data read back from RAM, closed on the release with no step,
        # another key closing it, the redraws alone over the glass, no fault. 2026-11-19: VOICE's too
        # (scripts/emu_voice_overview.py, run by emu_overviews.py)
        if "ovw_alone" in lay:
            vw = work / "overviews"
            v_cmd = [a.venv, "-u", "scripts/emu_overviews.py", "--venv", a.venv, "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--work", vw]

            def v_body(tdir):
                rc, out = run("page key overviews", v_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "OVERVIEWS OK" in out
                return good, ("SYN, FLTR, MOD, AMP, VOICE: taps, value views and the VOICE menu as stock; held a second, "
                              "each overview as the model; closed on the release, no step" if good else out[-900:])
            v_what = ("SYN, FLTR, MOD, AMP, VOICE held a second: their overviews; taps, value views and the VOICE menu as "
                      "stock (ColdFire)")
            later("overviews", v_what, v_what, [v_cmd, sorted(EMU_ENV.items())], v_body)

        # 6n3b. 2026-11-20 (the User: "UP/DOWN should page through the pages of AMP and FX ... like any other pages"):
        # csrc/scope/scope.c amp_arrow, csrc/inserts/ins.c fx_arrow. scripts/emu_updown_pages.py: on every page key's
        # pages (TRIG SYN FLTR MOD AMP FX and FUNC + FX's send pages) DOWN steps to the last page and stays, UP back to
        # page 1 and stays, a held DOWN's repeats step, FUNC + DOWN steps nothing, a trig held / KEYBOARD on / grid
        # recording step as without (stock 1.12's rule on its own pages, measured); on AMP and FX each step leaves the
        # glass the page key leaves; a routes popup up takes the arrows
        if "amp_sub" in lay and "ins_up" in lay:
            ud_work = work / "updown"
            ud_cmd = [a.venv, "-u", "scripts/emu_updown_pages.py", "--build", a.build, "--snapshot", snap,
                      "--work", ud_work]

            def ud_body(tdir):
                rc, out = run("updown pages", ud_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "UPDOWN OK" in out
                return good, ("UP / DOWN step AMP's and FX's pages as stock steps its own (stop at the ends, repeats, "
                              "not with FUNC; a trig held, KEYBOARD, grid recording alike), each step the page key's "
                              "glass; stock's pages and the send pages unchanged; a popup of ours keeps the arrows"
                              if good else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            ud_what = "UP / DOWN page through AMP's and FX's pages as stock's own pages; stock's pages unchanged (ColdFire)"
            later("updown", ud_what, ud_what, [ud_cmd, sorted(EMU_ENV.items())], ud_body)

        # 6n3c. 2026-12-23 (the User: "i wish the reverb could be louder compared to the dry signal ... we have knob H that
        # is not used", "0 +12db ... increments of 3db"): csrc/fxpage BOOST. scripts/emu_boost.py: on the Reverb page, H
        # shows its step as a dial and its dB, five clicks right give the kit's field 1..4 (held at +12 dB), back left
        # removes it, a kit arriving with a step shows it, TYPE FDN8 keeps H as BOOST; no fault
        if "wish_get" in lay and "wish_put" in lay:
            bo_work = work / "boostui"
            bo_cmd = [a.venv, "-u", "scripts/emu_boost.py", "--build", a.build, "--snapshot", snap,
                      "--json", bo_work / "boost.json"]

            def bo_body(tdir):
                bo_work.mkdir(parents=True, exist_ok=True)
                rc, out = run("boost ui", bo_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "BOOST OK" in out
                return good, ("H on the Reverb page: 0, +3, +6, +9, +12 dB drawn, the kit's field 1..4 and removed at 0, "
                              "a loaded step shown, FDN8 alike, no fault"
                              if good else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            bo_what = "the Reverb page's BOOST (H): 0 .. +12 dB in its dB, the kit's step, on every TYPE (ColdFire)"
            later("boostui", bo_what, bo_what, [bo_cmd, sorted(EMU_ENV.items())], bo_body)

        # 6n2. 2026-11-17 (the User, v0.57.1 on the User's DN2: "creating / initialising a new project shows an error popup").
        # Measured on the unit: no stock ERROR; the box was our meter's "!CPU" label. Stock's project work (a LOAD,
        # the working-copy write after it, INIT NEW, SAVE) runs in its file worker, the one prio-2 task, which runs
        # only when every other task waits; the meter counted it as load (csrc/meter/hooks.S). Through the panel:
        # SETTINGS > PROJECT > LOAD PROJECT > CREATE NEW, then MANAGE PROJECTS > slot 002 > INIT NEW. Fails on any
        # ERROR from stock's SUCCESS/ERROR popup (0x4009ea1c, its result in d2 at 0x4009ea2c), on a fault, when INIT
        # NEW writes nothing, and when a switch into the worker does not open the meter's idle interval (MTR_I_ON)
        # or the worker never ran (the emulator models no DMA timer, so the meter's figure itself cannot be read)
        if "mtr_switch" in lay:
            ns = ("wait:3,tap:8,wait:20,yes,wait:20,yes,wait:30,down,wait:6,yes,wait:150,png:created,"
                  "no,wait:10,no,wait:10,no,wait:10,tap:8,wait:20,yes,wait:20,down,down,yes,wait:30,down,wait:6,yes,"
                  "wait:20,right,wait:20,png:menu,yes,wait:150,png:inited")
            njs = work / "newproj.json"
            n_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ns, "--switch-watch", "--regs-at", "0x4009ea2c",
                     "--regs-at", "0x4012ca74", "--regs-last", "400", "--png-dir", work / "newproj", "--json", njs]

            def n_body(tdir):
                rc, out = run("new project", n_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and njs.exists():
                    r = json.loads(njs.read_text())
                    results = [int(x["D2"], 16) for x in r["regs_at"].get("0x4009ea2c", [])]
                    writes = len(r["regs_at"].get("0x4012ca74", []))
                    sw = r["switch_watch"]
                    shots = {k: pathlib.Path(v).read_bytes() for k, v in r["screens"].items()}
                    facts = {"CREATE NEW: stock's popup once, SUCCESS (result 0)": results == [0],
                             "INIT NEW writes the slot (more than 100 +Drive writes in all)": writes > 100,
                             "INIT NEW changes the list": shots.get("menu") != shots.get("inited"),
                             "no fault": not r["faults"],
                             "the file worker (prio 2) ran": sw["into_worker"] > 0,
                             "every switch into it opened the meter's idle interval": sw["opened"] == sw["into_worker"]}
                    good = all(facts.values())
                    why = f"{facts} results={results} writes={writes} switch_watch={sw}"
                return good, ("a new project through LOAD's CREATE NEW and MANAGE's INIT NEW: SUCCESS, no ERROR, no "
                              "fault; stock's file worker counted as idle by the meter (no !CPU from its work)"
                              if good else why)
            later("newproj", "new project (ColdFire)", "new project (ColdFire)", [n_cmd, sorted(EMU_ENV.items())], n_body)

        # 6n3. 2026-12-18: a NEW project kept the old one's wishes records (stock's project initialiser writes a sound's
        # fields one by one and copies the kit 128 times, our records with it: the routes, ENV2, the first routes' depths
        # and the kit's values went on, after a SAVE and a power-off too). Through the panel with stock's own tasks and the
        # whole UI pass (scripts/emu_newproject.py): route, ENV2, insert, tuning, PERFORM, kit value set; a LOAD of an
        # untouched project (the control), CREATE NEW, 5 s, SAVE AS, LOAD, a power-off without a SAVE
        if "wish_new_stub" in lay:
            nc_js = work / "newclean" / "newproject.json"
            nc_cmd = [a.venv, "-u", "scripts/emu_newproject.py", "--build", bdir, "--snapshot", snap.parent / "ui1200M.snap",
                      "--layout", ROOT / "src/dnfw/mods/waverider_code.json", "--out", work / "newclean"]

            def nc_body(tdir):
                rc, out = run("newclean", nc_cmd, logs, env=EMU_ENV, trace=tdir)
                facts = json.loads(nc_js.read_text())["facts"] if nc_js.exists() else {}
                good = rc == 0 and len(facts) >= 9 and all(facts.values())
                return good, (f"a NEW project has none of the old one's values, shown or played: after 5 s, a SAVE, a LOAD, a "
                              f"power-off; {len(facts)} facts" if good else out[-800:])
            later("newclean", "a NEW project starts with no Wishes record (ColdFire)", "a NEW project starts empty (ColdFire)",
                  [nc_cmd, sorted(EMU_ENV.items())], nc_body)

        # 6n4. 2026-12-18: the same for every clear and INIT (stock's initialisers of a sound, a kit and a pattern write
        # field by field: ours stayed, shown and played), through the panel (scripts/emu_clears.py): INIT of a sound, a
        # pattern's and a kit's CLEAR, a fresh sound pasted, stock's UNDO of each (ours back with its own), SAVE and LOAD,
        # the stored clears; the sequence's CLEAR keeps the kit and ours
        if "wish_sound_init" in lay:
            cl_js = work / "clears" / "clears.json"
            cl_cmd = [a.venv, "-u", "scripts/emu_clears.py", "--build", bdir, "--snapshot", snap.parent / "ui1200M.snap",
                      "--layout", ROOT / "src/dnfw/mods/waverider_code.json", "--out", work / "clears"]

            def cl_body(tdir):
                rc, out = run("clears", cl_cmd, logs, env=EMU_ENV, trace=tdir)
                facts = json.loads(cl_js.read_text())["facts"] if cl_js.exists() else {}
                good = rc == 0 and len(facts) >= 34 and all(facts.values())
                return good, (f"a cleared or INIT sound, kit and pattern keep nothing of ours, shown or played, stock's UNDO brings "
                              f"it back, SAVE and LOAD the same, a lamp's machine stays through an INIT; {len(facts)} facts" if good else out[-800:])
            later("clears", "a cleared or INIT sound, kit, pattern keep no Wishes record; UNDO (ColdFire)",
                  "clears and INIT leave none of ours (ColdFire)", [cl_cmd, sorted(EMU_ENV.items())], cl_body)

        # 6o. v0.33: MACHINE SEL to a Monomachine machine gives it its own start (dnfw.mnm's
        # DEFAULTS: SID on PULS, PW at the middle), not the shared records' defaults. A real
        # MACHINE SEL first (6k's: ONESHOT to the next sample machine; its commit's arguments
        # kept), then the commit called again for track 1 to SOPHIE (SID until 2026-11-08): its
        # eight records' words
        if "smp_machine_commit" in lay:
            from dnfw.mnm import machines as MMo     # noqa: PLC0415
            from dnfw.perc import machines as PMo    # noqa: PLC0415
            from dnfw.perc import live as PLo        # noqa: PLC0415
            kit = 0x4210D08C
            snd0 = kit + 52
            sa, ty = snd0 + 20 + 2 * 43, snd0 + 0xDE
            sid = MMo.TYPES[MMo.NAMES.index("SOPHIE")]
            cm = lay["smp_machine_commit"]
            want = [PLo.knob_word(x, top, lo) for (_r, _s, lo, top), x in zip(PMo.PARAMS, MMo.DEFAULTS["SOPHIE"])]
            os_ = (f"wait:3,poke:{ty:#x}:08,poke:{sa:#x}:0500,wait:4,tap:2,wait:6,func-src,wait:20,down,wait:4,"
                   f"yes,wait:20,call:{cm:#x}:arg1@{cm:#x}:0:{sid}:arg4@{cm:#x}:arg5@{cm:#x},wait:10,types,"
                   + ",".join(f"mem:{snd0 + 20 + 2 * sl:#x}:2" for _r, sl, _lo, _t in PMo.PARAMS))
            # 2026-11-11: MONOMACHINE's own start (its first engine's, ENGN on it), and an engine change's: ENGN
            # turned by the setter (smp_quant, then its value written as the setter writes it) to the third engine
            # gives that engine's start, ENGN as turned (rec.c mono_poll, from the UI's poll)
            from dnfw.perc import program as PPo     # noqa: PLC0415
            mono_slots = [sl for _r, sl, _lo, _t in PMo.PARAMS] + [PPo.MONO_TUNE_REC[1]]
            e_slot, e_rid = PMo.PARAMS[7][1], PMo.PARAMS[7][0]
            e2 = MMo.MONO_ENGINES[2]
            e2_word = _mnm_rep(PMo.PARAMS[7][2], PMo.PARAMS[7][3], len(MMo.MONO_ENGINES), 2) << 8
            mono_want = [PLo.mnm_slot_words(MMo.NAMES.index(n), MMo.DEFAULTS[n])
                         for n in (MMo.MONO_ENGINES[0], e2)]
            mono_want[1][e_slot] = e2_word
            mono_want = [[w[sl] for sl in mono_slots] for w in mono_want]
            mono_m = ",".join(f"mem:{snd0 + 20 + 2 * sl:#x}:2" for sl in mono_slots)
            from dnfw.waverider import pages as WPo  # noqa: PLC0415
            mono_first = MMo.CF_ALL[MMo.CF_MONO]
            mono_recs = [next(r for r in WPo.MNM_RECS if r[1] == sl) for sl in mono_slots]

            def mono_view(i, w):
                """slot i's word as the page reads it on the first engine: a choice's index, else the word"""
                _r, _sl, lo, top = mono_recs[i]
                n = WPo._choices(mono_first).get(WPo.mnm_pnames(mono_first)[WPo.MNM_RECS.index(mono_recs[i])], 0)
                if not n:
                    return ("w", w)
                v = min(max((w >> 8) - lo, 0), top)
                k = (v * 254 + top) // (2 * top)
                if n == "pch":
                    return ("c", WPo._pch_names()[0][k])
                n = n if isinstance(n, int) else len(n)
                return ("c", (k * n) >> 7)
            os_ += (f",call:{cm:#x}:arg1@{cm:#x}:0:{MMo.MONO_TYPE}:arg4@{cm:#x}:arg5@{cm:#x},wait:10,types,{mono_m},"
                    f"call:{lay['smp_quant']:#x}:sound0:{e_slot}:{e2_word:#x}:{e_rid},"
                    f"poke:{snd0 + 20 + 2 * e_slot:#x}:{e2_word:04x},wait:10,{mono_m}")
            # 2026-11-20 (the table of hosts): DRUM the same by TYPE: MACHINE SEL to DRUM starts KICK's place (both
            # pages), TYPE turned to SNAR (the setter, then its word written) starts SNARE's place, TYPE as turned
            drum_h = MMo.HOST_BY_NAME.get("DRUM")
            drum_slots = [sl for _r, sl, _lo, _t in WPo.MNM_RECS[:16]]
            drum_m = ",".join(f"mem:{snd0 + 20 + 2 * sl:#x}:2" for sl in drum_slots)
            if drum_h is not None:
                d_places = [MMo.CF_ALL[i] for i in MMo.CF_HOST_PLACES["DRUM"]]
                d_lo, d_top = WPo.MNM_RECS[drum_h.J][2:4]
                d1_word = _mnm_rep(d_lo, d_top, len(d_places), 1) << 8
                drum_want = [WPo.mnm_default_words(P.DEFAULTS, P)[:16] for P in d_places[:2]]
                drum_want[1][drum_h.J] = d1_word
                os_ += (f",call:{cm:#x}:arg1@{cm:#x}:0:{drum_h.TYPE}:arg4@{cm:#x}:arg5@{cm:#x},wait:10,types,{drum_m},"
                        f"call:{lay['smp_quant']:#x}:sound0:{e_slot}:{d1_word:#x}:{e_rid},"
                        f"poke:{snd0 + 20 + 2 * e_slot:#x}:{d1_word:04x},wait:10,{drum_m}")

            def drum_view(j, w):
                """control j's word on DRUM KICK's page: a choice's index, else the word"""
                P = MMo.CF_ALL[MMo.CF_HOST_PLACES["DRUM"][0]]
                _r, _sl, lo, top = WPo.MNM_RECS[j]
                n = WPo._choices(P).get(WPo.mnm_pnames(P)[j], 0)
                if not n:
                    return ("w", w)
                v = min(max((w >> 8) - lo, 0), top)
                return ("c", ((v * 254 + top) // (2 * top) * (n if isinstance(n, int) else len(n))) >> 7)
            ojs = work / "mnmdefaults.json"
            o_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--args-at", hex(cm), "--steps", os_, "--png-dir", work / "mnmdefaults",
                     "--json", ojs]

            def o_body(tdir):
                rc, out = run("mnm defaults", o_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and ojs.exists():
                    m = json.loads(ojs.read_text())["memory"]
                    types = m.get("types@0") or [None]
                    got = [int(m.get(f"{snd0 + 20 + 2 * sl:#x}", "0") or "0", 16) for _r, sl, _lo, _t in PMo.PARAMS]
                    facts = {"track 1 is SOPHIE": types[0] == sid, "its eight controls at SOPHIE's own start": got == want}
                    # 2026-11-11: after SOPHIE's (types, eight reads), MONOMACHINE's commit (types, nine reads) and its
                    # engine change (nine reads), in the order read
                    vals = list(m.values())
                    k0 = 1 + len(PMo.PARAMS)
                    types1 = vals[k0] if len(vals) > k0 and isinstance(vals[k0], list) else [None]
                    nine = len(mono_slots)
                    mono_got = [[int(str(v or "0"), 16) for v in vals[k0 + 1 + nine * i:k0 + 1 + nine * (i + 1)]]
                                for i in (0, 1)]
                    facts["track 1 is MONOMACHINE"] = types1[0] == MMo.MONO_TYPE
                    # (MACHINE SEL writes through the setter, whose smp_quant snaps a choice to the middle of its span:
                    # a choice control is held to its choice, as the page reads it; every other word exactly)
                    facts["MONOMACHINE starts on its first engine, at that engine's start (TUNE on page 2 H)"] = \
                        [mono_view(j, w) for j, w in enumerate(mono_got[0])] == \
                        [mono_view(j, w) for j, w in enumerate(mono_want[0])]
                    facts[f"ENGN turned to {e2}: {e2}'s start, ENGN as turned"] = mono_got[1] == mono_want[1]
                    if drum_h is not None:              # 2026-11-20: DRUM's commit (types, 16 reads), TYPE turned (16)
                        k1 = k0 + 1 + 2 * nine
                        types2 = vals[k1] if len(vals) > k1 and isinstance(vals[k1], list) else [None]
                        sixteen = len(drum_slots)
                        drum_got = [[int(str(v or "0"), 16) for v in vals[k1 + 1 + sixteen * i:k1 + 1 + sixteen * (i + 1)]]
                                    for i in (0, 1)]
                        facts["track 1 is DRUM"] = types2[0] == drum_h.TYPE
                        facts["DRUM starts on KICK, at KICK's start (both pages)"] = \
                            [drum_view(j, w) for j, w in enumerate(drum_got[0])] == \
                            [drum_view(j, w) for j, w in enumerate(drum_want[0])]
                        facts["TYPE turned to SNAR: SNARE's start (both pages), TYPE as turned"] = \
                            drum_got[1] == drum_want[1]
                        why_d = (f" drum got={[[hex(g) for g in r] for r in drum_got]}"
                                 f" want={[[hex(w) for w in r] for r in drum_want]} types={types2}")
                    else:
                        why_d = ""
                    good = all(facts.values())
                    why = (f"{facts} got={[hex(g) for g in got]} want={[hex(w) for w in want]} types={types}"
                           f" mono got={[[hex(g) for g in r] for r in mono_got]}"
                           f" want={[[hex(w) for w in r] for r in mono_want]} types={types1}" + why_d)
                return good, ("MACHINE SEL to SOPHIE: its eight controls at its own start (the factory snare); to "
                              "MONOMACHINE: its first engine's; ENGN turned: the new engine's start"
                              + ("; to DRUM: KICK's; TYPE turned: SNARE's start" if drum_h is not None else "")
                              if good else why)
            later("mnmdefaults", "Monomachine start values (ColdFire)", "Monomachine start values (ColdFire)", [o_cmd, sorted(EMU_ENV.items())], o_body)

        # 6p. v0.33: our overlays let go when the page under them goes (docs/research/coldfire/freeze-hunt.md).
        # The sample list opened on track 1 (a SAMP turn), then TRK + [TRIG 2] to track 2, a
        # stock machine: the next UP is not the list's (it closes); then MACHINE SEL in and
        # out (FUNC + SRC, NO), and YES on a SLICE track's page still answers (its menu, or
        # NO SAMPLE ON SAMP)
        if "smp_lst_open" in lay and "smp_held_lo" in lay:
            from dnfw.sampler import machines as SMp    # noqa: PLC0415
            kit = 0x4210D08C
            snd0, snd1 = kit + 52, kit + 52 + 1163
            srec = SMp.RECORDS[SMp.SAMP_REC][0]
            lo_ = lay["smp_lst_open"]
            hs = [f"wait:3,poke:{snd0 + 0xDE:#x}:08,poke:{snd1 + 0xDE:#x}:00,poke:{snd0 + 0x6A:#x}:0200",
                  "wait:4,tap:2,wait:8",
                  f"call:{lay['smp_quant']:#x}:sound0:{srec}:{3 << 8:#x}:{SMp.SAMP_REC}",
                  f"poke:{snd0 + 0x6A:#x}:0300,poke:{lay['smp_overlay_dirty']:#x}:00000001,wait:10,png:h0,mem:{lo_:#x}:4",
                  "press:16,wait:2,press:26,wait:3,release:26,wait:2,release:16,wait:10,mem:0x42432a6c:1",
                  f"up,wait:6,mem:{lo_:#x}:4,png:h1",
                  "press:16,wait:2,press:25,wait:3,release:25,wait:2,release:16,wait:10",
                  f"poke:{snd0 + 0xDE:#x}:0d,poke:{snd0 + 0x6A:#x}:0000,wait:4,tap:2,wait:8",
                  "func-src,wait:20,no,wait:10,png:h2,yes,wait:8,png:h3"]
            hjs = work / "hooks.json"
            h_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", ",".join(hs), "--png-dir", work / "hooks", "--json", hjs]

            def h_body(tdir):
                rc, out = run("hooks let go", h_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and hjs.exists():
                    r = json.loads(hjs.read_text())
                    m = r["memory"]
                    sh = {n: pathlib.Path(r["screens"][n]).read_bytes() for n in ("h2", "h3")}
                    facts = {"the list opens on track 1": int(m[hex(lo_)], 16) == 1,
                             "TRK + [TRIG 2]: track 2": int(m["0x42432a6c"], 16) == 1,
                             "UP there: the list closed, not taking it": int(m[f"{hex(lo_)}@2"], 16) == 0,
                             "after MACHINE SEL in and out, YES on a SLICE page answers": sh["h2"] != sh["h3"]}
                    good = all(facts.values())
                    why = f"{facts} mem={m}"
                return good, ("the sample list lets go when another track is active; YES on a SLICE page "
                              "answers after MACHINE SEL" if good else why)
            later("hooks", "overlays let go (ColdFire)", "overlays let go (ColdFire)", [h_cmd, sorted(EMU_ENV.items())], h_body)

        # 6r. v0.35: MACHINE SEL's columns (flupperich6l, v0.33: with a machine low in our long
        # SRC list chosen, RIGHT showed an empty FLTR column: stock's LEFT / RIGHT keeps the
        # list's top row, and stock's lists never scroll). Track 1 on WaveTone: MACHINE SEL,
        # nine DOWNs to GRID, YES, RIGHT: the FLTR column drawn with MULTI-MODE marked on its
        # first row; LEFT: GRID under the cursor again; RIGHT once more: the same column
        if "colsw" in lay:
            kit = 0x4210D08C
            ty = kit + 52 + 0xDE
            # (2026-11-14, the 1.12 gate: down to GRID's row as stock reads it, not nine rows: 1.11's gate snapshot
            # holds v0.14's MACHINE SEL rows, a 1.12 per-build one this build's (LIST_NEW), GRID further down)
            # (2026-11-14, ours: MACHINE SEL in two columns draws over stock's single column, so its page and the row
            # under its cursor are read from stock's own view; LIVE SELECT, on by default, closes it on YES (its "YES
            # keeps it and closes"), so this step turns LIVE SELECT off first, through set_flag_put as the PERSONALIZE
            # row does, and MACHINE SEL stays up after YES as stock's does: the v0.35 case it tests)
            ms = "msel_draw" in lay
            msr = (f",view:{MSEL_VT:#x}:{MSEL_PAGE}:4,view:{MSEL_VT:#x}:{MSEL_CURSOR}:4,"
                   f"call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}") if ms else ""
            live_off = f"call:{lay['set_flag_put']:#x}:4:1," if "ls_commits" in lay else ""
            rs = (f"wait:3,{live_off}poke:{ty:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20,down-to:12,wait:3,"
                  + f"png:r0,yes,wait:20,right,wait:20,png:r1{msr},left,wait:20,png:r2{msr},right,wait:20,png:r3,types,"
                  # (2026-11-14: 300 M after NO and after SYN's release: stock shows the page's title a while after
                  # a key, then the pattern's name; both pictures are taken once the title has settled)
                  + "no,wait:300,png:v0,press:2,wait:30,png:v1,release:2,wait:300,png:v2")   # v0.35: SYN held (O14)
            rjs = work / "colsw.json"
            r_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                     "--snapshot", snap, "--steps", rs, "--png-dir", work / "colsw", "--json", rjs]

            def r_body(tdir):
                rc, out = run("machine sel columns", r_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and rjs.exists():
                    import numpy as np                     # noqa: PLC0415
                    from PIL import Image                  # noqa: PLC0415
                    r = json.loads(rjs.read_text())

                    def lit(name, y0, y1, x0=76, x1=116):   # the list column, in screen pixels
                        im = np.array(Image.open(r["screens"][name]).convert("L")) > 128
                        k = im.shape[1] // 128
                        return float(im[y0 * k:y1 * k, x0 * k:x1 * k].mean())
                    types = r["memory"].get(next((k_ for k_ in r["memory"] if k_.startswith("types@")), ""), [None])
                    if ms:                                  # MACHINE SEL in two columns: stock's view's own state
                        from dnfw.waverider import msel as _ms   # noqa: PLC0415
                        vals = [int(v, 16) if v else None for k_, v in r["memory"].items() if k_.startswith("0x")]
                        rows_ = [c_["d0"] for c_ in r["direct_calls"] if c_["fn"] == f"{MSEL_ROW_TYPE:#x}"]
                        got = dict(zip(("page r1", "cursor r1", "page r2", "cursor r2"), vals))
                        cols = {"RIGHT: MACHINE SEL still up, the filter page, its first row under the cursor":
                                got.get("page r1") == 1 and got.get("cursor r1") == 0
                                and rows_[:1] == [_ms.filter_rows()[0]],
                                "... and its two columns drawn": lit("r1", 8, 60, 2, 124) > 0.1,
                                "LEFT: the machine page, GRID under the cursor (stock's reader and the drawn rows)":
                                got.get("page r2") == 0 and rows_[1:2] == [12]
                                and _ms.machine_rows()[got.get("cursor r2") or 0] == 12}
                    else:
                        cols = {"RIGHT: the FLTR column's first row marked": lit("r1", 8, 16) > 0.3,
                                "... and its list drawn": lit("r1", 8, 60) > 0.1,
                                "LEFT: the SRC column's bottom row (GRID) marked": lit("r2", 52, 60) > 0.3}
                    facts = {"track 1 is GRID": types[0] == 12, **cols,
                             "RIGHT again: the same FLTR column": pathlib.Path(r["screens"]["r3"]).read_bytes()
                             == pathlib.Path(r["screens"]["r1"]).read_bytes(),
                             # O14: SYN held long on GRID's page shows its values, let go shows its labels
                             "SYN held: the page changes": pathlib.Path(r["screens"]["v1"]).read_bytes()
                             != pathlib.Path(r["screens"]["v0"]).read_bytes(),
                             "SYN let go: the page as before": pathlib.Path(r["screens"]["v2"]).read_bytes()
                             == pathlib.Path(r["screens"]["v0"]).read_bytes()}
                    good = all(facts.values())
                    why = (f"{facts} types={types} mem={ {k_: v for k_, v in r['memory'].items() if k_.startswith('0x')} } "
                           f"calls={r.get('direct_calls')}" if ms else
                           f"{facts} types={types} lit={lit('r1', 8, 16):.3f}/{lit('r1', 8, 60):.3f}/{lit('r2', 52, 60):.3f}")
                return good, ("MACHINE SEL: RIGHT from GRID shows the FLTR column from its top, LEFT returns "
                              "to GRID; SYN held shows the page's values" if good else why)
            later("colsw", "MACHINE SEL columns, SYN held (ColdFire)", "MACHINE SEL columns, SYN held (ColdFire)", [r_cmd, sorted(EMU_ENV.items())], r_body)

        # 6m. MACHINE SEL in two columns (csrc/msel/msel.c; upstream's step, its state read from stock's own view: this
        # series' msel.c keeps none). Track 1 on WaveTone, MACHINE SEL opened. After every key the row stock's own
        # reader (0x4005b162(view)) puts under the cursor is the row drawn selected (the view's cursor +420 into
        # dnfw.waverider.msel's rows, what msel_draw draws): DOWN through every row of the machine page and UP back
        # through all of them (every listed type seen), FUNC + SYN to the filter page (stock's RIGHT: still up, page 1)
        # and DOWN through its rows, FUNC + SYN back (page 0); the selected cell inverted, both columns drawn, each
        # page's dot; YES commits the type drawn selected (stock's commit, unchanged); NO closes it.
        if "msel_draw" in lay:
            from dnfw.waverider import msel as _ms      # noqa: PLC0415
            kit = 0x4210D08C
            ty = kit + 52 + 0xDE
            m_rows, f_rows = _ms.machine_rows(), _ms.filter_rows()
            # 2.0 (csrc/msel/mlamp.c): the lamps on the left, the cursor lamp's entries on the right; FUNC + UP / DOWN
            # the first row of the lamp before / after (stock's own UP / DOWN handed on)
            m_lamps, f_lamps, f2_lamps = _ms.machine_lamps(), _ms.filter_lamps(), _ms.f2_lamps()
            f2_types = [t_ for t_, _, _ in _ms.f2_rows()]
            m_jumps, at_ = [], 0                       # FUNC + DOWN from the first row to past the last lamp, then UP
            for d_ in [1] * len(m_lamps) + [-1] * len(m_lamps):
                at_ = _ms.lamp_jump(m_rows, m_lamps, at_, d_)
                m_jumps.append(at_)
            mreads: list[str] = []
            mcalls: list[str] = []

            def mrd(label, off):                        # OFF in MACHINE SEL's view ("" while it is not up)
                mreads.append(label)
                return f"view:{MSEL_VT:#x}:{off}:4"

            def both(label):                            # the view's cursor, and stock's row under it
                mcalls.append(label)
                return f"{mrd(label, MSEL_CURSOR)},call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}"
            ms = [f"wait:3,poke:{ty:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20,png:m0",
                  mrd("shown open", 0), mrd("page open", MSEL_PAGE), both("open")]
            ms += [f"down,wait:8,{both(f'down {i}')},png:d{i}" for i in range(len(m_rows))]
            ms += ["png:m1"]
            ms += [f"up,wait:8,{both(f'up {i}')}" for i in range(len(m_rows))]
            ms += [f"func-{'down' if k < len(m_lamps) else 'up'},wait:8,{both(f'jump {k}')}" + (",png:j0" if k == 0 else "")
                   for k in range(2 * len(m_lamps))]
            ms += ["func-src,wait:20,png:f0", mrd("shown filters", 0), mrd("page filters", MSEL_PAGE),
                   both("filters")]
            ms += [f"down,wait:8,{both(f'filter down {i}')}" for i in range(len(f_rows))]
            ms += [f"func-up,wait:8,{both('filter jump')}"]
            # 2026-11-25 (the User, "FILTER 2 like filter 1"): FILTER 2 SEL, the third page (msel.c f2s_*): RIGHT on the
            # filters opens it on the track's row (OFF), DOWN through its rows (2026-11-26: 12) to the end, where it stays, RIGHT does
            # nothing, UP, LEFT back to the filters; FUNC + SYN: ours again (the third dot); FUNC + SYN: the machines
            def mm(label, sym):                         # a word of ours
                mreads.append(label)
                return f"mem:{lay[sym]:#x}:4"
            n_f2 = len(_ms.f2_rows())
            ms += ["right,wait:20,png:g0", mm("f2 open", "f2sel_open"), mm("f2 at open", "f2sel_at"),
                   mrd("page f2", MSEL_PAGE)]
            ms += [f"down,wait:8,{mm(f'f2 down {i}', 'f2sel_at')}" + (f",png:g{1 + i // 12}" if i % 12 == 11 else "")
                   for i in range(n_f2)]
            ms += ["right,wait:8", mm("f2 right end open", "f2sel_open"), mm("f2 right end at", "f2sel_at"),
                   "up,wait:8,up,wait:8", mm("f2 up2 at", "f2sel_at"),
                   "func-up,wait:8", mm("f2 jump1", "f2sel_at"), "func-up,wait:8", mm("f2 jump2", "f2sel_at"),
                   "func-up,wait:8", mm("f2 jump3", "f2sel_at"),
                   "left,wait:20,png:g9", mm("f2 left open", "f2sel_open"), mrd("page f2 left", MSEL_PAGE),
                   "func-src,wait:20,png:g8", mm("f2 fsrc open", "f2sel_open"), mrd("page f2 fsrc", MSEL_PAGE)]
            ms += ["func-src,wait:20,png:b0", mrd("shown back", 0), mrd("page back", MSEL_PAGE), both("back"),
                   mm("f2 back open", "f2sel_open")]
            ms += ["down,wait:8", both("pick"), "yes,wait:20,types"]
            # ours: DOWN then YES (LIVE SELECT on: the pending row picked, then YES on the track's own row closes
            # MACHINE SEL through stock); the track's FILTER 2 is the row (f2_tcell's MODL / MODE). (The machine page's
            # YES above closed MACHINE SEL the same way: FUNC + SYN opens it, then twice more to FILTER 2 SEL)
            ms += ["func-src,wait:20,func-src,wait:20,func-src,wait:20,png:h0", mm("f2 yes open", "f2sel_open"),
                   "down,wait:2", mm("f2 yes at", "f2sel_at"), "yes,wait:20", mrd("shown f2 yes", 0),
                   mm("f2 yes after", "f2sel_open"), mm("f2 yes row", "f2_tcell"),
                   "func-src,wait:20"]
            ms += ["no,wait:20", mrd("shown no", 0)]
            mjs = work / "msel.json"
            ms_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(ms), "--png-dir", work / "msel", "--json", mjs]

            def ms_body(tdir):
                rc, out = run("machine sel two columns", ms_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and mjs.exists():
                    import numpy as np                     # noqa: PLC0415
                    from PIL import Image                  # noqa: PLC0415
                    r = json.loads(mjs.read_text())

                    def signed(h):
                        if not h:
                            return None
                        v = int(h, 16)
                        return v - (1 << 32) if v & 0x80000000 else v
                    got = dict(zip(mreads, (signed(v) for k_, v in r["memory"].items() if k_.startswith("0x"))))
                    stock_rows = dict(zip(mcalls, (c["d0"] for c in r["direct_calls"])))
                    filt = {k_ for k_ in mcalls if k_ in ("filters", "filter jump") or k_.startswith("filter down ")}

                    def drawn_of(k_):                       # the row msel_draw draws selected: rows[cursor]
                        rows, at = (f_rows if k_ in filt else m_rows), got.get(k_)
                        return rows[at] if at is not None and 0 <= at < len(rows) else None
                    drawn = {k_: drawn_of(k_) for k_ in mcalls}
                    differ = {k_: (drawn[k_], stock_rows.get(k_)) for k_ in mcalls if drawn[k_] != stock_rows.get(k_)}
                    walked = {drawn[k_] for k_ in mcalls if k_ == "open" or k_.startswith(("down ", "up "))}
                    fwalked = {drawn[k_] for k_ in filt}
                    types = r["memory"].get(next((k_ for k_ in r["memory"] if k_.startswith("types@")), ""), [None])

                    def lit(name, x0, y0, x1, y1):          # screen pixels, y from the top, both ends in
                        im = np.array(Image.open(r["screens"][name]).convert("L")) > 128
                        k = im.shape[1] // 128
                        return float(im[y0 * k:(y1 + 1) * k, x0 * k:(x1 + 1) * k].mean())

                    ex0, ex1 = _ms.ENTRY_X
                    lx0, lx1 = _ms.LAMP_X

                    def selected(name, at):                 # stock's row AT's entry in the right column (mlamp.c)
                        ys = [y_ for i_, y_ in _ms.lamp_screen(m_rows, m_lamps, at or 0)["entries"] if i_ == (at or 0)]
                        return lit(name, ex0, ys[0] - 1, ex0 + 56, ys[0] + 4) if ys else 0.0

                    def lamp_lit(name, at):                 # the cursor's lamp drawn inverted on the left
                        sc = _ms.lamp_screen(m_rows, m_lamps, at or 0)
                        ys = [y_ for l_, y_ in sc["lamps"] if l_ == sc["lit"]]
                        return bool(ys) and lit(name, lx0 + 1, ys[0] - 1, lx1 - 4, ys[0] + 4) > 0.5

                    def f2row(w):                           # f2_tcell's first long: TYPE << 24 | G << 8 -> the
                        if w is None:                       # TYPE's row (2026-11-26: filter 1's list order)
                            return None
                        order = [t_ for t_, _, _ in _ms.f2_rows()]
                        ty_ = (w & 0xFFFFFFFF) >> 24
                        return order.index(ty_) if ty_ in order else None

                    def icons_drawn(name, at):              # every entry drawn holds its icon (or the cursor's bar),
                        sc = _ms.lamp_screen(m_rows, m_lamps, at or 0)   # no row past them drawn
                        y_end = 12 + 8 * len(sc["entries"])
                        return (all(lit(name, ex0 + 1, y_, ex0 + 7, y_ + 4) > 0 for _, y_ in sc["entries"])
                                and (len(sc["entries"]) == MSEL_ROWS or lit(name, ex0, y_end, ex1, 58) == 0))
                    unlit = {f"down {i}": round(selected(f"d{i}", got.get(f"down {i}")), 2) for i in range(len(m_rows))
                             if selected(f"d{i}", got.get(f"down {i}")) <= 0.5}
                    facts = {"MACHINE SEL up, the machine page": got.get("shown open") is not None
                             and got.get("page open") == 0,
                             "every row drawn selected is stock's cursor row": not differ,
                             "the machine page's walk saw every listed type": walked == set(m_rows) - {_ms.DIVIDER},
                             "the selected cell inverted": selected("m0", got.get("open")) > 0.5,
                             "the cursor's lamp inverted in the lamps' column": lamp_lit("m0", got.get("open")),
                             # the cell stock's cursor is on drawn inverted after every DOWN (FLEX and MIDI included:
                             # their dividers are stock's)
                             "every DOWN: the cursor's cell drawn inverted": not unlit,
                             # 2.0: the lamps on the left, the cursor lamp's entries on the right (first and last row)
                             "both columns drawn": all(lit(n_, lx0, 10, lx1, 60) > 0.03 and lit(n_, ex0, 10, ex1, 60) > 0.03
                                                       for n_ in ("m0", "m1")),
                             # 2026-11-20 (the User: "remove the lines --------------"): no divider line drawn
                             "no divider line, every entry its icon": icons_drawn("m0", got.get("open"))
                             and icons_drawn("m1", got.get(f"down {len(m_rows) - 1}")),
                             "FUNC + DOWN / UP: the first row of the next / previous lamp, nothing past the ends":
                             [got.get(f"jump {k}") for k in range(2 * len(m_lamps))] == m_jumps,
                             "... the jumped-to lamp inverted": lamp_lit("j0", got.get("jump 0")),
                             "FUNC + UP on the filters' last row: the first of the lamp before":
                             got.get("filter jump") == _ms.lamp_jump(f_rows, f_lamps, len(f_rows) - 1, -1),
                             "the machine page's dot (three pages: y 50, 55, 60)": lit("m0", 124, 50, 127, 53) > 0.9,
                             "FUNC + SYN: the filter page, still up": got.get("shown filters") is not None
                             and got.get("page filters") == 1,
                             "the filter page's dot": lit("f0", 124, 55, 127, 58) > 0.9,
                             "RIGHT on the filters: FILTER 2 SEL on the track's row (OFF), stock still on its filters":
                             got.get("f2 open") == 1 and got.get("f2 at open") == 0 and got.get("page f2") == 1,
                             "FILTER 2 SEL's dot": lit("g0", 124, 60, 127, 63) > 0.9,
                             "FILTER 2 SEL: DOWN through its rows to the end, where it stays":
                             [got.get(f"f2 down {i}") for i in range(n_f2)] == list(range(1, n_f2)) + [n_f2 - 1],
                             "FILTER 2 SEL: RIGHT at the end does nothing, UP twice": got.get("f2 right end open") == 1
                             and got.get("f2 right end at") == n_f2 - 1 and got.get("f2 up2 at") == n_f2 - 3,
                             "FILTER 2 SEL: FUNC + UP thrice, a lamp each, staying on the first":
                             [got.get(f"f2 jump{k}") for k in (1, 2, 3)]
                             == [_ms.lamp_jump(f2_types, f2_lamps, n_f2 - 3, -1),
                                 _ms.lamp_jump(f2_types, f2_lamps, _ms.lamp_jump(f2_types, f2_lamps, n_f2 - 3, -1), -1),
                                 0],
                             "FILTER 2 SEL: LEFT back to the filters": got.get("f2 left open") == 0
                             and got.get("page f2 left") == 1,
                             "FUNC + SYN on the filters: FILTER 2 SEL": got.get("f2 fsrc open") == 1
                             and got.get("page f2 fsrc") == 1,
                             "FUNC + SYN on FILTER 2 SEL: the machines": got.get("f2 back open") == 0,
                             "FILTER 2 SEL's cells drawn (its first screen, both columns)":
                             lit("g0", 1, 10, 60, 60) > 0.03 and lit("g0", 63, 10, 122, 60) > 0.03,
                             "FILTER 2 SEL: DOWN, YES: the row picked, MACHINE SEL closed through stock's YES":
                             got.get("f2 yes open") == 1 and got.get("shown f2 yes") is None
                             and got.get("f2 yes after") == 0 and got.get("f2 yes at") is not None
                             and f2row(got.get("f2 yes row")) == got.get("f2 yes at"),
                             "the filter page's walk saw every listed filter": fwalked == set(f_rows),
                             "FUNC + SYN again: the machine page": got.get("shown back") is not None
                             and got.get("page back") == 0,
                             "YES commits the type drawn selected": types[0] == drawn["pick"],
                             "NO closes it": got.get("shown no") is None}
                    good = all(facts.values())
                    why = (f"{ {k_: v for k_, v in facts.items() if not v} } differ={differ} unlit={unlit} got={got} "
                           f"types={types}")
                return good, (f"MACHINE SEL in two columns (and FILTER 2 SEL): {len(m_rows)} machine rows (dividers "
                              f"taking no cell), {len(f_rows)} filter rows and {n_f2} FILTER 2 rows, "
                              "the row drawn selected stock's cursor row after every key; FUNC + SYN cycles the "
                              "three pages; YES commits the row drawn selected; NO closes it" if good else why)
            later("msel", "MACHINE SEL in two columns (ColdFire)", "MACHINE SEL in two columns (ColdFire)",
                  [ms_cmd, sorted(EMU_ENV.items())], ms_body)

        # 6m1. INSERT SEL (2026-11-20, the User: "same code/ui as filter and synth engine"; csrc/msel/msel.c isel_*, the
        # FX icons' one table dnfw.waverider.msel FX_ICONS). Track 1, FX twice: INSERT 1, its M.SEL box with OFF's icon.
        # A pushed: INSERT SEL up on OFF's row, every cell of the screen drawn with its icon (the cursor's inverted);
        # DOWN through the rows to screen 2 and to the end, where it stays; UP back to FDN8; YES: FDN8 picked, closed,
        # M.SEL's box with FDN8's icon. FUNC + turn A opens it again on FDN8's row; RIGHT: nothing (2026-11-28: INSERT 2
        # gone, fx1-swap); LEFT likewise; DOWN twice, a rest, NO: closed, slot 1 FDN8 again (LIVE SELECT's revert, or
        # nothing picked when it is off). 2026-11-27 (the User: "if I navigate to another page and did not press YES, it
        # should revert"): A pushed again, DOWN, a rest (LIVE SELECT picks the row's type), a [TRIG] key (it stays, the
        # pick kept), then the AMP page key: closed, slot 1 FDN8 again, one revert
        if "isel_open" in lay:
            from dnfw.inserts import design as _isd
            from dnfw.waverider import msel as _ms      # noqa: PLC0415
            # (2.0 stage 3 item 3) the snapshot's +Drive has no lamp: an insert genie (RECT) is not listed. (2.0 stage 4)
            # The moved voice inserts' presence descriptions are put in first (as lamps.c takes the wishes lamp's), so
            # the list keeps its two screens; RECT, FLNG and FILT (design.GDESC) stay out
            from dnfw.waverider import lampdesc as _lds
            _present = [y for y in _isd.GENIE if y not in _isd.GDESC]
            _descs = b"".join(_lds.pack(_lds.PRESENCE[y]) for y in _present)
            lamp_pk = ([f"poke:{lay['smp_lamps_desc']:#x}:{_descs.hex()}", f"poke:{lay['smp_lamps_ndesc']:#x}:{len(_present):08x}"]
                       if _present else [])
            irows = [y for y in _ms.fx_rows() if y not in _isd.GENIE or y in _present]
            m_icons = _ms.machine_icons()               # (in the setup: it imports dnfw.msicons, a late import fails)
            ireads: list[str] = []

            def ird(label, sym, n=4):
                ireads.append(label)
                return f"mem:{lay[sym]:#x}:{n}"

            def st(label):                              # INSERT SEL up, its row, its slot; the page's slot; the types
                return [ird(f"{label} open", "isel_open"), ird(f"{label} at", "isel_at"),
                        ird(f"{label} slot", "isel_slot"), ird(f"{label} up", "ins_up"), ird(f"{label} sel", "ins_sel", 2)]
            n_end = len(irows) - 1
            kit = 0x4210D08C                            # (the snapshot's kit, as the msel step's)
            # (each page's name slides in first: the icon comes once it is in, 20 M and more here)
            iss = ["wait:3", *lamp_pk, "tap:2", "wait:30", "png:t_syn", f"mem:{kit + 52 + 0xDE:#x}:2", "tap:3", "wait:30",
                   "png:t_flt", "tap:4", "wait:30", "png:t_amp",
                   "tap:5", "wait:10", "tap:5", "wait:30", "png:page_off", *st("page"),
                   "tap:41", "wait:12", "png:i_open", *st("open")]
            iss += ["down", "wait:6"] * 3 + [*st("down3")]
            iss += ["down", "wait:6"] * 9 + ["wait:6", "png:i_s2", *st("down12")]
            iss += ["down", "wait:6"] * (n_end - 12 + 1) + [*st("end")]   # (one past the last row: it stays)
            iss += ["up", "wait:6"] * (n_end - 3) + [*st("up")]
            iss += ["yes", "wait:30", "png:page_fdn8", *st("yes")]
            iss += ["press:17", "spin:0:1", "wait:6", "release:17", "wait:12", "png:i_func", *st("func")]
            iss += ["right", "wait:12", "png:i_right", *st("right"), "left", "wait:12", *st("left")]
            iss += ["down", "wait:6", "down", "wait:150", *st("rest"), "no", "wait:12", *st("no")]
            iss += [ird("pg reverts no", "ls_reverts"), "tap:41", "wait:12", *st("pg open"), "down", "wait:6", "wait:150",
                    *st("pg rest"), "tap:25", "wait:12", *st("pg trig"), "tap:4", "wait:30", *st("pg left"),
                    ird("pg reverts", "ls_reverts")]
            ijs = work / "insel.json"
            is_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(iss), "--png-dir", work / "insel", "--json", ijs,
                      "--cost", f"{lay['ins_title_icon']:#x}"]

            def is_body(tdir):
                rc, out = run("insert sel", is_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and ijs.exists():
                    import numpy as np                     # noqa: PLC0415
                    from PIL import Image                  # noqa: PLC0415
                    r = json.loads(ijs.read_text())
                    vals = [v for k_, v in r["memory"].items() if k_.startswith("0x")]
                    snd = vals[0] if vals else "0000"                   # track 1's machine and filter
                    mach, flt = int(snd[0:2], 16), int(snd[2:4], 16)
                    got = dict(zip(ireads, vals[1:]))
                    costs = r.get("cost", {}).get(f"{lay['ins_title_icon']:#010x}", [])

                    def num(label):
                        v = got.get(label)
                        return int(v, 16) if v else None

                    def sel(label):                         # slot 1's and slot 2's types on track 1
                        v = got.get(f"{label} sel") or ""
                        return (int(v[0:2], 16), int(v[2:4], 16)) if len(v) >= 4 else None

                    def screen(name):
                        im = np.array(Image.open(r["screens"][name]).convert("L")) > 128
                        k = im.shape[1] // 128
                        return im[k // 2::k, k // 2::k]

                    def icon_at(name, x, y, t, lit, table=None):   # the icon of type T at (x, y) from the top
                        s = screen(name)
                        return all(bool(s[y + r_, x + i]) == (lit if ch == "#" else not lit)
                                   for r_, row in enumerate((table or _ms.FX_ICONS)[t]) for i, ch in enumerate(row))

                    def bar_icon(name, rows):                # the title bar's icon: x 119, row 2, unlit on lit
                        s = screen(name)
                        return all(bool(s[2 + r_, 119 + i]) == (ch != "#") for r_, row in enumerate(rows)
                                   for i, ch in enumerate(row)) and all(s[1, 118:127]) and all(s[7, 118:127])

                    def cells(name, at):                     # 2.0 (mlamp.c): the cursor lamp's entries on the right,
                        sc = _ms.lamp_screen(irows, _ms.fx_lamps(), at)   # each its type's icon (the cursor's inverted)
                        return bool(sc["entries"]) and all(icon_at(name, _ms.ENTRY_X[0] + 1, y_, irows[i_], i_ != at)
                                                           for i_, y_ in sc["entries"])
                    fdn8, off = 7, 0
                    facts = {"the title bar: the SYN page's name with the machine's icon":
                             mach in m_icons and bar_icon("t_syn", m_icons[mach]),
                             "the title bar: the FLTR page's name with the filter's icon":
                             flt in _ms.FILTER_ICONS and bar_icon("t_flt", _ms.FILTER_ICONS[flt]),
                             "the title bar: AMP's name, no icon": not bar_icon("t_amp", m_icons.get(mach, ["#"] * 5)),
                             "the title bar: INSERT 1's name with its insert's icon": bar_icon("page_off", _ms.FX_ICONS[0]),
                             # (2026-11-20, the User is tight on CPU) a draw with no page name up: a few
                             # instructions; one with the icon: the page's view found, nine column words; the
                             # first draw of another item makes its columns once (measured 38, 233..276, 759..864)
                             "the title bar's icon: at most 60 instructions a draw without it, 1,000 with it":
                             bool(costs) and min(costs) <= 60 and max(costs) <= 1000,
"FX twice: INSERT 1, M.SEL's box with OFF's icon": num("page up") == 1
                             and num("page open") == 0 and icon_at("page_off", 30, 16, off, True),
                             "A pushed: INSERT SEL up, on OFF's row, INSERT 1": num("open open") == 1
                             and num("open at") == 0 and num("open slot") == 0,
                             "OFF's lamp: its entry with its icon (inverted)": cells("i_open", 0),
                             "DOWN x3: FDN8's row": num("down3 at") == 3,
                             "DOWN to row 12: its lamp's screen, each entry its icon": num("down12 at") == 12
                             and cells("i_s2", 12),
                             "the end: DOWN stays": num("end at") == n_end,
                             "UP back to FDN8": num("up at") == 3,
                             "YES: FDN8 picked, closed, M.SEL's box with FDN8's icon": num("yes open") == 0
                             and (sel("yes") or (None,))[0] == fdn8 and num("yes up") == 1
                             and icon_at("page_fdn8", 30, 16, fdn8, True),
                             "FUNC + turn A: up again on FDN8's row": num("func open") == 1 and num("func at") == 3,
                             "RIGHT: nothing (2026-11-28: INSERT 2 gone), INSERT 1 on FDN8": num("right slot") == 0
                             and num("right up") == 1 and num("right at") == 3 and num("right open") == 1,
                             "LEFT: INSERT 1 again, on FDN8": num("left slot") == 0 and num("left up") == 1
                             and num("left at") == 3,
                             "NO: closed, slot 1 FDN8 as when it opened": num("no open") == 0
                             and (sel("no") or (None,))[0] == fdn8 and num("rest at") == 5,
                             "again, DOWN, rested: the next type picked; a [TRIG] key: it stays, the pick kept":
                             num("pg open open") == 1 and num("pg open at") == 3
                             and (sel("pg rest") or (None,))[0] == irows[4] and num("pg trig open") == 1
                             and (sel("pg trig") or (None,))[0] == irows[4],
                             "left by a page key (AMP) without YES: closed, slot 1 FDN8 again, one revert":
                             num("pg left open") == 0 and (sel("pg left") or (None,))[0] == fdn8
                             and num("pg reverts") is not None and num("pg reverts") == (num("pg reverts no") or 0) + 1}
                    good = all(facts.values())
                    why = f"{ {k_: v for k_, v in facts.items() if not v} } got={got} costs={sorted(set(costs))}"
                return good, (f"INSERT SEL on MACHINE SEL's page: {len(irows)} types with their icons over two "
                              "screens, UP/DOWN stop at the ends, LEFT/RIGHT the slots, YES picks, NO and a page key "
                              "put back; "
                              "M.SEL's box shows the type's icon; the title bar's icon on SYN, FLTR, INSERT "
                              f"({len(costs)} draws, {min(costs)}..{max(costs)} instructions each)" if good else why)
            later("insel", "INSERT SEL, the FX icons in M.SEL's box and the title bar (ColdFire)",
                  "INSERT SEL, the FX icons in M.SEL's box and the title bar (ColdFire)", [is_cmd, sorted(EMU_ENV.items())], is_body)

        # 6m2. LIVE SELECT (csrc/msel/msel.c, live.c; docs/design/ui/live-select.md; upstream's step, MACHINE SEL's view found by
        # its class): track 1 on WaveTone, MACHINE SEL opened, the setting on (the default). DOWN moves the cursor:
        # before it has rested nothing is committed (the tick read around it); the tick moved on past the rest: the
        # cursor's machine is on the track; NO puts WaveTone back and the whole sound byte for byte as it was at the
        # opening, and closes. Reopened, DOWN, rested, YES: the cursor's machine kept, closed, nothing reverted. The
        # setting turned off through set_flag_put (what the PERSONALIZE row calls): a resting cursor commits nothing
        # and NO reverts nothing (stock's MACHINE SEL).
        # 2026-11-27 (the User: "if I navigate to another page and did not press YES, it should revert"): a list left
        # by a page key (AMP) after a rested preview puts back what NO puts back: the machine page (a [TRIG] key before
        # it only covers it: nothing reverted), the filter page (FILTER 2 SEL opened over it and closed again first: a
        # cover too), FILTER 2 SEL, the FLT2 list (another knob); a YES (it closes) is the new baseline: reopened, a
        # rested preview, the page key: the YES'd machine back, not the one before it. Off: a YES (stock's: it commits)
        # then the page key keeps it, nothing reverted.
        if "ls_commits" in lay:
            kit = 0x4210D08C
            snd0 = kit + 52
            ty = snd0 + 0xDE
            tick = 0x466768B0                            # the panel task's tick (msel.c TICK, read modulo 4096)
            rest, sound_len, live_off = (250 * 120 + 500) // 1000, 1163, 4   # msel.c REST (30: REST_MS, TICK_HZ 120), SOUND_LEN; live.c SET_LIVE_OFF
            lreads: list[str] = []
            lcalls: list[str] = []

            def lrd(label, va, n=4):
                lreads.append(label)
                return f"mem:{va:#x}:{n}"

            def lshown(label):                           # MACHINE SEL's view's class word ("" while it is not up)
                lreads.append(label)
                return f"view:{MSEL_VT:#x}:0:4"

            def lcall(label, text):
                lcalls.append(label)
                return text

            def cursor(label):                           # stock's own type under the cursor
                return lcall(label, f"call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}")
            later_rest = f"addl:{tick:#x}:{rest + 50},wait:10"
            ls_ = [f"wait:3,poke:{ty:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20",
                   lrd("open sound", snd0, sound_len), lrd("commits open", lay["ls_commits"]),
                   lrd("tick before", tick)]
            ls_ += ["down,wait:8", lrd("tick after", tick), lrd("commits unrested", lay["ls_commits"])]
            ls_ += [later_rest, lrd("commits rested", lay["ls_commits"]), cursor("cursor rested"), "types",
                    lrd("previewed sound", snd0, sound_len)]
            ls_ += ["no,wait:20", "types", lrd("sound after no", snd0, sound_len), lrd("reverts no", lay["ls_reverts"]),
                    lshown("shown no")]
            ls_ += ["func-src,wait:20,down,wait:8", later_rest, cursor("cursor yes"), "yes,wait:20", "types",
                    lshown("shown yes"), lrd("reverts yes", lay["ls_reverts"]), lrd("commits yes", lay["ls_commits"])]
            # 2026-11-25 (the User, "FILTER 2 like filter 1"): FILTER 2 SEL (MACHINE SEL's third page) and the FLT2 list
            # (FUNC + turn G on FILTER 2's pages) under LIVE SELECT: a rested cursor picks; NO restores the track's FILTER
            # 2 field as it was at the opening, absent (A) or present (B); YES keeps the pick. Track 1's FILTER 2 read as
            # f2_tcell's first long (MODL << 24 | MODE << 8), its field's length by wish_get (max 0: nothing written)
            f2w = lambda label: lrd(label, lay["f2_tcell"])          # noqa: E731
            f2n = lambda label: lcall(label, f"call:{lay['wish_get']:#x}:sound0:21:0:0")   # noqa: E731
            to_f2 = "func-src,wait:20,func-src,wait:20,func-src,wait:20"
            ls_ += [to_f2, lshown("f2a shown"), f2w("f2a open"), f2n("f2a len open"), "down,wait:8",
                    f2w("f2a unrested"), later_rest, f2w("f2a rested"), lrd("f2a sound rested", snd0, sound_len),
                    "no,wait:20", f2w("f2a after no"), f2n("f2a len no"), lshown("f2a shown no"),
                    lrd("f2a sound no", snd0, sound_len)]
            ls_ += [to_f2, "down,wait:8,down,wait:8", later_rest, "yes,wait:20", f2w("f2b yes"), f2n("f2b len yes"),
                    lshown("f2b shown yes"),
                    to_f2, "down,wait:8", later_rest, f2w("f2b rested"), "no,wait:20", f2w("f2b after no"),
                    f2n("f2b len no")]
            ls_ += ["tap:3,wait:8,tap:3,wait:8,tap:3,wait:20", lrd("f2c up", lay["f2_up"]), "press:17", "spin:6:1",
                    "spin:6:9", "spin:6:6", later_rest, f2w("f2c rested"), "tap:12,wait:10", "release:17,wait:10",
                    f2w("f2c after no"), f2n("f2c len no"), "tap:2,wait:10", lrd("commits f2end", lay["ls_commits"]),
                    lrd("reverts f2end", lay["ls_reverts"])]
            snd2 = lambda label: lrd(label, ty, 2)          # noqa: E731   track 1's machine and filter bytes
            page_key = "tap:4,wait:20"                       # AMP: another page, no YES
            ls_ += ["tap:2,wait:10,func-src,wait:20", snd2("pa open"), lrd("pa open sound", snd0, sound_len),
                    "down,wait:8", later_rest, snd2("pa rested"), "tap:25,wait:10", lshown("pa trig shown"),
                    snd2("pa trig"), lrd("pa trig reverts", lay["ls_reverts"]), page_key, lshown("pa shown"),
                    snd2("pa after"), lrd("pa after sound", snd0, sound_len), lrd("pa reverts", lay["ls_reverts"])]
            ls_ += ["tap:2,wait:10,func-src,wait:20,func-src,wait:20", snd2("pb open"),
                    lrd("pb open sound", snd0, sound_len), "down,wait:8", later_rest, snd2("pb rested"),
                    "right,wait:10", lshown("pb f2 shown"), "left,wait:10", snd2("pb covered"),
                    lrd("pb covered reverts", lay["ls_reverts"]), page_key, lshown("pb shown"), snd2("pb after"),
                    lrd("pb after sound", snd0, sound_len), lrd("pb reverts", lay["ls_reverts"])]
            ls_ += ["tap:2,wait:10", to_f2, f2w("pc open"), f2n("pc len open"), lrd("pc open sound", snd0, sound_len),
                    "down,wait:8", later_rest, f2w("pc rested"), page_key, lshown("pc shown"), f2w("pc after"),
                    f2n("pc len after"), lrd("pc after sound", snd0, sound_len), lrd("pc reverts", lay["ls_reverts"])]
            # (2.0 M3, the User: MIDI is DN2's fifth row, right after SWARMER: the YES here goes UP, to WAVETONE, so
            # the track never lands on MIDI, whose track has no FLTR pages for the FLT2 list below)
            ls_ += ["tap:2,wait:10,func-src,wait:20", snd2("pd open"), "up,wait:8", "yes,wait:20",
                    lshown("pd shown yes"), snd2("pd yes"), lrd("pd yes sound", snd0, sound_len),
                    lrd("pd yes reverts", lay["ls_reverts"]), "func-src,wait:20,down,wait:8", later_rest,
                    snd2("pd rested"), page_key, lshown("pd shown"), snd2("pd after"),
                    lrd("pd after sound", snd0, sound_len), lrd("pd reverts", lay["ls_reverts"])]
            ls_ += ["tap:3,wait:8,tap:3,wait:8,tap:3,wait:20", lrd("pe up", lay["f2_up"]), f2w("pe open"),
                    "press:17", "spin:6:1", "spin:6:9", "spin:6:6", later_rest, f2w("pe rested"), "spin:0:1", "release:17,wait:10",
                    f2w("pe after"), lrd("pe reverts", lay["ls_reverts"]), "tap:2,wait:10", snd2("pre off"),
                    lrd("commits preoff", lay["ls_commits"]), lrd("reverts preoff", lay["ls_reverts"])]
            ls_ += [lcall("off", f"call:{lay['set_flag_put']:#x}:{live_off}:1"), lrd("bits off", lay["set_bits"]),
                    "func-src,wait:20,down,wait:8", later_rest, "types", lrd("commits off", lay["ls_commits"]),
                    "no,wait:20", "types", lrd("reverts off", lay["ls_reverts"])]
            ls_ += ["func-src,wait:20,down,wait:8,yes,wait:20", snd2("off yes"), page_key, snd2("off after"),
                    lrd("off after reverts", lay["ls_reverts"])]
            ljs = work / "livesel.json"
            ls_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(ls_), "--png-dir", work / "livesel", "--json", ljs]

            def ls_body(tdir):
                rc, out = run("live select", ls_cmd, logs, env=EMU_ENV, trace=tdir)
                why, good = out[-800:], False
                if rc == 0 and ljs.exists():
                    r = json.loads(ljs.read_text())
                    got = dict(zip(lreads, (v for k_, v in r["memory"].items() if k_.startswith("0x"))))
                    num = {k_: int(v, 16) for k_, v in got.items() if 0 < len(v) <= 8}
                    calls = dict(zip(lcalls, (c["d0"] for c in r["direct_calls"])))
                    types = [v for k_, v in r["memory"].items() if k_.startswith("types@")]
                    t1 = [t[0] for t in types] + [None] * 5   # track 1: rested, NO, YES, off rested, off NO

                    def row(w):                                 # f2_tcell's first long (TYPE << 24 | G << 8) ->
                        if w is None:                           # FILTER 2 SEL's row (2026-11-26: the TYPE's place in
                            return None                         # filter 1's list order)
                        from dnfw.waverider import msel as _msl  # noqa: PLC0415
                        order = [t_ for t_, _, _ in _msl.f2_rows()]
                        return order.index(w >> 24 & 0xFF) if (w >> 24 & 0xFF) in order else None
                    waited = (num.get("tick after", 0) - num.get("tick before", 0)) & 0xFFF
                    c0 = num.get("commits open")

                    def mach(label):                            # track 1's machine (and filter) bytes, "mmff"
                        v = got.get(label) or ""
                        return (int(v[0:2], 16), int(v[2:4], 16)) if len(v) == 4 else (None, None)

                    def more(label, base, n=1):                 # the reverts counter N past BASE's
                        return num.get(label) is not None and num.get(label) == (num.get(base) or 0) + n
                    left = {"machine page: rested, a [TRIG] key only covers it (up, the preview kept, nothing reverted)":
                            mach("pa rested")[0] != mach("pa open")[0] and got.get("pa trig shown") != ""
                            and mach("pa trig") == mach("pa rested") and num.get("pa trig reverts") == num.get("reverts f2end"),
                            "machine page left by a page key: the machine back, the sound byte for byte, one revert":
                            got.get("pa shown") == "" and mach("pa after") == mach("pa open")
                            and got.get("pa after sound") == got.get("pa open sound") and more("pa reverts", "pa trig reverts"),
                            "filter page: FILTER 2 SEL over it and back only covers it (the preview kept, nothing reverted)":
                            mach("pb rested")[1] != mach("pb open")[1] and got.get("pb f2 shown") != ""
                            and mach("pb covered") == mach("pb rested") and num.get("pb covered reverts") == num.get("pa reverts"),
                            "filter page left by a page key: the filter back, the sound byte for byte, one revert":
                            got.get("pb shown") == "" and mach("pb after") == mach("pb open")
                            and got.get("pb after sound") == got.get("pb open sound") and more("pb reverts", "pa reverts"),
                            "FILTER 2 SEL left by a page key: FILTER 2 as it was (its field), the sound, one revert":
                            row(num.get("pc rested")) != row(num.get("pc open")) and got.get("pc shown") == ""
                            and row(num.get("pc after")) == row(num.get("pc open"))
                            and calls.get("pc len after") == calls.get("pc len open")
                            and got.get("pc after sound") == got.get("pc open sound") and more("pc reverts", "pb reverts"),
                            "YES (closed) is the new baseline: reopened, rested, a page key: the YES'd machine back":
                            got.get("pd shown yes") == "" and mach("pd yes")[0] != mach("pd open")[0]
                            and num.get("pd yes reverts") == num.get("pc reverts")
                            and mach("pd rested")[0] not in (mach("pd yes")[0], None) and got.get("pd shown") == ""
                            and mach("pd after") == mach("pd yes") and got.get("pd after sound") == got.get("pd yes sound")
                            and more("pd reverts", "pd yes reverts"),
                            "FLT2 list closed by another knob: FILTER 2 as it was, one revert":
                            num.get("pe up") == 3 and row(num.get("pe rested")) != row(num.get("pe open"))
                            and row(num.get("pe after")) == row(num.get("pe open")) and more("pe reverts", "pd reverts"),
                            "off: YES then a page key: the YES'd machine kept, nothing reverted":
                            mach("off yes")[0] not in (mach("pre off")[0], None) and mach("off after") == mach("off yes")
                            and num.get("off after reverts") == num.get("reverts off")}
                    facts = {f"the cursor moved, not rested ({waited} ticks < {rest}): nothing committed":
                             waited < rest and num.get("commits unrested") == c0,
                             "rested: the cursor's machine on the track, one commit":
                             t1[0] == calls.get("cursor rested") and t1[0] != 1
                             and num.get("commits rested") == (c0 or 0) + 1,
                             "the preview changed the sound": got.get("previewed sound") != got.get("open sound"),
                             "NO: WaveTone back": t1[1] == 1,
                             "NO: the whole sound as it was at the opening, byte for byte":
                             got.get("sound after no") == got.get("open sound"),
                             "NO: one revert, MACHINE SEL closed": num.get("reverts no") == 1
                             and got.get("shown no") == "",
                             "YES: the cursor's machine kept, closed, nothing reverted":
                             t1[2] == calls.get("cursor yes") and t1[2] != 1 and got.get("shown yes") == ""
                             and num.get("reverts yes") == 1,
                             "off: the sector's flag set": bool(num.get("bits off", 0) & live_off),
                             "off: a resting cursor commits nothing": t1[3] == mach("pre off")[0]
                             and num.get("commits off") == num.get("commits preoff"),
                             "off: NO reverts nothing": t1[4] == mach("pre off")[0]
                             and num.get("reverts off") == num.get("reverts preoff"),
                             "FILTER 2 SEL (no field): a moved cursor picks nothing until it rests, then its row":
                             got.get("f2a shown") != "" and row(num.get("f2a unrested")) == 0
                             and row(num.get("f2a rested")) == 1 and calls.get("f2a len open") == -1,
                             "FILTER 2 SEL: NO: no field again, the sound as before the pick, closed":
                             row(num.get("f2a after no")) == 0 and calls.get("f2a len no") == -1
                             and got.get("f2a shown no") == ""
                             and got.get("f2a sound no") == got.get("f2a sound rested"),
                             "FILTER 2 SEL: YES keeps the pick (its 16-byte field), closed":
                             row(num.get("f2b yes")) == 2 and calls.get("f2b len yes") == 20
                             and got.get("f2b shown yes") == "",
                             "FILTER 2 SEL (a field): rested, then NO: the field as it was (16 bytes, row 2)":
                             row(num.get("f2b rested")) == 3 and row(num.get("f2b after no")) == 2
                             and calls.get("f2b len no") == 20,
                             "FLT2 (FUNC + turn G on FLTR 3/4): rested picks, NO puts it back":
                             num.get("f2c up") == 3 and row(num.get("f2c rested")) == 3
                             and row(num.get("f2c after no")) == 2 and calls.get("f2c len no") == 20, **left}
                    good = all(facts.values())
                    differ = (sum(x != y for x, y in zip(bytes.fromhex(got.get("sound after no", "")),
                                                         bytes.fromhex(got.get("open sound", ""))))
                              if "sound after no" in got and "open sound" in got else None)
                    why = (f"{ {k_: v for k_, v in facts.items() if not v} } types={t1[:5]} calls={calls} "
                           f"num={num} sound bytes differing after NO={differ}")
                return good, ("LIVE SELECT: a moved cursor commits only once rested; NO puts the machine and the "
                              "whole sound back byte for byte; YES keeps the previewed machine; left by a page key "
                              "(machine, filter, FILTER 2 SEL, FLT2) the list goes back to its opening or its last "
                              "YES, a [TRIG] key or FILTER 2 SEL over it only cover it; off, MACHINE SEL "
                              "is stock's" if good else why)
            later("livesel", "LIVE SELECT (ColdFire)", "LIVE SELECT (ColdFire)", [ls_cmd, sorted(EMU_ENV.items())], ls_body)

        # 2026-11-20 (the User): AMP ON/OFF for the drum machines (csrc/msel/ampsw.c, docs/design/ui/live-select.md "AMP ON/OFF"):
        # scripts/emu_amp_switch.py from the build's snapshot: picks never touch AMP or VOL, the DSP's mask bit exactly
        # on a drum with AMP OFF (PLAITS by MODL), H on stock's AMP page (drawn, turned, pushed) and VOL as stock on
        # WaveTone, stock's SAVE / LOAD carrying the field. Keyed on smp_machine_commit (main's too), so a build
        # without the code runs it and fails
        if "smp_machine_commit" in lay:
            da_js = work / "drumamp.json"
            da_cmd = [a.venv, "-u", "scripts/emu_amp_switch.py", "--build", a.build, "--snapshot", snap, "--json", da_js]

            def da_body(tdir):
                rc, out = run("AMP ON-OFF", da_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:]
                return True, last[:800]
            later("drumamp", "AMP ON/OFF on the drum machines: H on the AMP page, the field, the DSP's mask (ColdFire)",
                  "AMP ON/OFF on the drum machines (ColdFire)", [da_cmd, sorted(EMU_ENV.items())], da_body)

        # 2026-12-04 (the User: "some filters are SUPER quiet. basically all our filters"): an A2 filter machine picked
        # from another filter type gets FRQ2 127, RES2 0, MOD2 LP12 (csrc/msel/msel.c flt_commit; Multi-Mode's SUS REL DLY
        # 0 64 0 left filter 2 a 30 Hz low-pass): scripts/emu_a2f_defaults.py from the build's snapshot, LIVE SELECT's pick
        # and stock's YES, A2 to A2 and back to MULTI-MODE keeping the sound's. Its level: the SHARC runner's a2f step.
        # Keyed on flt_commit, so a build without it skips it
        if "flt_commit" in lay:
            ad_js = work / "a2fdef.json"
            ad_cmd = [a.venv, "-u", "scripts/emu_a2f_defaults.py", "--build", bdir, "--snapshot", snap, "--json", ad_js]

            def ad_body(tdir):
                rc, out = run("A2 filter defaults", ad_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:]
                return True, last[:800]
            later("a2fdef", "an A2 filter machine picked from another type: its filter 2 transparent (ColdFire)",
                  "A2 filter machine selection defaults (ColdFire)", [ad_cmd, sorted(EMU_ENV.items())], ad_body)

        # 2026-11-28 (the User, fx1-swap): FX 1/3's swaps (csrc/fxswap/fxs.c, docs/design/effects/inserts.md "FX 1/3's
        # swaps"): scripts/emu_fx1_swap.py from the build's snapshot: a short push is the routes popup's, a long one (0.5 s)
        # the list; picks into the sound's field WT_FX1, the labels, the frame holding stock's cell at 0 (a negative control
        # on an all-stock track), SAVE / LOAD. Keyed on fxs_poll, so a build without the code skips it
        if "fxs_poll" in lay:
            fx_js = work / "fx1swap.json"
            fx_cmd = [a.venv, "-u", "scripts/emu_fx1_swap.py", "--build", a.build, "--snapshot", snap, "--json", fx_js]

            def fx_body(tdir):
                rc, out = run("fx1swap", fx_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:]
                return True, last[:800]
            later("fx1swap", "FX 1/3's swaps of BR, OVER, SRR: the long push's list, the field, labels, stock held at 0 (ColdFire)",
                  "FX 1/3's swaps (ColdFire)", [fx_cmd, sorted(EMU_ENV.items())], fx_body)

        # 2026-11-30 (the User: "list items: can you make them all 2 columns ... and can you use the same speed as is used
        # by the main setting stock menu (setting button) when turning level/data encoder"): scripts/emu_lists.py from the
        # build's snapshot: the WAVE list popup in MACHINE SEL's grid (title bar, the lit cell, both columns, the
        # scrollbar), its knob and LEVEL/DATA at stock's SETTINGS rate (csrc/knobs/knob.h), MACHINE SEL's stock LEVEL
        # (the reference), FILTER 2 SEL's and INSERT SEL's LEVEL/DATA. Keyed on msel_grid, so a build without it skips it
        if "msel_grid" in json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text()).get("c_text_symbols", {}):
            li_js = work / "lists.json"
            li_cmd = [a.venv, "-u", "scripts/emu_lists.py", "--build", a.build, "--snapshot", snap, "--json", li_js]

            def li_body(tdir):
                rc, out = run("lists", li_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:]
                return True, last[:800]
            later("lists", "lists of items in two columns at stock's SETTINGS rate: the list popup's grid, its knob and "
                  "LEVEL/DATA, MACHINE SEL, FILTER 2 SEL, INSERT SEL (ColdFire)", "lists of items (ColdFire)",
                  [li_cmd, sorted(EMU_ENV.items())], li_body)

        # 2026-12-01 (the User: "FILTER page: the page dots on the right are broken, two lit at once"): scripts/emu_pagedots.py
        # from the build's snapshot: every page of TRIG, SYN, FLTR, AMP, FX and MOD, its dots' column whole dots 7 rows
        # apart, one lit and the page's (FLTR's four: stock's two dots stayed under FILTER 2's); the overview's star on the
        # keys whose hold shows one (csrc/waverider/dots.c), none on TRIG. Keyed on f2_up
        if "f2_up" in lay:
            pd_js = work / "pagedots.json"
            pd_cmd = [a.venv, "-u", "scripts/emu_pagedots.py", "--build", a.build, "--snapshot", snap, "--json", pd_js]

            def pd_body(tdir):
                rc, out = run("pagedots", pd_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:]
                return True, last[:800]
            later("pagedots", "the page dots: one lit, the page's, on every page of TRIG SYN FLTR AMP FX MOD; the overview's star (ColdFire)",
                  "the page dots (ColdFire)", [pd_cmd, sorted(EMU_ENV.items())], pd_body)

        # 2026-11-22 (the User): FILTER 2's pages (csrc/filter2/f2.c, f2_page.c, docs/design/effects/filter2.md): scripts/emu_f2_page.py
        # from the build's snapshot: [FLTR] and the arrows through FLTR 1/4 .. 4/4 (stock's sub-page word +0x90 stays 1
        # under ours), every knob into the sound's field, B pushed SER / PAR, the FLT2 list, NO / TRIG, the words for the
        # DSP (MAGIC 'F4', 4 a slot), the old 10- and 16-byte fields converted (2026-11-26, the User's rules), and each of
        # filter 1's types: FLTR 3/4 and 4/4 pixel for pixel stock's FLTR 1/4 and 2/4 with the same values (but 4/4's B
        # and C, FILTER 2's MIX and DRIV). Keyed on f2_pop, so a build with the code runs it
        if "f2_pop" in lay:
            fp_js = work / "f2page.json"
            fp_cmd = [a.venv, "-u", "scripts/emu_f2_page.py", "--build", a.build, "--snapshot", snap, "--json", fp_js]

            def fp_body(tdir):
                rc, out = run("FILTER 2 page", fp_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "FILTER 2 OK" in out
                return good, ("FILTER 2's pages: the keys, the knobs into the field, B's SER / PAR, the DSP's words, old "
                              "fields converted, filter 1's pages pixel for pixel for each type" if good else "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:])
            later("f2page", "FILTER 2's pages FLTR 3/4 and 4/4: filter 1's pages for its type, pixel for pixel; their keys, knobs, SER / PAR, the FLT2 list, the words for the DSP, old fields converted (ColdFire)",
                  "FILTER 2's page (ColdFire)", [fp_cmd, sorted(EMU_ENV.items())], fp_body)

        # 2026-12-01 (the User): MACROS (csrc/macros/mac.c): scripts/emu_macros.py from the build's snapshot: one FUNC +
        # [FLTR] is stock's SETUP; two within 0.4 s show stock's MODULATION SETUP on the remembered source with our top
        # lines; the arrows move the source; knob E is stock's; NO goes back to the page; SETUP's own row stays stock's.
        # Keyed on mac_pop, so a build with the code runs it
        if "mac_pop" in lay:
            mc_js = work / "macros.json"
            mc_cmd = [a.venv, "-u", "scripts/emu_macros.py", "--build", a.build, "--snapshot", snap, "--json", mc_js]

            def mc_body(tdir):
                rc, out = run("MACROS", mc_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "MACROS OK" in out
                return good, ("MACROS: the double tap, the arrows, NO back, the source remembered, stock's single tap and "
                              "SETUP rows" if good else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            later("macros", "MACROS: FUNC + [FLTR] twice opens MODULATION SETUP's six sources in one screen; the arrows, NO back to the page, the source remembered; a single FUNC + [FLTR] and SETUP's rows stock's (ColdFire)",
                  "MACROS (ColdFire)", [mc_cmd, sorted(EMU_ENV.items())], mc_body)

        # 2026-11-23 (the DN2's check of v0.69.2-f2, scratch/unit-now/f2/LOG.md): FILTER 2 under the sequencer
        # (scripts/emu_f2_seq.py, the coupled emulator's ColdFire with its sequencer, no DSP): a FREQ p-lock on step 1
        # reaches the trig's voice (f2_vlk, its SET, the DSP's word), step 3 plays the track's FREQ, and with FILTER 2
        # ON the trigs rotate over the voice slots as with it OFF: VOICE BUDGET leaves a stock machine's notes to stock,
        # also with the DSP's room the DN2 reported and a note held (the DN2 played every trig on one slot, without
        # its lock)
        if "f2_pop" in lay:
            fs_js = work / "f2seq.json"
            fs_cmd = [a.venv, "-u", "scripts/emu_f2_seq.py", "--build", a.build, "--stock", a.stock, "--snapshot", snap,
                      "--json", fs_js]

            def fs_body(tdir):
                rc, out = run("FILTER 2 sequencer", fs_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "FILTER 2 SEQ OK" in out
                return good, ("FILTER 2 under the sequencer: p-locks per voice, stock's rotation"
                              if good else "\n".join(ln for ln in out.splitlines() if ln.startswith("FAIL"))[-900:] or out[-900:])
            later("f2seq", "FILTER 2 under the sequencer: p-locks per voice, stock's voice rotation (ColdFire)",
                  "FILTER 2 under the sequencer (ColdFire)", [fs_cmd, sorted(EMU_ENV.items())], fs_body)

        # 6s. v0.45 (v0.44's BOUNCE froze the unit on MACHINE SEL's YES, and at every power-on of
        # a project holding a BOUNCE track: pages.py wr_label indexed past the Monomachine's label
        # tables and walked absolute 0x000000EE, zero RAM in the emulator, nothing on the unit).
        # Not from ui800M-v014, whose MACHINE SEL rows are v0.14's: boot400M with this build
        # installed (its own rows), the kit given every one of our types at the UI's first draw
        # (the newest on the active track) and booted on; then each track of ours drawn (FLTR,
        # SYN) and every row of LIST_NEW picked through MACHINE SEL's own list. A read below
        # 0x40000000 by code that is not stock's fails, as does EXCEPTION (scripts/emu_machine_boot.py,
        # scripts/emu_machine_sweep.py)
        from dnfw.waverider import coldfire as _cfm     # noqa: PLC0415
        mb_types = sorted(_cfm.NEW_TYPES, reverse=True)
        mb_snap, mb_js, ms_js = work / "machines-boot.snap", work / "machines-boot.json", work / "machines.json"
        stock_sec = work / "stock_section_3_MAIN_OS.bin"
        mb_cmd = [a.venv, "-u", "scripts/emu_machine_boot.py", "--build", bdir, "--stock", stock_sec,
                  "--snapshot", ROOT.parent / "digikit/out/snapshots/dn2-1.11/boot400M.snap",
                  "--types", ",".join(map(str, mb_types)), "--out", mb_snap, "--json", mb_js]
        ms_cmd = [a.venv, "-u", "scripts/emu_machine_sweep.py", "--snapshot", mb_snap, "--stock", stock_sec,
                  "--mod-types", ",".join(map(str, mb_types)), "--list", ",".join(map(str, _cfm.LIST_NEW)),
                  "--png-dir", work / "machines", "--json", ms_js]
        MB_ENV = {**EMU_ENV, "DT2_SYX": str(pathlib.Path(a.stock).resolve())}

        def mb_body(tdir):
            rc, out = run("machines: power-on", mb_cmd, logs, env=MB_ENV, trace=tdir)
            if rc != 0 or "machine boot: PASS" not in out:
                return False, out[-800:]
            rc, out = run("machines: MACHINE SEL", ms_cmd, logs, env=MB_ENV, trace=tdir)
            good = rc == 0 and "machine sweep: PASS" in out
            return good, (f"a power-on with types {mb_types} on the tracks, each track of ours drawn, and all "
                          f"{len(_cfm.LIST_NEW)} rows of MACHINE SEL's own list picked: no read below 0x40000000 "
                          "by our code, no EXCEPTION" if good else out[-800:])
        later("machines", "every machine through MACHINE SEL's own list; a power-on with ours on the tracks (ColdFire)",
              "every machine, MACHINE SEL's own list (ColdFire)", [mb_cmd, ms_cmd, sorted(MB_ENV.items())], mb_body)

        # 6q. v0.33: the sample pages driven at random (scripts/emu_fuzz_ui.py: SAMP turns,
        # the list, the browser and its menu, page and [TRIG] keys, MACHINE SEL, the machine
        # changed under the page): two seeds, each must finish, fault nothing in our code and
        # answer the last probe. v0.34 (docs/research/coldfire/timing-model.md): the audio interrupt fires on
        # its own at its real cadence throughout (digikit's SSI0/eDMA event source, through
        # the real vectors), preempting the mod's UI code as on the unit; a CPU exception,
        # the interrupt no longer delivered, or audio frames overrunning fail the seed. It
        # needs the section the snapshot was booted with beside it (its own build's edits
        # are put back to stock first)
        # v0.38 (blskk's crash): first a fixed arp scenario (a SLICE track at NOTE, the arp on,
        # KEYBOARD's CHORD MEMORY with 12-note chords, keys held while the sequencer ticks, the
        # RECORDER and ARP pages up); the seeds also turn the arp, KEYBOARD and the sequencer; every
        # run fails on a free() of a stack address (emu_waverider_menu.py's stack_frees)
        if "smp_lst_open" in lay:
            snap_sec = pathlib.Path(str(snap) + ".section_3_MAIN_OS.bin")
            fz_cmd = [sys.executable, "scripts/emu_fuzz_ui.py", bdir, "3,7", "--steps", "24",
                      "--venv", a.venv, "--snapshot", snap, "--json", work / "fuzz.json",
                      "--isr-frame", "75000"]

            def fz_body(tdir):
                if not snap_sec.exists():
                    return False, f"missing {snap_sec} (the snapshot's own MAIN OS section): the real-rate interrupt needs it"
                rc, out = run("ui fuzz", fz_cmd, logs, env={**EMU_ENV, "PYTHONPATH": str(ROOT / "src")}, trace=tdir)
                return rc == 0, (out.strip().splitlines()[-1] if rc == 0 else out[-800:])
            later("fuzz", "UI fuzz, two seeds, the audio interrupt at its real rate (ColdFire)", "UI fuzz, two seeds, real-rate ISR (ColdFire)", [fz_cmd, sorted(EMU_ENV.items())], fz_body)

        # 2026-11-16 (PARA as one voice, csrc/para/one.c, docs/design/dsp-load/paraphonic-onevoice.md; the User: every note-off route a
        # scenario, the chord's slot kept the riskiest): the audio ISR's note-on and key-up allocator calls through
        # their hooks on stock 1.12's own allocator (scripts/emu_para_onevoice.py, emu_load_budget's install): a
        # joining note leaves stock's state byte for byte; key-up, gate timer, no-key net, stop-all, PARA off end it;
        # the chord's slot is never taken while held; the stack within 256 bytes of stock's
        if "pv_ch" in lay:
            pvo_js = work / "para_onevoice.json"
            pvo_cmd = [a.venv, "-u", "scripts/emu_para_onevoice.py", "--snapshot", snap, "--json", pvo_js]

            def pvo_body(tdir):
                rc, out = run("paravoice", pvo_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(pvo_js.read_text()) if pvo_js.exists() else {}
                return True, f"{last}; stack {r.get('stack')}"[:800]
            later("paravoice", "PARA as one voice: joined notes take no slot, every note-off route, the chord's slot "
                  "kept (ColdFire)", "PARA as one voice (ColdFire)", [pvo_cmd, sorted(EMU_ENV.items())], pvo_body)

        # 2026-11-19 (the User, v0.62.4: "one kick kills the drone held voice"; csrc/hold/hold.c hold_locked): DRONE
        # HOLD's latched slot, released in stock's state at its key-up, was a free slot to stock's allocator. The
        # note-on's allocator call through its hook on stock 1.12's own allocator (scripts/emu_drone_hold.py, the
        # paravoice rig): another track's note never takes a latch (one kick, sixteen, a full pool, the VOICE
        # BUDGET's steal and releases); all candidates latched: no slot (the ISR's no-slot path); the drone's own
        # track and HOLD OFF as stock; no latch: the hook = stock byte for byte
        if "hold_locked" in lay:
            dh_js = work / "drone_hold.json"
            dh_cmd = [a.venv, "-u", "scripts/emu_drone_hold.py", "--snapshot", snap, "--json", dh_js]

            def dh_body(tdir):
                rc, out = run("dronehold", dh_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                r = json.loads(dh_js.read_text()) if dh_js.exists() else {}
                return True, f"{last}; stack {r.get('stack')}"[:800]
            later("dronehold", "DRONE HOLD: a latched voice never taken by another note, the no-slot path (ColdFire)",
                  "DRONE HOLD latches (ColdFire)", [dh_cmd, sorted(EMU_ENV.items())], dh_body)

        # 6s. DIRECT JUMP (csrc/jump, docs/design/ui/jump.md; scripts/emu_jump.py): the sequencer ticked
        # through stock's own ISR, a pattern cued with PTN + TRIG. Off: every tick's sequencer
        # state is stock's (same digest as the stock image's run). On (PTN + YES): the switch
        # within one step of the cue, and from the step after it every track goes on from its
        # own step in the playing pattern, wrapped by its new length (Elektron's rule; per
        # pattern, per track with lengths 5, 7, 3, and after a 12-step pattern's loop and a
        # half into a 16-step one); with equal lengths from PLAY, where stock plays that pattern
        # from PLAY. On, a cue through the sequencer's own cue routine (program changes,
        # chains, songs): stock's. The setting written to its sector, read back at power-on, NO turns
        # it off. v0.40 (owner: "works ~70% of the time", not when rapid-fired): 83 cues one after
        # another at every phase after the previous switch, pairs before one switch, PTN held
        # across two: each at the first step boundary, from where the pattern was (v0.39's code
        # fails 29). No fault anywhere
        if "jmp_on" in lay:
            jdir = work / "jump"
            jdir.mkdir(exist_ok=True)
            jruns = [("off", "pp", True), ("off", "pp", False), ("pc", "pp", False), ("on", "pp", False),
                     ("ref", "pp", True), ("on", "pt", False), ("ref", "pt", True), ("on", "odd", False),
                     ("persist", "pp", False), ("rapid", "pp", False), ("move", "pp", False)]
            if "boot_rec" in lay:
                jruns.append(("boot", "pp", False))     # v0.81: the power-on record, PTN + FUNC + NO
            # 2026-11-14 (the 1.12 gate's blind spots): both runs from one snapshot that booted
            # stock (ui1200M, no section beside it), the build installed over it. 1.12's per-build
            # ui800M booted THIS build: its UI state calls into the build's C chunk, so reverted to
            # stock (--stock) it faulted at once (stock's fault reporter, from 0x46acee58)
            jsnap = snap.parent / "ui1200M.snap"
            if not jsnap.exists() or pathlib.Path(f"{jsnap}.section_3_MAIN_OS.bin").exists():
                jsnap = snap
            # 2026-11-14 (the 1.12 gate's blind spots): every run on the coupled emulator (scripts/emu_jump_coupled.py:
            # emu_jump's own run(), checks and digest, the UI and the audio ISR every period; --stock the coupled
            # emulator on the stock image). emu_jump alone never runs the audio ISR: on 1.12 the sequencer's node pool
            # ran dry at entry 256; with the ISR run inside it, the work A04's switch (rapid) and, from v0.53, A01's
            # loop (odd) start waited on a TDM side it does not have, and no key reached stock's cue after it
            jcmds = [[a.venv, "-u", "scripts/emu_jump_coupled.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", jsnap, "--scenario", sc, "--variant", var, "--png-dir", jdir / f"screens_{sc}_{var}",
                      "--json", jdir / f"{sc}_{var}_{'stock' if st else 'build'}.json"]
                     + (["--stock"] if st else []) for sc, var, st in jruns]

            def jump_body(tdir):
                res = {}
                for (sc, var, st), cmd in zip(jruns, jcmds):
                    rc, out = run(f"jump {sc} {var} {'stock' if st else 'build'}", cmd, logs, env=EMU_ENV, trace=tdir)
                    got = re.findall(r"^emu_jump \w+: (\{.*\})$", out, re.M)
                    if not got:
                        return False, f"{sc}/{var}: no result (rc {rc}): {out[-600:]}"
                    res[(sc, var, st)] = json.loads(got[-1])
                    if rc != 0 or res[(sc, var, st)].get("faults"):
                        return False, f"{sc}/{var}: rc {rc}, faults {res[(sc, var, st)].get('faults')}"
                stock_off = res[("off", "pp", True)]["trace_digest"]
                why = []
                if res[("off", "pp", False)]["trace_digest"] != stock_off:
                    why.append("off: the sequencer's state differs from stock's")
                pc = res[("pc", "pp", False)]
                if pc["trace_digest"] != stock_off or pc["jmp"]["jmp_count"] != 0:
                    why.append("a cue not from the PTN view jumped")
                for var in ("pp", "pt", "odd"):
                    on, ref = res[("on", var, False)], res.get(("ref", var, True))
                    if on.get("on") != 1 or not on.get("sector_after_yes", "").startswith("444e3253"):
                        why.append(f"{var}: PTN + YES did not turn it on and write it")
                    sw = on.get("switch_global")
                    if sw is None or on["switch_after_cue_ticks"] > 6 or on["jmp"]["jmp_count"] != 1:
                        why.append(f"{var}: no switch within a step of the cue ({on.get('switch_after_cue_ticks')} ticks)")
                        continue
                    if not on.get("rule_ok"):
                        why.append(f"{var}: after the jump, steps {on.get('rule_bad')} do not go on from the playing pattern's")
                    if ref is not None:
                        after = [g for g in on["steps"] if int(g) > sw]
                        bad = [g for g in after if on["steps"][g] != ref["steps"].get(g)]
                        if bad or len(after) < 20:
                            why.append(f"{var}: after the jump, steps {bad[:4]} are not where stock plays that pattern")
                if not res[("persist", "pp", False)].get("ok"):
                    why.append("the setting did not persist (or wrote outside its sector)")
                if not res[("move", "pp", False)].get("ok"):    # 2026-11-25: Wishes' bits out of DN2S, into WSET
                    why.append(f"the settings' move to WSET: {res[('move', 'pp', False)].get('parts')}")
                rp = res[("rapid", "pp", False)]
                if not rp.get("ok"):
                    why.append(f"rapid fire: {rp.get('n_bad')} of {rp.get('cues')} cues not switched at the next "
                               f"boundary from where the pattern was, e.g. {rp.get('bad', [])[:2]}")
                bt = res.get(("boot", "pp", False))
                if bt is not None and not bt.get("ok"):
                    why.append(f"power-on record: taken {bt.get('boot_rec')}, stock's words {bt.get('boot_want')}; "
                               f"shown by FUNC + NO {bt.get('shown_func_no')}, by PTN + FUNC + NO "
                               f"{bt.get('shown_ptn_func_no')}; writes {bt.get('writes')}")
                on = res[("on", "pp", False)]
                return not why, ("; ".join(why) if why else
                                 f"off and a program-change cue: stock's state every tick; on: switched "
                                 f"{on['switch_after_cue_ticks']} tick(s) after the cue, start step {on['jmp']['jmp_last']}; "
                                 "every track goes on from its own step, wrapped by its new length (per pattern; per "
                                 "track, lengths 5, 7, 3; after a 12-step pattern's loop and a half, start "
                                 f"{res[('on', 'odd', False)]['jmp']['jmp_last']}), and from PLAY where stock plays it; "
                                 "the setting written, read back at power-on, turned off; v0.40: rapid fire, "
                                 f"{res[('rapid', 'pp', False)].get('cues')} cues at every phase after a switch "
                                 "(pairs, PTN held across two), each at the next boundary"
                                 + ("; v0.81: the power-on record taken at the first poll equals stock's boot words "
                                    "and the mirror's count of kits not all FM TONE, shown once by PTN + FUNC + NO (stock's pop-up), "
                                    "not by FUNC + NO alone, nothing written" if bt is not None else ""))
            later("jump", "DIRECT JUMP (ColdFire)", "DIRECT JUMP (ColdFire)", [*jcmds, sorted(EMU_ENV.items())], jump_body)

        # 2026-11-23: live control (csrc/livectl, docs/design/live-control/live-control.md; scripts/emu_live_ctl.py): a pattern of known
        # trigs (notes, a three-note chord, trigs with no note entry) played on the coupled emulator (ColdFire, the
        # sequencer's own ISR). Push ON (LIVE ON as the MIDI task calls it): every note the sequencer made is pushed,
        # with its planned note / velocity / length / flags, in the sequencer's order, each loop, none lost; STEPS and
        # MIXER read back what is in RAM; LIVE OFF turns it off. Push never asked: not one message. Against the stock
        # image from the same snapshot: every builder call (track, step, record made, first note entry) the same, push
        # on, off and stock; every period's ColdFire frame the same with the push on and off
        if "lc_rx" in lay:
            ldir = work / "livectl"
            ldir.mkdir(exist_ok=True)
            # 2026-11-25 (the stage 7 merge): every livectl run, the --stock controls included, on the snapshot that
            # booted stock (ui1200M, no section beside it), never the build's own. The build's own snapshot holds
            # stock's UI task waiting in stock's queue receive, called from OUR smp_ui_pop (csrc/sampler/rec.c), its
            # return address 0x46a5.. on the task's stack: reverted to stock (--stock), the first item that wakes the
            # UI returns into the build's code, stock's fault reporter prints and HALTs (0x4011edec) and the UI never
            # runs again, so PLAY is never read (measured on v0.71.1-lp7 and on main c92daf79 alike). The step used to
            # fall back to the build's own snapshot when ui1200M was missing and then failed with "PLAY did not start
            # the sequencer"; it now fails at once and says why
            lsnap = snap.parent / "ui1200M.snap"
            lsnap_missing = None
            if not lsnap.exists() or pathlib.Path(f"{lsnap}.section_3_MAIN_OS.bin").exists():
                lsnap_missing = (f"no stock-booted snapshot: {lsnap} is missing or has a section beside it; the "
                                 f"stock controls (--stock) cannot run on the build's own snapshot {snap.name} (its UI "
                                 "task waits inside the build's smp_ui_pop: stock's code faults and halts on the first "
                                 "item). Put the stock-booted ui1200M.snap (no .section_3_MAIN_OS.bin) beside it")
            lruns = (("on", ["--push", "on"]), ("off", ["--push", "off"]), ("stock", ["--stock"]))
            lcmds = [[a.venv, "-u", "scripts/emu_live_ctl.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", lsnap, "--loops", "2", "--speed", "1", "--json", ldir / f"{n}.json", *x]
                     for n, x in lruns]
            # 2026-12-03 (csrc/livectl/rt.c; scripts/emu_live_rt.py): protocol 16, the notes and each track's playhead leave in
            # stock's MIDI-out task's pass for the same moment (the pass that sends stock's note-on, or that the audio ISR
            # posts when it releases the step), gap 0 passes, with the UI idle and with knob turns and page redraws
            lrtruns = (("rt", ["--load", "none"]), ("rtload", ["--load", "ui"]))
            lrtcmds = [[a.venv, "-u", "scripts/emu_live_rt.py", "--build", a.build, "--stock-image", a.stock,
                        "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in lrtruns]
            # 2026-11-24, stage 2 (csrc/livectl/edit.c; scripts/emu_live_ctl2.py): STEP, TRACK, ERASE on the build,
            # the same writes through stock's own trig toggle and select on the stock image; the pattern after the
            # writes and after ERASE must be stock's, byte for byte (pool allocation map included)
            l2runs = (("edit", []), ("editref", ["--stock"]))
            l2cmds = [[a.venv, "-u", "scripts/emu_live_ctl2.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l2runs]
            # 2026-11-24, stage 4 (csrc/livectl/info.c; scripts/emu_live_ctl4.py): the read-only requests SCALE,
            # PATTERNS, SONG and MIXER's LEVEL, each reply against stock's own state (its KEYBOARD SETUP page's drawing,
            # its pattern-empty test, the LEVEL encoder's writes, its song row getters)
            l4cmd = [a.venv, "-u", "scripts/emu_live_ctl4.py", "--build", a.build, "--stock-image", a.stock,
                     "--snapshot", lsnap, "--json", ldir / "info.json"]
            # 2026-11-24, stage 5 (csrc/livectl/play.c, msg.c; scripts/emu_live_ctl5.py): PLAY on the build, the same notes
            # from stock's own keyboard on the stock image: every note on / off call, the record it hands the voice path
            # or the MIDI sender, the voices the ISR gave it, stock's per-note count, equal; every held note ended when
            # live control ends; the TRACK read; MESSAGE's screens (drawn, gone, the page back, nothing changed)
            l5runs = (("play", []), ("playref", ["--stock"]), ("msg", ["--msg"]))
            l5cmds = [[a.venv, "-u", "scripts/emu_live_ctl5.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l5runs]
            # 2026-11-24, stage 6 (csrc/livectl/set.c; scripts/emu_live_ctl6.py): SCALE / MIXER / MUTE SET on the build,
            # the same edits through stock's own pages on the stock image (the KEYBOARD SETUP, AMP, FX encoders, LEVEL,
            # [FUNC] + [TRIG]): after every step the pattern's hash, what the step changed in the kit and in the frame's
            # voice parameters, the mute / solo masks and the last call of each stock setter, equal; SCALE's root and key
            # mode; STEPS' playing byte against stock's running test
            l6runs = (("set", []), ("setref", ["--stock"]))
            l6cmds = [[a.venv, "-u", "scripts/emu_live_ctl6.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l6runs]
            # 2026-11-24, stage 7 (csrc/livectl/rec.c; scripts/emu_live_ctl7.py): RECORD on the build, stock's [RECORD] +
            # [PLAY] and [PLAY] on the stock image, the same [TRIG] keys' notes in both: after every step the record state,
            # stock's live test, the RECORD / PLAY LEDs, the KEYBOARD and the TransportView's + 136, and after each record
            # pass (unquantised, quantised) the whole pattern, equal; 2026-11-25 (the User) RECORD 1 from GRID and STEP
            # RECORDING (playing) against stock's [RECORD] + [PLAY] there, the same; PLAY's notes recorded after RECORD 1
            # from GRID, the reads back, another track, the ends of live control (build alone)
            l7runs = (("rec", []), ("recref", ["--stock"]))
            l7cmds = [[a.venv, "-u", "scripts/emu_live_ctl7.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l7runs]
            # 2026-11-25, stage 8 (csrc/livectl/seq.c; scripts/emu_live_ctl8.py): CHAIN, PATTERN, TRANSPORT on the build,
            # stock's own PTN gestures, [PLAY] / [STOP] and a program change in on the stock image: after every step the
            # chain queue, the mode, the playing / armed patterns, the provider, the UI pattern, the running words, the
            # transport model, the record object, the notice, every LED, the MIDI bytes sent and the pattern switches,
            # equal; PATTERN's jump against DIRECT JUMP's PTN + YES, PTN + TRIG (both on the build): the same switch
            l8runs = (("chain", []), ("chainref", ["--stock"]), ("jump", ["--jump"]), ("jumpref", ["--jump", "--keys"]))
            l8cmds = [[a.venv, "-u", "scripts/emu_live_ctl8.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l8runs]
            # 2026-11-25, stage 9 (csrc/livectl/jank.c, jank.S, linkmode.c; scripts/emu_live_ctl9.py): the JANK row
            # (SETTINGS' own rebuild asked, the walk's cursor and rows as on the stock image; protocol 23, 2026-12-22: no
            # row with no host or a host without LIVE ON's bit 6, the row at once with it, JANK last, gone when the host
            # leaves or drops the bit, added at the next open when SETTINGS was closed), the page (YES,
            # NOT CONNECTED, WAITING, a page drawn: title, rule, inverted line, cursor, clipping), its keys taken and
            # pushed in order, the pushes' shared seq, its closings (NO, a page key, 62 CLOSE, live control lost, the
            # screen saver); LINK MODE, every row of its table with link mode off (stock's) and on: the host's rows push
            # exactly their request and run nothing of stock's, stock's rows end as with link mode off; the PLAY LED,
            # the notice, the re-send, the acks, the 10 s end, live control off
            l9runs = (("jank", ["--part", "menu"]), ("jankref", ["--part", "menu", "--stock"]), ("link", ["--part", "link"]))
            l9cmds = [[a.venv, "-u", "scripts/emu_live_ctl9.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", lsnap, "--json", ldir / f"{n}.json", "--shots", ldir / f"{n}-shots", *x]
                      for n, x in l9runs]

            # 2026-11-29, stage 10 (csrc/livectl/set.c, live.c; scripts/emu_live_ctl10.py): PAGES (67), the host's played-page
            # set against stock's own calls (the panel gesture, else the same two stock functions called directly): the
            # mask byte, every track's playlist, the LEDs, the re-seek, the steps the stock builders really play; STEPS'
            # mapped step and trailing mask byte, LIVE STATUS's last byte, the refusals, the UI pattern change
            l10runs = (("pages", []), ("pagesref", ["--stock"]))
            l10cmds = [[a.venv, "-u", "scripts/emu_live_ctl10.py", "--build", a.build, "--stock-image", a.stock,
                        "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l10runs]

            # 2026-11-29, stage 11 (csrc/livectl/set.c, live.c; scripts/emu_live_ctl11.py): LOOP (68), the host's step loop, and
            # LENGTH (69): every track's played list as stock's page setter writes it where a loop is a set of pages, the
            # steps the stock builders really play, a length by stock's own setter 0x4003b620; the loop kept clipped across
            # a length change, STEPS' 107 bytes and LIVE STATUS's protocol 10 (119; 11, 124 bytes since stage 12), the refusals, the UI pattern change
            l11runs = (("loops", []), ("loopsref", ["--stock"]))
            l11cmds = [[a.venv, "-u", "scripts/emu_live_ctl11.py", "--build", a.build, "--stock-image", a.stock,
                        "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l11runs]

            # 2026-11-30, stage 11's requests through the link's own receive path (csrc/sampler/link.c smp_rx; scripts/emu_live_ctl12.py):
            # PAGES / LOOP / LENGTH (67..69) answer status 0 when sent as the USB host's SysEx frame, not only through lc_rx
            l12cmd = [a.venv, "-u", "scripts/emu_live_ctl12.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", lsnap, "--json", ldir / "link12.json"]
            # 2026-11-30, stage 12 (csrc/livectl/chg.c, hooks.S; scripts/emu_live_ctl13.py): LIVE STATUS protocol 11's (12: the mixer counter) change signals: the edit
            # counter (STEP, stock's trig toggle and step byte setter, the panel, a UI pattern change), the mute / solo counter, the loop /
            # length counter, the active track; each changes after its action and not without one (controls, playing too)
            l13cmd = [a.venv, "-u", "scripts/emu_live_ctl13.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", lsnap, "--json", ldir / "chg13.json"]
            # 2026-11-30, stage 15 (csrc/livectl/edit.c; scripts/emu_live_ctl15.py): the Launchpad's step commands (STEP ops 3 ADD and 4 REMOVE
            # of a chord's notes, ...) on the build, the same end states through stock's own routines on the stock image; the pattern's hash
            # at each checkpoint must be stock's
            l15runs = (("lp15", []), ("lp15ref", ["--stock"]))
            l15cmds = [[a.venv, "-u", "scripts/emu_live_ctl15.py", "--build", a.build, "--stock-image", a.stock,
                        "--snapshot", lsnap, "--json", ldir / f"{n}.json", *x] for n, x in l15runs]

            # 2026-12-04 (the User: "split the run in as many individual tasks"): live control in ten steps, one a stage
            # (its build run and its stock reference together, the comparison between them inside the step). One step
            # ran all 30 runs one after another: 4.6 h on the sandbox, the release gate's longest step. Every run, every
            # comparison and every snapshot is the one-step livectl's; only the steps they are in changed
            def lc_runs(runs, cmds, tdir, res):
                """run each of RUNS (name, args) with its command, one after another; its JSON into RES -> None, or
                (False, why) at the first that fails"""
                for (n, _), cmd in zip(runs, cmds):
                    rc, out = run(f"livectl {n}", cmd, logs, env=EMU_ENV, trace=tdir)
                    last = out.strip().splitlines()[-1] if out.strip() else ""
                    if rc != 0 or not last.endswith("PASS"):
                        bad = "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)
                        return False, f"{n}: " + (bad[-900:] or out[-900:])
                    js = ldir / f"{n}.json"
                    if js.exists():
                        res[n] = json.loads(js.read_text())
                return None

            def lc_part(runs, cmds, check):
                """a step's body: its runs, then CHECK(res) -> (why list, summary)"""
                def body(tdir):
                    if lsnap_missing:
                        return False, lsnap_missing
                    res: dict = {}
                    failed = lc_runs(runs, cmds, tdir, res)
                    if failed:
                        return failed
                    why, summary = check(res)
                    return not why, ("; ".join(why) if why else summary)
                return body

            def lc1_check(res):
                why = []
                for n in ("on", "off"):
                    if res[n]["seq"] != res["stock"]["seq"]:
                        why.append(f"{n}: the sequencer's builder calls differ from stock's")
                if res["on"]["frame_hashes"] != res["off"]["frame_hashes"]:
                    why.append("the ColdFire's frame differs with the push on")
                on = res["on"]
                if not on.get("events"):
                    why.append("on: nothing pushed")
                return why, (f"on: {len(on.get('events', []))} notes in {len(on.get('sent', []))} pushes, exactly the "
                             f"plan's, per step {on.get('per_step')}; cost {on.get('cost')}; off: no message; the "
                             f"sequencer's {len(on['seq'])} builder calls as stock's, {len(on['frame_hashes'])} frames as "
                             "with the push off; real time (protocol 16) with the UI idle and loaded")

            def lc2_check(res):
                why = []
                ed, ref = res["edit"], res["editref"]
                for k in ("clean_hash", "written_hash", "final_hash"):
                    if ed[k] != ref[k]:
                        why.append(f"stage 2: the pattern ({k}) differs from stock's")
                info = res["info"]
                pl, pref = res["play"], res["playref"]
                if len(pl["steps"]) != len(pref["steps"]) or not pl["steps"]:
                    why.append("stage 5: PLAY's steps and the keyboard's differ in number")
                for k, (x, y) in enumerate(zip(pl["steps"], pref["steps"])):
                    for f in ("note", "calls", "voices", "count"):
                        if x[f] != y[f]:
                            why.append(f"stage 5: PLAY step {k + 1} ({x['what']} {x['note']}): {f} differs from the keyboard's")
                if pl["midi"] != pref["midi"]:
                    why.append("stage 5: PLAY on a MIDI track differs from the keyboard's")
                msg = res["msg"]
                st6, sref = res["set"], res["setref"]
                if len(st6["steps"]) != len(sref["steps"]) or not st6["steps"]:
                    why.append("stage 6: the sets' steps and stock's pages' differ in number")
                for k, (x, y) in enumerate(zip(st6["steps"], sref["steps"])):
                    for f in ("pattern", "kit", "frame", "masks", "last"):
                        if x[f] != y[f]:
                            why.append(f"stage 6: step {k + 1} ({x['what']} {x['arg']}): {f} differs from stock's page")
                if st6.get("values") != sref.get("values"):
                    why.append("stage 6: the final scale / root / VOL bytes differ from stock's pages'")
                return why, (f"stage 2: STEP / TRACK / ERASE leave the pattern as stock's toggle does, "
                             f"{ed.get('status')}, cost {ed.get('cost')}; stage 4: SCALE in "
                             f"{len(info.get('scale', []))} cases as stock's KEYBOARD SETUP draws it, its 36 names; "
                             f"LEVEL as the encoder wrote it; PATTERNS as stock's test, "
                             f"{len(info.get('patterns', {}).get('held', []))} held, cost a bank "
                             f"{max(info.get('patterns', {}).get('cost', [0]))}{info.get('song_summary', '')}; "
                             f"stage 5: PLAY's {len(pl['steps'])} notes as the keyboard's (calls, records, voices), "
                             f"a chord {pl.get('chord', {}).get('voices')}, every held note ended by "
                             f"{', '.join(e['how'] for e in pl['ends'])}, cost {pl.get('cost')}; MESSAGE drawn, gone "
                             f"{msg.get('after', {}).get('frames_to_gone')} frames on, the page back, nothing changed; "
                             f"stage 6: {len(st6['steps'])} SCALE / MIXER / MUTE SET steps as stock's pages edit them, SOLO refused "
                             f"(pattern, kit, frame, masks, setters), STEPS playing {[r[5] for r in st6.get('playing', [])]} "
                             f"as stock's running test, queue {st6.get('status')}, cost {st6.get('cost')}")

            def lc7_check(res):
                why = []
                r7, r7ref = res["rec"], res["recref"]
                if len(r7["steps"]) != len(r7ref["steps"]) or len(r7["passes"]) != 2 or len(r7ref["passes"]) != 2:
                    why.append("stage 7: the record steps or passes and stock's differ in number")
                for k, (x, y) in enumerate(zip(r7["steps"][1:], r7ref["steps"][1:])):
                    for f in ("obj", "live", "running", "leds", "keyboard", "kb_taken"):
                        if x[f] != y[f]:
                            why.append(f"stage 7: step {k + 2} ({x['what']}): {f} differs from stock's keys'")
                # 2026-11-25 (the User): RECORD 1 from GRID / STEP RECORDING as stock's [RECORD] + [PLAY], the KEYBOARD
                # given back included, then PLAY's notes recorded as the keys'
                if [x["mode"] for x in r7["modes"]] != ["grid", "step"] or len(r7ref["modes"]) != 2:
                    why.append("stage 7: the GRID / STEP RECORDING runs missing")
                for x, y in zip(r7["modes"], r7ref["modes"]):
                    for k, (sx, sy) in enumerate(zip(x["steps"], y["steps"])):
                        for f in ("obj", "live", "running", "leds", "keyboard", "kb_taken"):
                            if sx[f] != sy[f]:
                                why.append(f"stage 7: {x['mode']} step {k + 1} ({sx['what']}): {f} differs from stock's keys'")
                    for f in ("keyboard_tapped", "pattern", "track1"):
                        if x[f] != y[f]:
                            why.append(f"stage 7: from {x['mode'].upper()} RECORDING: the {f} differs from stock's keys'")
                for x, y in zip(r7["passes"], r7ref["passes"]):
                    for f in ("pattern", "track1"):
                        if x[f] != y[f]:
                            why.append(f"stage 7: pass quantised {x['quant']}: the {f} recorded differs from stock's keyboard's")
                if r7["final"] != r7ref["final"]:
                    why.append("stage 7: the pattern after STOP differs from stock's")
                return why, (f"stage 7: RECORD as stock's [RECORD] + [PLAY] and [PLAY] "
                             f"({len(r7['steps'])} states, 2 passes: the pattern "
                             f"{[x['pattern'] for x in r7['passes']]}; from GRID / STEP RECORDING {[x['pattern'] for x in r7['modes']]}), PLAY after GRID "
                             f"{[x[0] for x in r7.get('play_after_grid', {}).get('notes', [])]} recorded, read back {len(r7.get('read_back', []))} ways, "
                             f"another track {r7.get('other_track', {}).get('changed')}, ends {r7.get('ends')}, "
                             f"MIDI START {r7.get('midi')}, cost "
                             f"{ {k: (v['calls'], v['max']) for k, v in r7.get('cost', {}).items()} }")

            def lc8_check(res):
                why = []
                r8, r8ref = res["chain"], res["chainref"]
                if len(r8["steps"]) != len(r8ref["steps"]) or len(r8["steps"]) < 20:
                    why.append("stage 8: the steps and stock's differ in number")
                for k, (x, y) in enumerate(zip(r8["steps"], r8ref["steps"])):
                    for f in ("queue", "mode", "playing", "next", "armed", "provider", "ui", "words", "model", "rec",
                              "notice", "leds", "midi", "switches"):
                        if not same_but_mode_led(f, x, y):
                            why.append(f"stage 8: step {k + 1} ({x['what']}): {f} differs from stock's")
                j8, j8ref = res["jump"], res["jumpref"]
                for f in ("at", "switches", "jmp"):
                    if j8.get(f) != j8ref.get(f):
                        why.append(f"stage 8: PATTERN's jump: {f} differs from DIRECT JUMP's PTN + TRIG")
                return why, (f"stage 8: CHAIN / PATTERN / TRANSPORT as stock's PTN gestures, keys and program change "
                             f"({len(r8['steps'])} states), the jump as DIRECT JUMP's at {j8.get('at')} "
                             f"-> {j8.get('jmp')}, reads {len(r8.get('build_only', {}))}")

            def lc9_check(res):
                why = []
                r9, r9ref = res["jank"], res["jankref"]
                # protocol 23 (2026-12-22): no menu host, no JANK row: the whole walk is stock's
                if [x[0] for x in r9["walk"]] != [x[0] for x in r9ref["walk"]]:
                    why.append("stage 9: the SETTINGS walk's cursor (no menu host) differs from stock's")
                for k, (x, y) in enumerate(zip(r9["walk"], r9ref["walk"])):
                    if x[1] != y[1]:
                        why.append(f"stage 9: SETTINGS step {k} (no menu host): the rows' pixels differ from stock's "
                                   "(the scroll bar aside)")
                return why, (f"stage 9: SETTINGS with no menu host walked as stock's; 0x01 no row; 0x41 JANK at once "
                             f"(index 8), gone at LIVE OFF / bit dropped / lease end, the page drawn "
                             f"{r9.get('page', {}).get('sel_fraction')} of its line inverted, "
                             f"{len(r9.get('keys', {}).get('events', []))} key events in order, {len(r9.get('seqs', []))} "
                             "pushes in seq, closings key / host / lease / saver")

            def lc9link_check(res):
                k9 = res["link"]
                return [], (f"stage 9: LINK MODE {len(k9.get('rows', []))} rows against link mode off, the LED "
                            f"{k9.get('pending', {}).get('led')} (driver values {k9.get('pending', {}).get('driver_values')}), "
                            f"notice {k9.get('pending', {}).get('notice')!r}")

            def lc10_check(res):
                why = []
                for x, y in zip(res["pages"]["results"], res["pagesref"]["results"]):
                    for f in ("mask", "lists", "leds", "last_set", "reseek", "starts"):
                        if not same_but_mode_led(f, x, y):
                            why.append(f"stage 10: PAGES {x['what']}: {f} differs from stock's")
                    if any(a_ != b_ for k_ in ("t1", "t3") for a_, b_ in zip(x["play"][k_], y["play"][k_])
                           if a_[1] is not None and b_[1] is not None):          # (a tick whose builder made no record is no step)
                        why.append(f"stage 10: PAGES {x['what']}: the steps the builders play differ from stock's")
                if res["pages"]["ui_change"] != res["pagesref"]["ui_change"]:
                    why.append("stage 10: the mask on a UI pattern change differs from stock's")
                return why, (f"stage 10: PAGES in {len(res['pages']['results'])} cases as stock's own calls (mask, "
                             "playlists, LEDs, re-seek, the steps played), the mask on a UI pattern change")

            def lc11_check(res):
                why = []
                for x, y in zip(res["loops"]["results"], res["loopsref"]["results"]):
                    if "skipped" in y:
                        continue                         # (a loop stock has no gesture for: the build's only, checked against its list)
                    for f in ("mask", "lists", "leds", "reseek", "lens"):
                        if not same_but_mode_led(f, x, y):
                            why.append(f"stage 11: LOOP {x['what']}: {f} differs from stock's")
                    if any(a_ != b_ for k_ in ("t1", "t3") for a_, b_ in zip(x["play"][k_], y["play"][k_])
                           if a_[1] is not None and b_[1] is not None):
                        why.append(f"stage 11: LOOP {x['what']}: the steps the builders play differ from stock's")
                for k_ in ("len_16", "per_track_all", "per_track_one"):
                    if res["loops"][k_] != res["loopsref"][k_]:
                        why.append(f"stage 11: LENGTH {k_}: the lengths differ from stock's own setter's")
                ui_ref = res["loopsref"]["ui_change"]
                if {k_: res["loops"]["ui_change"][k_] for k_ in ui_ref} != ui_ref:
                    why.append("stage 11: the mask on a UI pattern change differs from stock's")
                return why, (f"stage 11: LOOP in {len(res['loops']['results'])} cases and LENGTH as stock's own "
                             "setters, the mask on a UI pattern change")

            def lc12_check(res):
                return [], "stages 11-12: PAGES / LOOP / LENGTH through the link's receive path; LIVE STATUS's change signals"

            def lc15_check(res):
                why = [f"stage 14: the pattern at checkpoint {k_} differs from stock's own routines'"
                       for k_, v_ in res["lp15ref"]["cps"].items() if res["lp15"]["cps"].get(k_) != v_]
                return why, f"stage 15: the Launchpad's step commands, {len(res['lp15ref']['cps'])} checkpoints as stock's own routines"

            l4runs, l12runs = (("info", []),), (("link12", []), ("chg13", []))
            l9menu, l9link = l9runs[:2], l9runs[2:]
            lc_steps = (
                ("livectl", (*lruns, *lrtruns), [*lcmds, *lrtcmds], lc1_check),
                ("livectl-edit", (*l2runs, *l4runs, *l5runs, *l6runs), [*l2cmds, l4cmd, *l5cmds, *l6cmds], lc2_check),
                ("livectl-rec", l7runs, l7cmds, lc7_check),
                ("livectl-chain", l8runs, l8cmds, lc8_check),
                ("livectl-jank", l9menu, l9cmds[:2], lc9_check),
                ("livectl-link", l9link, l9cmds[2:], lc9link_check),
                ("livectl-pages", l10runs, l10cmds, lc10_check),
                ("livectl-loops", l11runs, l11cmds, lc11_check),
                ("livectl-chg", l12runs, [l12cmd, l13cmd], lc12_check),
                ("livectl-lp15", l15runs, l15cmds, lc15_check),
            )
            for sid, runs, cmds, check in lc_steps:
                gname = EMU_NAMES[sid]
                later(sid, gname, gname, [*cmds, sorted(EMU_ENV.items())], lc_part(runs, cmds, check))

        # 2026-11-30: live control PRESET (72), "Load in current track" (csrc/livectl/preset.c, docs/design/ui/preset-to-track.md;
        # scripts/emu_live_ctl14.py): the +Drive's sector read is the one stub (the library is not in the emulator); the loader 0x4012f422,
        # the stored-to-live conversion and the kit's set-sound 0x40031ba4 are stock's. LOAD = that stock path called directly (bytes),
        # DISCARD = the original back, byte for byte (the sound and the kit), KEEP, a second LOAD keeps the first snapshot, another track
        # and a MIDI track refused, an empty slot, the unit's YES / NO, a link drop (pending, no timer), a pattern change (dropped),
        # smp_rx, LIVE STATUS protocol 13. Same stock-booted snapshot as livectl
        if "lc_preset_rx" in lay:
            psnap = snap.parent / "ui1200M.snap"
            pdir = work / "presettrack"
            pdir.mkdir(exist_ok=True)
            pcmd = [a.venv, "-u", "scripts/emu_live_ctl14.py", "--build", a.build, "--stock-image", a.stock,
                    "--snapshot", psnap, "--json", pdir / "presettrack.json"]

            def pt_body(tdir):
                if not psnap.exists() or pathlib.Path(f"{psnap}.section_3_MAIN_OS.bin").exists():
                    return False, f"no stock-booted snapshot: {psnap} is missing or has a section beside it (as the livectl step)"
                rc, out = run("presettrack", pcmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.endswith("PASS"):
                    bad = "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)
                    return False, bad[-900:] or out[-900:]
                rows = json.loads((pdir / "presettrack.json").read_text())["rows"]
                return True, (f"{len(rows)} checks: LOAD as stock's own library load + kit set-sound, DISCARD the original byte for byte "
                              "(sound and kit), KEEP, re-LOAD keeps the first snapshot, another track / a MIDI track refused, an empty slot, "
                              "the unit's YES / NO, a link drop leaves it pending, a pattern change drops it, smp_rx, protocol 13")
            later("presettrack", "live control PRESET (72), Load in current track: LOAD / KEEP / DISCARD / STATE as stock's own preset load and the kit's set-sound, the original back byte for byte, the unit's YES / NO, a link drop, the refusals (ColdFire)", "live control PRESET (ColdFire)", [pcmd, sorted(EMU_ENV.items())], pt_body)

        # 2026-12-17: MATRIX EDIT, link command 88, and MATRIX NOTICE, 89 (csrc/matrix/mxedit.c, routes.c;
        # docs/design/modulation/matrix-edit.md; scripts/emu_mx_edit.py): a host's ADD / DEPTH / MUTE / REMOVE queued by the MIDI
        # task and applied by the UI pass with the popups' own rules (routes.c), read back as LIST and as stock's DEST and DEP
        # cells, on the active track and on another (stock's setValue for a track not the UI's), the first route promoted, the
        # refusals (a destination not offered, ENV2 into itself, an LFO control, the 8 heard, a stale generation), the 89 push.
        # Same stock-booted snapshot as livectl
        if "mxe_rx" in lay:
            msnap = snap.parent / "ui1200M.snap"
            mdir = work / "mxedit"
            mdir.mkdir(exist_ok=True)
            mcmd = [a.venv, "-u", "scripts/emu_mx_edit.py", "--build", a.build, "--stock-image", a.stock,
                    "--snapshot", msnap, "--json", mdir / "mxedit.json"]

            def mx_body(tdir):
                if not msnap.exists() or pathlib.Path(f"{msnap}.section_3_MAIN_OS.bin").exists():
                    return False, f"no stock-booted snapshot: {msnap} is missing or has a section beside it (as the livectl step)"
                rc, out = run("mxedit", mcmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.endswith("PASS"):
                    bad = "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)
                    return False, bad[-900:] or out[-900:]
                rep = json.loads((mdir / "mxedit.json").read_text())
                return True, (f"{len(rep['rows'])} checks: ADD / DEPTH / MUTE / REMOVE through stock's setValue and the record, "
                              f"another track's DEST, the first route promoted, the refusals, LIST, the 89 push; {rep['counters']}")[:800]
            later("mxedit", "MATRIX EDIT (88) and its notice (89): a host's route edits applied by the UI pass through stock's setValue and the record, on the active track and another, the popups' rules and refusals, LIST, the generations (ColdFire)", "MATRIX EDIT (ColdFire)", [mcmd, sorted(EMU_ENV.items())], mx_body)

        # 2026-12-17: WISHES EDIT, link command 90, and WISHES NOTICE, 91 (csrc/livectl/wedit.c and the pages' own setters;
        # docs/design/live-control/wishes-edit.md; scripts/emu_wishes_edit.py): a host's SET queued by the MIDI task and applied
        # by the UI pass for every area (FILTER 2, ENV2, the FX 1/3 swaps and amounts, the insert slot, the send TYPEs and page
        # 2), read back as READ and as the page's own store, the refusals (a list open, a stale generation, bad arguments), a
        # drag's coalescing, the 91 push, no +Drive cell queued by 90 itself. Same stock-booted snapshot as livectl
        if "we_rx" in lay:
            wsnap = snap.parent / "ui1200M.snap"
            wdir = work / "wedit"
            wdir.mkdir(exist_ok=True)
            wcmd = [a.venv, "-u", "scripts/emu_wishes_edit.py", "--build", a.build, "--stock-image", a.stock,
                    "--snapshot", wsnap, "--json", wdir / "wedit.json"]

            def we_body(tdir):
                if not wsnap.exists() or pathlib.Path(f"{wsnap}.section_3_MAIN_OS.bin").exists():
                    return False, f"no stock-booted snapshot: {wsnap} is missing or has a section beside it (as the livectl step)"
                rc, out = run("wedit", wcmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.endswith("PASS"):
                    bad = "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)
                    return False, bad[-900:] or out[-900:]
                rep = json.loads((wdir / "wedit.json").read_text())
                return True, (f"{len(rep['rows'])} checks: every area's SET through the page's own setter or stock's setValue, "
                              f"READ, the refusals, a drag, the 91 push, no +Drive write; {rep['counters']}")[:800]
            later("wedit", "WISHES EDIT (90) and its notice (91): a host's FILTER 2, ENV2 / LFO 4, FX 1/3 swap and amount, INSERT and send FX edits applied by the UI pass through the pages' own setters and stock's setValue, READ, the refusals (a list open, a stale generation, bad arguments), the generations, no +Drive write (ColdFire)", "WISHES EDIT (ColdFire)", [wcmd, sorted(EMU_ENV.items())], we_body)

        # 2026-12-21: per-track FILL (csrc/livectl/tfill.c, tfill.S; docs/design/live-control/live-control.md "94 TRACK FILL";
        # scripts/emu_tfill.py): stock's trig condition test 0x401369cc and the UI's fill state called directly with every
        # combination of the global fill, the latched byte and ours; MIDI CC through stock's channel router (CC 15 on a track's
        # channel, AUTO, FX; CC 16 and CC 94 still stock's); the clears against stock's own clear / reset calls (STOP, a pattern
        # switch, [PAGE]); 94 TRACK FILL. The stock image's run (tfillref): CC 15 writes nothing for any stock machine type, and
        # the same stock behaviour, compared here. Same stock-booted snapshot as livectl
        if "tf_rx" in lay:
            tsnap = snap.parent / "ui1200M.snap"
            tfdir = work / "tfill"
            tfdir.mkdir(exist_ok=True)
            tfcmds = [[a.venv, "-u", "scripts/emu_tfill.py", "--build", a.build, "--stock-image", a.stock,
                       "--snapshot", tsnap, "--json", tfdir / f"{n}.json", *x] for n, x in (("tfill", []), ("tfillref", ["--stock"]))]

            def tf_body(tdir):
                if not tsnap.exists() or pathlib.Path(f"{tsnap}.section_3_MAIN_OS.bin").exists():
                    return False, f"no stock-booted snapshot: {tsnap} is missing or has a section beside it (as the livectl step)"
                res = {}
                for n, cmd in zip(("tfill", "tfillref"), tfcmds):
                    rc, out = run(n, cmd, logs, env=EMU_ENV, trace=tdir)
                    last = out.strip().splitlines()[-1] if out.strip() else ""
                    if rc != 0 or not last.endswith("PASS"):
                        bad = "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)
                        return False, f"{n}: " + (bad[-900:] or out[-900:])
                    res[n] = json.loads((tfdir / f"{n}.json").read_text())
                b, s_ = res["tfill"], res["tfillref"]
                why = []
                if [x for x in b["cond"] if x[3] == 0] != s_["cond"]:
                    why.append("the trig condition test with no byte of ours differs from stock's")
                zb = [[e["label"], any(arg == 0 for _, arg in e["calls"])] for e in b["clears"]]
                zs = [[e["label"], any(arg == 0 for _, arg in e["calls"])] for e in s_["clears"]]
                if zb != zs:
                    why.append(f"stock's clears with 0 differ: build {zb}, stock {zs}")
                if b["cc"]["cc16"] != s_["cc"]["cc16"] or b["cc"]["cc94"] != s_["cc"]["cc94"]:
                    why.append("CC 16 / CC 94 reach stock differently from the stock image")
                if why:
                    return False, "; ".join(why)
                return True, (f"{len(b['rows'])} + {len(s_['rows'])} checks: the condition test and the UI state for every "
                              f"combination, CC 15 per track / AUTO / FX, CC 16 and 94 as stock's, the clears as stock's "
                              f"{zs}, 94 TRACK FILL; CC 15 unused on 1.12 (control CC {s_['unused']['control']}); "
                              f"{b.get('counters')}")[:800]
            later("tfill", "per-track FILL: MIDI CC 15 on a track's channel and 94 TRACK FILL switch one track's fill; stock's trig condition test and the UI's fill state see it, STOP and a pattern switch clear it where stock clears its latched fill, [PAGE]'s release keeps it; CC 15 unused on stock 1.12, other CCs reach stock as before (ColdFire)", "per-track FILL (ColdFire)", [*tfcmds, sorted(EMU_ENV.items())], tf_body)

        # 2026-12-20: KIT, link command 92, and PRESET STORE, 93 (csrc/kitcmd/kitcmd.c; app/design/kit-preset-commands.md;
        # scripts/emu_kitcmd.py): a host's SAVE / LOAD of a kit (the project's pattern kits, the project modelled as saved in
        # slot 1, and the kit library) and SAVE of a preset, queued by the MIDI task and run by the UI pass through stock's own
        # routines, with the +Drive's every write logged: only the target's sectors, the round trips, every refusal (no write),
        # a library SAVE cut after k sectors, the notice box (never stock's SAY). Same stock-booted snapshot as livectl
        if "kc_rx" in lay:
            ksnap = snap.parent / "ui1200M.snap"
            kdir = work / "kitcmd"
            kdir.mkdir(exist_ok=True)
            kcmd = [a.venv, "-u", "scripts/emu_kitcmd.py", "--build", a.build, "--stock-image", a.stock,
                    "--snapshot", ksnap, "--json", kdir / "kitcmd.json"]

            def kc_body(tdir):
                if not ksnap.exists() or pathlib.Path(f"{ksnap}.section_3_MAIN_OS.bin").exists():
                    return False, f"no stock-booted snapshot: {ksnap} is missing or has a section beside it (as the livectl step)"
                rc, out = run("kitcmd", kcmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.endswith("PASS"):
                    bad = "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)
                    return False, bad[-900:] or out[-900:]
                rep = json.loads((kdir / "kitcmd.json").read_text())
                return True, (f"{len(rep['rows'])} checks: library and project kit SAVE / LOAD, preset SAVE, only the target's "
                              f"sectors, the refusals, a cut SAVE, the notice box; {rep['counters']}")[:800]
            later("kitcmd", "KIT (92) and PRESET STORE (93): a host's kit saves and loads (the project's pattern kits and the kit library) and preset saves run by the UI pass through stock's routines; only the target's +Drive sectors written, round trips, every refusal writing nothing, a SAVE cut after k sectors, our notice box (ColdFire)", "KIT / PRESET STORE (ColdFire)", [kcmd, sorted(EMU_ENV.items())], kc_body)

        # 6m. the working project's mirror (v0.81, QA 2026-12-02, docs/research/storage/poweron-restore.md): power-on
        # restores the active project from a RAM image dumped to flash at power-off, never from the
        # +Drive. A sound SAVE and LOAD disagree about comes back as a default FM TONE. Here: the
        # live project serialised, 32 sounds given every type, restored by stock's own restore,
        # serialised again: every type back, no default constructor. Controls: stock with -1..4
        # (must pass), stock's LOAD bound with our types (must fail: the step can see a loss)
        mdir = work / "mirror"
        mdir.mkdir(exist_ok=True)
        # up085 (1.12): as the jump step, one snapshot that booted stock (ui1200M, no section beside it), the build
        # installed over it; the per-build ui800M booted the build, and reverted to stock (--stock) its UI state calls
        # into the build's C chunk
        msnap = snap.parent / "ui1200M.snap"
        if not msnap.exists() or pathlib.Path(f"{msnap}.section_3_MAIN_OS.bin").exists():
            msnap = snap
        mruns = [("build", "roundtrip", False, []), ("stock", "roundtrip", True, []),
                 ("negative", "roundtrip", True, ["--types-last", "20"]),
                 ("type", "type", False, []), ("type-stock", "type", True, []),
                 ("type-negative", "type", True, ["--block-save"])]
        mcmds = [[a.venv, "-u", "scripts/emu_mirror.py", "--scenario", sc, "--build", bdir, "--snapshot", msnap,
                  "--png-dir", mdir / nm, "--json", mdir / f"{nm}.json"] + (["--stock"] if st else []) + extra
                 for nm, sc, st, extra in mruns]

        def mirror_body(tdir):
            res = {}
            for (nm, _sc, _st, _x), cmd in zip(mruns, mcmds):
                rc, out = run(f"mirror {nm}", cmd, logs, env=EMU_ENV, trace=tdir)
                got = re.findall(r"^emu_mirror \w+: (\{.*\})$", out, re.M)
                if not got:
                    return False, f"{nm}: no result (rc {rc}): {out[-600:]}"
                res[nm] = json.loads(got[-1])
                if res[nm].get("faults"):
                    return False, f"{nm}: faults {res[nm]['faults']}"
            b, s0, neg = res["build"], res["stock"], res["negative"]
            why = []
            if not s0.get("ok"):
                why.append(f"stock control failed: {s0.get('bad')[:3]} defaults {s0.get('defaults')}")
            if neg.get("ok") or not neg.get("bad"):
                why.append("negative control passed: the step cannot see a type lost by LOAD")
            if not b.get("ok"):
                why.append(f"types lost: {b.get('bad')[:4]}, defaults {b.get('defaults')}, "
                           f"restore {b.get('restore_ok')}, converted {b.get('converted')}, kits {b.get('kits')}")
            wide = [0x80, 0xBF, 0xC0, 0xC1, 0xFE]       # 2026-12-18: wide machine types' bytes (emu_mirror.py WIDE)
            if b.get("types") != list(range(-1, b.get("types_last", -2) + 1)) + wide:
                why.append(f"not every type tried: {b.get('types')}")
            t, ts, tn = res["type"], res["type-stock"], res["type-negative"]
            if not ts.get("ok"):
                why.append(f"type: stock control failed: changed {ts.get('changed')}")
            if tn.get("ok") or tn.get("changed"):
                why.append("type: negative control passed: the step cannot see a type that never reaches the mirror")
            if not t.get("ok"):
                why.append(f"type: MACHINE SEL's commit did not reach the mirror: plan {t.get('plan')}, "
                           f"changed {t.get('changed')}, held {t.get('held')}")
            return not why, ("; ".join(why) if why else
                             f"{len(b['types'])} types (-1..{b['types_last']} and {len(wide)} wide types' bytes) on {b.get('sounds', 32)} sounds: serialised, restored "
                             "by stock's restore, serialised again: every type back, version 3, kits version 4 and "
                             f"tail magic, 0 default constructors; stock -1..4 the same; stock's bound with ours loses "
                             f"{len(neg['bad'])} (the step sees a loss); MACHINE SEL's commit of types {[ty for _, ty in t['plan']]} "
                             f"reaches the active kit's record (kit {t['kits_changed']}) and nothing else, as stock's "
                             "does; with the mirror's SAVE job stopped it does not (the step sees it)")
        later("mirror", "the working project's mirror: every machine type through SAVE and LOAD (ColdFire)", "the working project's mirror: every machine type through SAVE and LOAD (ColdFire)",
              [*mcmds, sorted(EMU_ENV.items())], mirror_body)

        # 6s. parameter slides (docs/design/modulation/slides.md, scripts/emu_slides.py): on the ColdFire, a trig's
        # locks applied as the frame ISR's note block applies them, then the real frame ISR every
        # frame: with SLIDE on, FILTER FREQ and FM TONE's FDBK ramp to the trig's locks over SLEN,
        # exact per frame, and land on them; a knob, a tempo change, a trigless lock, a retrig,
        # a new sound, a trig with no p-lock; the lock table's SAVE/LOAD and step clear. With
        # SLIDE off, and for every lock table, the same as stock 1.11 byte for byte: every frame's
        # smoother state and output arrays (the emulator's own EMAC, and the instrument's
        # arithmetic), what SAVE stores and LOAD restores, and stock skipping our records.
        # v0.40: copy and paste through the panel (track copy/clear/paste, trig copy/paste) carry
        # SLD/SLEN exactly as the track's stock lock beside them (both fail on v0.39's code)
        # v0.40 review (scripts/emu_slides_paths.py): every hooked paste site driven and counted --
        # shift right/left, track paste and its UNDO, page copy/paste and its UNDO, page autocopy
        # on lengthening -- each against the whole lock table; slot 80 (shift and autocopy treat
        # our records as stock's): the same routines with and without our records make the same
        # writes outside them, from the same memory, and never touch the sound; a track and a trig
        # paste on a nearly full lock table keep every stock lock (939cbc42 dropped two)
        # v0.40 (a user's report): a trig with a stock p-lock on a sample machine's SAMP (ONESHOT)
        # and on SLICE's SLCE, through stock's builder and applier and the real frame ISR (with
        # smp_mod_apply): the frame's word, played through the DSP's model, is exactly the locked
        # sample / slice, with the track's value on two others; unlocked trigs the track's (v0.39:
        # the lock was a scaled offset from the track's value)
        if "sl_smooth" in lay:
            # 2026-11-14 (the 1.12 gate's blind spots): both runs from a snapshot that booted stock (ui1200M, no
            # section beside it) when there is one, as the jump step: 1.12's per-build snapshot booted THIS build,
            # and reverted to stock (--stock) its UI composed no frame (no TRIG page 2 to compare)
            ssnap = snap.parent / "ui1200M.snap"
            if not ssnap.exists() or pathlib.Path(f"{ssnap}.section_3_MAIN_OS.bin").exists():
                ssnap = snap
            sl_cmds = [[a.venv, "-u", "scripts/emu_slides.py", "--build", bdir, "--snapshot", ssnap,
                        "--json", work / f"slides-{k}.json",
                        *(["--stock"] if k == "stock" else ["--png-dir", work / "slides-png"])]
                       for k in ("build", "stock")]

            def sl_body(tdir):
                outs = []
                for k, cmd in zip(("build", "stock"), sl_cmds):
                    rc, out = run(f"slides {k}", cmd, logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or "PASS" not in out.strip().splitlines()[-1]:
                        return False, f"{k}: " + out[-800:]
                    outs.append(json.loads((work / f"slides-{k}.json").read_text()))
                b, s = outs
                same = [k for k in ("plain_stored_sha", "plain_loaded_sha",
                                    "ours_loaded_rest_sha") if b.get(k) != s.get(k)]
                if same or not s.get("stock_skips_ours"):
                    return False, f"differs from stock: {same or 'stock did not skip ids 200/201'}"
                # 2026-11-20 (the User): SLIDE off, every frame's STATE and OUT as stock's, word for word, but for the
                # one declared difference: half-rate LFOs' cells off their voice's turn (scripts/slides_stock.py). A
                # build without half-rate is compared exactly. A negative control: a STATE word, a word no LFO
                # writes, and an LFO cell on its voice's turn, each changed in stock's own frames, must fail
                held = {}
                for k in ("off_shas_emac", "off_shas"):
                    turns = b.get(f"{k}_turns")
                    if b.get(k) == s.get(k) and turns is None:
                        continue                        # no half-rate: equal, word for word
                    if not b.get(f"{k}_frames") or not s.get(f"{k}_frames"):
                        return False, f"differs from stock: {k} (no frames to compare)"
                    bad, summary = slides_stock.compare(b[f"{k}_frames"], s[f"{k}_frames"], turns)
                    if bad:
                        return False, f"differs from stock: {k}, {len(bad)} words not declared, e.g. {bad[:3]}"
                    if turns is not None:
                        wrong = slides_stock.negative_control(s[f"{k}_frames"], turns)
                        if wrong:
                            return False, f"the stock comparison's negative control ({k}): {wrong}"
                        held[k] = summary
                # v0.40: TRIG page 2, our two places (x 21..71, the bottom 25 rows) aside, is
                # stock 1.11's page pixel for pixel
                fb, fs = b.get("trig2_frame"), s.get("trig2_frame")
                if not fb or not fs:
                    return False, "TRIG page 2: no frame from the build or stock"
                fb, fs = bytes.fromhex(fb), bytes.fromhex(fs)

                def lit(buf):
                    return {(x, y) for x in range(128) for y in range(64)
                            if (buf[(7 - (y // 8)) + 8 * x] >> (y % 8)) & 1}
                ours = lambda p: 21 <= p[0] <= 71 and p[1] >= 39          # noqa: E731
                diff = {p for p in lit(fb) ^ lit(fs) if not ours(p)}
                if diff:
                    return False, f"TRIG page 2 differs from stock's outside SLD/SLEN: {len(diff)} pixels, e.g. {sorted(diff)[:4]}"
                return True, (f"SLIDE on: FREQ and FDBK ramp over {b['expected_ramp_frames']} frames "
                              f"(1 step at {b['tempo_word_after_isr'] / 120:g} BPM), exact, landing on the "
                              f"locks; {len(b['checks'])} checks; SLIDE off: {len(b['off_shas'])} frames' "
                              f"arrays and the lock table's SAVE/LOAD identical to stock 1.11"
                              + (f" (but the declared half-rate LFO cells off their voice's turn, {held}; the negative "
                                 f"control failing as it must)" if held else "") + "; the TRIG page's SLD/SLEN "
                              f"set through the panel, the held trig staying on after release; v0.40: track copy, "
                              f"clear and paste carry them exactly as the stock locks, trig copy/paste too, no "
                              f"SLD/SLEN value in a stock lock; v0.40 review: shift, page paste and both "
                              f"UNDOs, autocopy driven (site hits {b.get('paths_hits')}), slot 80 harmless, "
                              f"a paste on a full table keeps every stock lock; v0.40: a SAMP and a SLCE p-lock play their own sample and "
                              f"slice whatever the track's (SAMP 10 and slice 7 over SAMP 2/5, slice 2/5); "
                              f"v0.40: SLD drawn as stock's RTRG and SLEN as "
                              f"stock's LEN pixel for pixel (off/on, unlocked/locked), the page otherwise "
                              f"stock's")
            later("slides", "parameter slides (ColdFire)", "parameter slides (ColdFire)",
                  [*sl_cmds, sorted(EMU_ENV.items())], sl_body)

        # v0.49 FLEX (docs/design/sampling/flex-design.md), on BOUNCE's type 17: replaces v0.48's bouncegone and keeps
        # its other checks (SAMP never glides, the RECORDER's CHAN knob and FILE NAME keys, the
        # Monomachine's TUNE). Always run: not keyed to a symbol, so it can never drop out unseen
        fc_js = work / "flexcore.json"
        fc_cmd = [a.venv, "-u", "scripts/emu_flexcore.py", "--build", bdir, "--snapshot", snap,
                  "--json", fc_js, "--png-dir", work / "flexcore"]

        def fc_body(tdir):
            rc, out = run("flex core", fc_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-900:]
            return True, (f"{last[6:]}: recorder trigs and a slide through SAVE/LOAD byte for byte; the buffers on "
                          f"with a directory, a manual recording kept clear of a buffer's plan; over two passes "
                          f"the trig fires each pass and the one-shot once (then spent), each a take sent to the "
                          f"DSP, the voice on buffer 1; ARM OFF fires nothing; v0.86 the Octatrack's one-shots (one take "
                          f"spends every one-shot of the track, in every pattern; YES YES and a project change "
                          f"re-arm) and a trig restarting its buffer's running take; the LED site ours; record 244 BUF "
                          f"on FLEX only; FUNC + VOICE opens FLEX REC, its LEDs the trigs; SAMP never glides; "
                          f"CHAN, FILE NAME; the Monomachine's TUNE")
        later("flexcore", "FLEX on the ColdFire: recorder trigs, ARM, the panel, an older BOUNCE track's trigs (ColdFire)",
              "FLEX on the ColdFire: recorder trigs, ARM, the panel, an older BOUNCE track's trigs (ColdFire)",
              [fc_cmd, sorted(EMU_ENV.items())], fc_body)

        # v0.48 (owner, 2026-11-09): no text outside its place, every value of a control at one
        # place and size: the RECORDER in every state of its centre box and R.LEN through its values
        rx_js = work / "rectext.json"
        rx_cmd = [a.venv, "-u", "scripts/emu_rectext.py", "--build", bdir, "--snapshot", snap,
                  "--json", rx_js, "--png-dir", work / "rectext"]

        def rx_body(tdir):
            rc, out = run("recorder text", rx_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-900:]
            return True, (f"{last[6:]}: every centre-box message of the RECORDER inside its box (no "
                          f"pixel in the gutters, the border untouched), R.LEN's MAX and step counts on "
                          f"one line inside their column")
        later("rectext", "RECORDER text inside its places, every state and R.LEN value (ColdFire)",
              "RECORDER text inside its places, every state and R.LEN value (ColdFire)",
              [rx_cmd, sorted(EMU_ENV.items())], rx_body)

        # v0.48 (owner, 2026-11-09: "chromatic view is gone after REC grid mode ... i wish it
        # [persisted], across all tracks and machine types"). KEYBOARD's state is the long at
        # 0x42432a99 in this snapshot (the keyboard object's +56: 0x40047088 toggles it,
        # 0x4004702e sets it; found with --access). KEYBOARD on; RECORD (grid recording on):
        # off, as stock; RECORD again (off): on again (stock left it off); to track 2 (made an
        # ONESHOT) with TRK + [TRIG 3]: still on; RECORD twice there: on; KEYBOARD off; RECORD
        # twice: still off (nothing given back that was not taken)
        from dnfw.sampler import machines as SMk        # noqa: PLC0415
        KB = "mem:0x42432a99:4"
        kb_steps = ["wait:6", KB, "tap:18", "wait:8", KB, "tap:19", "wait:8", KB, "tap:19", "wait:8", KB,
                    f"poke:{0x4210D08C + 52 + 1163 * 2 + 0xDE:#x}:{SMk.TYPE_OF['ONESHOT']:02x}",
                    "press:16", "wait:2", "tap:27", "wait:2", "release:16", "wait:8", KB,
                    "tap:19", "wait:8", KB, "tap:19", "wait:8", KB,
                    "tap:18", "wait:8", KB, "tap:19", "wait:8", KB, "tap:19", "wait:8", KB, "png:end"]
        kb_js = work / "kbrec.json"
        kb_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                  "--snapshot", snap, "--steps", ",".join(kb_steps), "--png-dir", work / "kbrec", "--json", kb_js]
        KB_WANT = [0, 1, 0, 1, 1, 0, 1, 0, 0, 0]

        def kb_body(tdir):
            rc, out = run("keyboard rec", kb_cmd, logs, env=EMU_ENV, trace=tdir)
            if rc != 0 or not kb_js.exists():
                return False, out[-900:]
            got = [int(v, 16) for v in json.loads(kb_js.read_text())["memory"].values()]
            if got != KB_WANT:
                return False, f"KEYBOARD's word {got}, wanted {KB_WANT}"
            return True, ("KEYBOARD on; RECORD (grid recording): off as stock; RECORD again: on again; on "
                          "another track, an ONESHOT: still on, and through RECORD twice; KEYBOARD off: "
                          "RECORD twice leaves it off")
        later("kbrec", "KEYBOARD kept through grid recording (ColdFire)",
              "KEYBOARD kept through grid recording (ColdFire)", [kb_cmd, sorted(EMU_ENV.items())], kb_body)

        # v0.64 KEYBOARD HOLD (docs/design/ui/kbhold.md; csrc/sampler/rec.c smp_ui_pop, jump.c): PTN held +
        # KEYBOARD turns HOLD on and off: stock's own sustain (MIDI CC 64's 0x4012702a) on all 16
        # tracks. The screens first (after the harness's own ISR entry, frame:, the panel's
        # picture stops following the UI: measured): KB HOLD ON / OFF on the PTN view's line
        # (10 waits after the tap: measured), the PTN view up while PTN is held and closed at its
        # release (left open, the next [TRIG] picked a pattern: measured), KEYBOARD left on,
        # DIRECT JUMP's setting untouched. Then the ISR's frame (bytes 0x22..0x25: the trig and
        # release masks): [TRIG 1] held BEFORE HOLD comes on, let go after: no release (a note
        # already playing is latched); [TRIG 5] played and let go: held too; MIDI in: a note-off
        # on channel 1 (track 1's), through stock's MIDI note-off entry 0x40121d8e, is kept in
        # track 1's sustain list; HOLD off: both voices released, every sustain off, every list
        # empty. Negative controls: HOLD off, a MIDI note-off is not kept and [TRIG 1] let go is
        # released at once
        if "kh_on" in lay:
            HL = {n: lay[n] for n in ("kh_on", "kh_close", "jmp_on", "wr_screen_obj")}
            SUS, LISTS, MSG = 0x445FF6E0, 0x445FF6F0, 0x46A08000
            hw = f"walk:{HL['wr_screen_obj']:#x}"
            combo = ["press:23", "wait:10", "tap:18", "wait:10", "release:23", "wait:10"]
            midi = [f"poke:{MSG:#x}:803c40", f"call:0x40121d8e:{MSG:#x}", f"mem:{LISTS:#x}:8"]
            state = [f"mem:{HL['kh_on']:#x}:4", f"mem:{SUS:#x}:16"]
            hs = ["wait:6", "tap:18", "wait:6", f"mem:{HL['jmp_on']:#x}:4", "png:before",
                  "press:23", "wait:10", hw, "tap:18", "wait:10", "png:holdon", "release:23", "wait:10", hw,
                  "press:23", "wait:10", hw, "tap:18", "wait:10", "png:holdoff", "release:23", "wait:10", hw,
                  "press:25", "wait:4", "frame:p1", *combo, *state,
                  "release:25", "wait:4", "frame:r1",
                  "press:29", "wait:4", "frame:p5", "release:29", "wait:4", "frame:r5", *midi,
                  *combo, "frame:off", *state, f"mem:{LISTS:#x}:128", *midi,
                  "press:25", "wait:4", "frame:q1", "release:25", "wait:4", "frame:qr1",
                  f"mem:{HL['kh_close']:#x}:4", f"mem:{HL['jmp_on']:#x}:4", "mem:0x42432a99:4"]
            kh_js = work / "kbhold.json"
            kh_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(hs), "--png-dir", work / "kbhold", "--json", kh_js]

            def kh_body(tdir):
                rc, out = run("keyboard hold", kh_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not kh_js.exists():
                    return False, out[-900:]
                r = json.loads(kh_js.read_text())
                mem = list(r["memory"].items())
                walks = [v for k, v in mem if k.startswith("walk")]
                v = [bytes.fromhex(x) for k, x in mem if not k.startswith("walk")]
                if len(v) != 11:
                    return False, f"{len(v)} memory reads, wanted 11"
                u = lambda b: int.from_bytes(b, "big")                  # noqa: E731
                fr = {}
                for f in ("p1", "r1", "p5", "r5", "off", "q1", "qr1"):
                    b = pathlib.Path(r["frames"][f]["file"]).read_bytes()
                    fr[f] = struct.unpack(">2H", b[0x22:0x26])            # (trig, release)
                shots = {n: pathlib.Path(r["screens"][n]).read_bytes() if n in r["screens"] else b""
                         for n in ("before", "holdon", "holdoff")}
                ptn = "40200cd4"                                   # the PTN view's class on 1.12 (jump.c PTN_VIEW_VT)
                t1, t5, tq = fr["p1"][0], fr["p5"][0], fr["q1"][0]
                facts = {
                    "PTN + KEYBOARD: the PTN view up while PTN is held, closed at its release, both times":
                        len(walks) == 4 and ptn in walks[0] and ptn not in walks[1] and ptn in walks[2]
                        and ptn not in walks[3],
                    "KB HOLD ON / OFF on the PTN view's line (each screen its own)":
                        all(shots.values()) and len(set(shots.values())) == 3,
                    "HOLD on: stock's sustain on all 16 tracks": u(v[1]) == 1 and v[2] == b"\x01" * 16,
                    "a note already held when HOLD came on is latched when let go":
                        t1 and fr["p1"][1] == 0 and fr["r1"] == (0, 0),
                    "a note played while HOLD is on is held too": t5 and t5 != t1 and fr["r5"] == (0, 0),
                    "MIDI in: a note-off on track 1's channel is kept in its sustain list": u(v[3][:4]) != 0,
                    "HOLD off: every held voice released, every sustain off, every list empty":
                        fr["off"] == (0, t1 | t5) and u(v[4]) == 0 and v[5] == bytes(16) and v[6] == bytes(128),
                    "negative control: HOLD off, a MIDI note-off is not kept": u(v[7][:4]) == 0,
                    "negative control: HOLD off, a key let go is released at once":
                        tq and fr["q1"][1] == 0 and fr["qr1"] == (0, tq),
                    "KEYBOARD left on; DIRECT JUMP's setting untouched; nothing pending":
                        u(v[10]) == 1 and v[9] == v[0] and u(v[8]) == 0,
                }
                good = all(facts.values())
                return good, ("PTN + KEYBOARD turns stock's sustain on and off on every track (KEYBOARD and DIRECT "
                              "JUMP untouched, the PTN view closed, the message shown); a note already held is "
                              "latched, a new one held, a MIDI note-off kept; HOLD off releases all; off, keys and "
                              "MIDI release as stock's" if good else
                              json.dumps({k: x for k, x in facts.items() if not x}) + f" frames={fr} "
                              f"mem={[x.hex()[:40] for x in v]} walks={walks}")
            later("kbhold", "KEYBOARD HOLD: PTN + KEYBOARD, held notes, chords, release (ColdFire)",
                  "KEYBOARD HOLD: PTN + KEYBOARD, held notes, chords, release (ColdFire)",
                  [kh_cmd, sorted(EMU_ENV.items())], kh_body)

        # v0.67: the arpeggiator on MIDI tracks (the midiarp mod from upstream, Angel Linares's
        # dn2_firmware_explore: tested on his unit 2026-09-17 as arp-midi-play4; docs/design/ui/midiarp.md). Three runs, KEYBOARD on, [TRIG 1] held then let go, a frame
        # after each: track 1 MIDI (the kit's synth/MIDI mask, kit + 0x5cda, bit 0) with the arp on (its
        # sound's MODE, + 0x15f, UP): the key goes the synth road (the voice starter 0x4013801c, never the
        # MIDI sender 0x4012bb90), through the key gate; the ISR's voice trigger reaches the hook that
        # turns the note into a MIDI record (0x402d0c1c), and the engine's voice trigger (0x400db688) is
        # never called for it. (The ISR still sets the voice slot's note-on bit after the hook, stock code
        # past it, measured here: on upstream's unit a MIDI track's slot made no sound, heard 2026-09-17 with
        # arp-midi-diag, which also called the stock trigger; docs/design/ui/midiarp.md.)
        # Negative controls: the same MIDI track, arp off: the MIDI sender, as stock, never the starter;
        # a synth track (arp off): the starter and a voice in the frame, as stock
        if "kh_on" in lay:
            from dnfw.mods import midiarp as MAg      # noqa: PLC0415
            kit_ = 0x4210D08C                         # (1.12 addresses here: port_os112, the v0.67.1 merge)
            ma_mask, ma_mode = kit_ + 0x5CDA, kit_ + 52 + 0x15F
            ma_cnt = {"starter": 0x4013801C, "sender": 0x4012BB90, "keygate": 0x402D0BD4,
                      "seqgate": 0x402D0BA4, "trighook": 0x402D0C1C, "vtrig": 0x400DB688}
            ma_runs = {}
            for nm, mask, mode in (("midi_arp", "0001", "01"), ("midi_off", "0001", "00"), ("synth_arp", "0000", "00")):
                js_ = work / f"midiarp_{nm}.json"
                st_ = ["wait:6", f"mem:{ma_mask:#x}:2", f"poke:{ma_mask:#x}:{mask}", f"poke:{ma_mode:#x}:{mode}", "sync",
                       "tap:18", "wait:6", "press:25", "wait:4", "frame:p", "wait:2", "frame:p2",
                       "release:25", "wait:4", "frame:r", f"mem:{ma_mask:#x}:2", f"mem:{ma_mode:#x}:1"]
                cmd_ = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                        "--snapshot", snap, "--steps", ",".join(st_), "--json", js_]
                for va in ma_cnt.values():
                    cmd_ += ["--count", hex(va)]
                ma_runs[nm] = (cmd_, js_)

            def ma_body(tdir):
                res = {}
                for nm, (cmd_, js_) in ma_runs.items():
                    rc, out = run(f"midiarp {nm}", cmd_, logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not js_.exists():
                        return False, f"{nm}: " + out[-700:]
                    r = json.loads(js_.read_text())
                    c = {k: r["counts"].get(f"{va:#010x}", 0) for k, va in ma_cnt.items()}
                    fr = {}
                    for f in ("p", "p2", "r"):
                        b = pathlib.Path(r["frames"][f]["file"]).read_bytes()
                        fr[f] = struct.unpack(">2H", b[0x22:0x26])
                    mem = [bytes.fromhex(x) for x in r["memory"].values()]
                    res[nm] = {"counts": c, "frames": fr, "mem": [m.hex() for m in mem]}
                A, B, C = res["midi_arp"], res["midi_off"], res["synth_arp"]
                trig = lambda x: x["frames"]["p"][0] | x["frames"]["p2"][0]     # noqa: E731
                facts = {
                    "the build carries midiarp's edits (its cave's N.LEN lookup included)": bool(MAg.SPEC["edits"]),
                    "the pokes took: track 1 MIDI (mask bit 0) and its arp MODE as set, every run":
                        all(int(x["mem"][1], 16) & 1 == (nm != "synth_arp") for nm, x in res.items())
                        and A["mem"][2] == "01" and B["mem"][2] == "00",
                    "MIDI track, arp on: the key down and up go the synth road (the voice starter), through the "
                    "key gate, never the MIDI sender":
                        A["counts"]["starter"] >= 2 and A["counts"]["sender"] == 0 and A["counts"]["keygate"] >= 2,
                    "MIDI track, arp on: the ISR's voice trigger reaches the MIDI-record hook, and the engine's "
                    "voice trigger is never called for it":
                        A["counts"]["trighook"] >= 1 and A["counts"]["vtrig"] == 0,
                    "negative control, MIDI track with the arp off: the MIDI sender, as stock, never the starter":
                        B["counts"]["sender"] >= 2 and B["counts"]["starter"] == 0,
                    "negative control, a synth track (arp off): the voice starter and a voice, as stock":
                        C["counts"]["starter"] >= 2 and C["counts"]["sender"] == 0 and trig(C) != 0
                        and C["counts"]["vtrig"] >= 1 and C["counts"]["trighook"] >= 1,
                }
                good = all(facts.values())
                return good, ("the arp on a MIDI track: menu-free routing checked on the key forks (synth road with "
                              "the arp on, MIDI sender with it off), the ISR's voice trigger turned into a MIDI record "
                              "with no voice; a synth track as stock" if good else
                              json.dumps({k: x for k, x in facts.items() if not x}) + " " + json.dumps(res)[:1500])
            later("midiarp", "the arp on MIDI tracks (ColdFire)", "the arp on MIDI tracks (ColdFire)",
                  [cmd_ for cmd_, _ in ma_runs.values()] + [sorted(EMU_ENV.items())], ma_body)

        # v0.70: w-winter's arpscale and degreetranspose (upstream, src/dnfw/mods/inkey.py, docs/design/ui/inkey.md).
        # On 1.12 (the v0.70 merge, port_os112): the pattern 0x4121998C, its pointer 0x42c5b9a0, the kit 0x4210D08C;
        # the arp step's tail and exit are at the same addresses as on 1.11.
        # The snapshot's playing pattern (L = *0x42c5b9a0, checked) set to C IONIAN (header SCALE, MODE,
        # ROOT 0, the per-track switch 0); [KEYBOARD], TRIG 11 held (E4 in C major). The arp: track 1's
        # MODE UP, its 16 offsets 0,2,2,-1,... with the audio ISR at its real rate, so the arp steps;
        # at the step's tail (0x4002a390: d0 the held note, d1 12 x its octave, d2 the offset) and at
        # its return (0x4002a39c, d0 the note played): ARP OFS IN SCALE on, each note is the held one
        # moved d2 degrees of C major (+ d1), E4 + 2 = G4, where stock plays F#4; off, stock's sum.
        # Degrees: the track's byte +1187 (bits 2..5) set to +2 in the playback copy, E4 plays G4; at
        # 0 E4; with SCALE CHROMATIC +2 moves 2 semitones (F#4). (The [KEYBOARD] + [FUNC] + [+] keys
        # are not driven here: [+] does not reach the transpose handler in this emulator, stock's
        # [TRK] + [+] neither; w-winter's unit, upstream docs/guides/process/flashing.md, 2026-10-12..14)
        if "kh_on" in lay:
            from dnfw.mods import inkey as IKg        # noqa: PLC0415
            ik_L, ik_flag = 0x4121998C, IKg.FLAG
            ik_hdr, ik_trk = ik_L + 0x1DD40, ik_L + 1187
            ik_sound = 0x4210D08C + 52
            ik_offs = [0, 2, 2, -1, 3, -2, 7, -7, 1, 4, -3, 5, 0, -8, 9, -1]
            base_pokes = [f"poke:{ik_sound + 0x15F:#x}:01", f"poke:{ik_sound + 355:#x}:0fffff",
                          f"poke:{ik_sound + 358:#x}:" + bytes(o & 0xFF for o in ik_offs).hex()]

            def ik_scale(sc):
                return [f"poke:{ik_hdr + 29:#x}:{sc:02x}0000", f"poke:{ik_hdr + 33:#x}:00"]
            ik_runs = {}
            for nm, flag in (("arp_on", 1), ("arp_off", 0)):
                st_ = (["wait:6", "mem:0x42c5b9a0:4", f"poke:{ik_flag:#x}:{flag:02x}"] + base_pokes + ik_scale(0)
                       + ["sync", "tap:18", "wait:6", "press:35", "wait:150", "release:35", "wait:4"])
                ik_runs[nm] = st_, ["--isr-frame", "75000", "--regs-at", "0x4002a390", "--regs-at", "0x4002a39c"]
            for nm, deg, sc in (("deg2", 0x08, 0), ("deg0", 0x00, 0), ("deg2_chromatic", 0x08, 0xFF)):
                st_ = (["wait:6", "mem:0x42c5b9a0:4", f"mem:{ik_trk:#x}:1", f"poke:{ik_trk:#x}:{deg:02x}"] + ik_scale(sc)
                       + ["sync", "tap:18", "wait:6", "press:35", "wait:4", "frame:p"])
                ik_runs[nm] = st_, []
            # (2026-11-23, the User's condition for the guard at 0x400269e2: a PARA chord on a degree-transposed track
            # sounds every note, moved in key) track 1 ANALOG 2 (51) with PARA ON (MOD 3), C IONIAN, C4 E4 G4 held as a
            # chord (trigs 9, 11, 13 = 33, 35, 37, each kept down); at +2 degrees and at 0 (the control)
            ik_para = [f"poke:{ik_sound + 0xDE:#x}:33", f"poke:{ik_sound + 20 + 2 * 37:#x}:0300"]
            for nm, deg in (("para_deg2", 0x08), ("para_deg0", 0x00)):
                st_ = (["wait:6", "mem:0x42c5b9a0:4", f"mem:{ik_trk:#x}:1", f"poke:{ik_trk:#x}:{deg:02x}"] + ik_scale(0)
                       + ik_para + ["sync", "tap:18", "wait:6", "presskeep:33", "wait:4", "presskeep:35", "wait:4",
                                    "presskeep:37", "wait:4", "frame:p"])
                ik_runs[nm] = st_, []
            ik_cmds = {}
            for nm, (st_, extra) in ik_runs.items():
                js_ = work / f"inkey_{nm}.json"
                ik_cmds[nm] = ([a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                                "--snapshot", snap, "--steps", ",".join(st_), "--json", js_] + extra, js_)

            def ik_major(held, k):
                """HELD moved K degrees of C IONIAN (upstream's rule: a note off the scale goes to the
                nearest scale note, the lower on a tie, first)"""
                semis = [0, 2, 4, 5, 7, 9, 11]
                if k == 0:
                    return held
                o, pc = divmod(held, 12)
                while pc not in semis:
                    pc -= 1
                d = o * 7 + semis.index(pc) + k
                return 12 * (d // 7) + semis[d % 7]

            def ik_body(tdir):
                res = {}
                for nm, (cmd_, js_) in ik_cmds.items():
                    rc, out = run(f"inkey {nm}", cmd_, logs, env=EMU_ENV, trace=tdir)
                    if rc != 0 or not js_.exists():
                        return False, f"{nm}: " + out[-700:]
                    r = json.loads(js_.read_text())
                    L_ = int(r["memory"]["0x42c5b9a0"], 16)
                    if nm.startswith("arp"):
                        s8 = lambda v: v - (1 << 32) if v >> 31 else v        # noqa: E731
                        pre = [(int(x["D0"], 16), int(x["D1"], 16), s8(int(x["D2"], 16)))
                               for x in r["regs_at"].get("0x4002a390", [])]
                        post = [int(x["D0"], 16) for x in r["regs_at"].get("0x4002a39c", [])]
                        res[nm] = {"L": L_, "pre": pre, "post": post}
                    else:
                        b = pathlib.Path(r["frames"]["p"]["file"]).read_bytes()
                        trig = struct.unpack(">H", b[34:36])[0]
                        res[nm] = {"L": L_, "notes": [b[2 + 2 * v] for v in range(16) if trig >> v & 1]}
                        if nm.startswith("para"):
                            # each PARA voice's row (csrc/para/one.c pv_out into the smoother's output 0x800068E4, the
                            # harness's p.mirror_be.bin: words 17 + 50 + 101 v): its chord
                            # live (0x8000 | seq << 8 | the leader's note as played into the allocator), each place
                            # (offset from that note, held 0x100, sounding 0x200, used 0x400); the DSP plays each
                            # sounding place at the voice's pitch (word 1 + v's high byte) + its offset
                            chords = []
                            mb = pathlib.Path(r["frames"]["p"]["file"].replace(".frame_be.bin", ".mirror_be.bin")).read_bytes()
                            for v in range(16):
                                o = [struct.unpack_from(">H", mb, 2 * (17 + 50 + 101 * v + k))[0] for k in range(12)]
                                if o[0] & 0x8000:
                                    offs = [((x & 0xFF) ^ 0x80) - 0x80 for x in o[1:11] if x & 0x400 and x & 0x200]
                                    chords.append({"voice": v, "pitch": b[2 + 2 * v], "lead": o[0] & 0x7F,
                                                   "plays": sorted(b[2 + 2 * v] + d for d in offs)})
                            res[nm]["chords"] = chords
                on, off = res["arp_on"], res["arp_off"]
                facts = {
                    "the snapshot's playing pattern is where the pokes went (L = *0x42c5b9a0)":
                        all(x["L"] == ik_L for x in res.values()),
                    "the arp stepped: at least three steps, one with a nonzero offset, every step returned":
                        all(len(x["pre"]) >= 3 and len(x["pre"]) == len(x["post"])
                            and any(k for _, _, k in x["pre"]) for x in (on, off)),
                    "ARP OFS IN SCALE on: each note the held one moved its offset in degrees of C major "
                    "(E4 + 2 = G4)":
                        all(n == ik_major(h, k) + o for (h, o, k), n in zip(on["pre"], on["post"]))
                        and 67 in on["post"],
                    "ARP OFS IN SCALE off: stock's sum, in semitones (E4 + 2 = F#4)":
                        all(n == h + o + k for (h, o, k), n in zip(off["pre"], off["post"])) and 66 in off["post"],
                    "+2 degrees on track 1: E4 plays G4": res["deg2"]["notes"] == [67],
                    "0 degrees: E4 plays E4 (the negative control)": res["deg0"]["notes"] == [64],
                    "+2 degrees with SCALE CHROMATIC: 2 semitones, F#4": res["deg2_chromatic"]["notes"] == [66],
                    "PARA chord C4 E4 G4 at 0 degrees: one voice plays C4 E4 G4 (the control)":
                        [c_["plays"] for c_ in res["para_deg0"]["chords"]] == [[60, 64, 67]],
                    "PARA chord C4 E4 G4 at +2 degrees: one voice plays every note moved in key, E4 G4 B4":
                        [c_["plays"] for c_ in res["para_deg2"]["chords"]] == [[64, 67, 71]],
                    "the build carries both mods' edits and code": bool(IKg.extents()) and len(IKg.chunks()) == 2,
                }
                good = all(facts.values())
                return good, ("arp offsets move by degrees with ARP OFS IN SCALE on and by semitones off; a track's "
                              "degrees move its notes in its scale, by semitones with none" if good else
                              json.dumps({k: v for k, v in facts.items() if not v}) + " " + json.dumps(res)[:1500])
            later("inkey", "the arp's offsets and the track's transpose in key: arpscale, degreetranspose (ColdFire)",
                  "the arp's offsets and the track's transpose in key: arpscale, degreetranspose (ColdFire)",
                  [c for c, _ in ik_cmds.values()] + [sorted(EMU_ENV.items())], ik_body)

        # v0.61: microtuning (csrc/sampler/tune.c, docs/design/ui/microtuning.md). The frame: tn_retune on 16
        # voices (voice 15 of no track), POOLE ROD12 at ROOT D with every track tuned but track 4:
        # each tuned voice its pitch class's offset, track 4's and voice 15's NOTE words as they
        # were (the negative controls), and 12-TET on every track: nothing moved. The UI: KB SETUP
        # (FUNC + KEYBOARD) draws TUNE in its empty H slot; H turned tunes this track (JUST MAJOR,
        # then JUST MINOR), pushed opens TUNING; A, B, C, D there; YES on a factory tuning stays,
        # on USER 8 opens EDIT, whose B moves the note's cents; NO, NO closes; FUNC + YES copies
        # FROM in. And on the main page (KB SETUP closed) H and its push are stock's: nothing of
        # ours moves (the negative control)
        if "tn_retune" in lay:
            from dnfw.waverider import tunings as TUg     # noqa: PLC0415
            L = {n: lay[n] for n in ("tn_retune", "tn_set", "tn_mask", "tn_cur", "tn_root", "tn_ui", "tn_user", "tn_opens")}
            scratch, vt_va = 0x46A08000, 0x80005308
            vtrack = "".join(f"{v if v < 15 else 0xFF:08x}" for v in range(16))
            words = [((60 + v) << 8) | 0x10 for v in range(16)]
            nw = "0000" + "".join(f"{w:04x}" for w in words)
            M = lambda n, k=4: f"mem:{L[n]:#x}:{k}"                       # noqa: E731
            ts = ["wait:3", f"poke:{vt_va:#x}:{vtrack}"]
            from dnfw.sampler import machines as SMt     # noqa: PLC0415
            ty5 = 0x4210D08C + 52 + 1163 * 5 + 0xDE      # track 6's machine (the snapshot's kit; 1.12: 0x4210D08C)
            for tun, mask in ((9, 0xFFFF & ~(1 << 3)), (0, 0xFFFF)):
                ts += [f"call:{L['tn_set']:#x}:{tun}:2:{mask}", f"poke:{scratch:#x}:{nw}",
                       f"call:{L['tn_retune']:#x}:{scratch:#x}", f"mem:{scratch:#x}:34"]
            # track 6 made a SLICE track: its voice never retuned (the note picks the slice)
            ts += [f"mem:{ty5:#x}:1", f"poke:{ty5:#x}:{SMt.TYPE_OF['SLICE']:02x}",
                   f"call:{L['tn_set']:#x}:9:2:{0xFFFF & ~(1 << 3)}", f"poke:{scratch:#x}:{nw}",
                   f"call:{L['tn_retune']:#x}:{scratch:#x}", f"mem:{scratch:#x}:34"]
            ts += [f"call:{L['tn_set']:#x}:0:0:0"]
            # the negative control first: the main page, H turned and pushed
            ts += ["spin:7:4", "wait:3", "tap:48", "wait:3", M("tn_mask"), M("tn_ui"), "png:main_h"]
            # dn2-wishes (2026-11-19): 30 M instructions (about 225 ms of the panel's clock, 1.1 M a tick, 121 ticks a
            # second), not 6 M (about 45 ms), before KB SETUP's first H turn: stock 1.12 sends no knob item for an
            # encoder turned that soon after the same encoder's push (the push of H on the main page above; measured on
            # stock 1.12's own snapshot: the turn reaches the encoder routine 0x4011FF0C, no item reaches the UI queue)
            # (2026-12-01) KB SETUP's H and TUNING's A are list popups (tune.c, popup.c): the first turn only opens the
            # list, then stock's SETTINGS rate (+30 eaten by the rest, +6 a row, the next two +6 eaten, +6 a row); the
            # trip to USER 8 is tn_set's (the list's own moves on A: the lists step)
            ts += ["press:17", "tap:18", "release:17", "wait:30", "png:kb0",
                   "spin:7:1", "wait:3", "spin:7:30", "wait:3",
                   "spin:7:6", "wait:3", M("tn_mask"), M("tn_cur"), "png:kb1",
                   "spin:7:6", "wait:3", "spin:7:6", "wait:3", "spin:7:6", "wait:3", M("tn_cur"),
                   "tap:48", "wait:3", M("tn_ui"), "png:tuning",
                   "spin:1:3", "wait:2", "spin:3:2", "wait:2", M("tn_root"), M("tn_mask"),
                   "tap:10", "wait:2", M("tn_ui"),
                   f"call:{L['tn_set']:#x}:{len(TUg.FACTORY) + TUg.USER_SLOTS - 1}:3:{0xFFFF}", "wait:2", M("tn_cur"),
                   "tap:10", "wait:2", M("tn_ui"), "png:edit",
                   "spin:1:4", "wait:2", M("tn_user", 192),
                   "spin:3:9", "wait:2", "press:17", "tap:10", "release:17", "wait:2", M("tn_user", 192), "png:edit2",
                   "tap:12", "wait:2", M("tn_ui"), "tap:12", "wait:3", M("tn_ui"), "png:closed"]
            tu_js = work / "tune.json"
            tu_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(ts), "--png-dir", work / "tune", "--json", tu_js]

            def tu_body(tdir):
                rc, out = run("microtuning", tu_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not tu_js.exists():
                    return False, out[-900:]
                r = json.loads(tu_js.read_text())
                mem = r["memory"]

                def seq(addr):
                    a_ = hex(addr)
                    ks = sorted((k for k in mem if k == a_ or k.startswith(a_ + "@")),
                                key=lambda k: int(k.split("@")[1]) if "@" in k else -1)
                    return [bytes.fromhex(mem[k]) for k in ks]
                frames = [list(struct.unpack(">17H", b))[1:] for b in seq(scratch)]
                i32s = {n: [struct.unpack(">i", b)[0] for b in seq(L[n])] for n in ("tn_mask", "tn_cur", "tn_root", "tn_ui")}
                users = [list(struct.unpack(">96h", b)) for b in seq(L["tn_user"])]
                pr = TUg.tenths(TUg.FACTORY[9][2])

                def want(skip):
                    o = []
                    for v, w in enumerate(words):
                        pc = ((w >> 8) - 2) % 12
                        n = pr[pc] * 256
                        f = (n + 500) // 1000 if n >= 0 else -((-n + 500) // 1000)
                        o.append(w if v == 15 or v in skip else max(0, min(0x7FFF, w + f)))
                    return o
                shots = {n: pathlib.Path(r["screens"][n]).read_bytes() if n in r["screens"] else b""
                         for n in ("main_h", "kb0", "kb1", "tuning", "edit", "edit2", "closed")}
                mk, cu, ui = i32s["tn_mask"], i32s["tn_cur"], i32s["tn_ui"]
                u8 = TUg.USER_SLOTS - 1                # USER 8
                facts = {
                    "POOLE ROD12 at ROOT D: each tuned voice its offset; track 4's and voice 15's as they were":
                        len(frames) == 3 and frames[0] == want({3}) and frames[0] != words,
                    "12-TET on every track: no NOTE word moved": len(frames) == 3 and frames[1] == words,
                    "a SLICE track's voice never retuned; the others as before":
                        len(frames) == 3 and frames[2] == [w if v == 5 else x for v, (w, x) in enumerate(zip(words, want({3})))]
                        and frames[2] != frames[0],
                    "the main page: H turned and pushed, nothing of ours moved (stock's)":
                        mk[:1] == [0] and ui[:1] == [0],
                    "KB SETUP: H tunes this track (JUST MAJOR, then JUST MINOR)":
                        mk[1:2] == [1] and cu[:2] == [1, 2],
                    "H pushed: TUNING; B ROOT D#, D ALL on": ui[1:2] == [1] and i32s["tn_root"] == [3] and mk[2:3] == [0xFFFF],
                    "YES on a factory tuning: TUNING stays; on USER 8: EDIT":
                        ui[2:4] == [1, 2] and cu[2:3] == [TUg.USER_SLOTS + len(TUg.FACTORY) - 1],
                    "EDIT: B moves the note's cents by whole cents; FUNC + YES copies FROM (POOLE ROD12) in":
                        len(users) == 2 and users[0][12 * u8] == 40
                        and users[1][12 * u8:12 * u8 + 12] == TUg.tenths(TUg.FACTORY[9][2]),
                    "NO back to TUNING, NO closes": ui[4:6] == [1, 0],
                    "the screens drawn, each its own": all(shots.values()) and len(set(shots.values())) == len(shots),
                }
                good = all(facts.values())
                return good, ("tn_retune tunes only tuned tracks' voices by their pitch class; KB SETUP's H and the "
                              "TUNING / EDIT pages work; H elsewhere is stock's" if good else
                              json.dumps({k: v for k, v in facts.items() if not v}) + f" frames={frames} i32={i32s} "
                              f"users={[u[84:96] for u in users]}")
            later("tune", "microtuning: KB SETUP's TUNE, the TUNING page, the frame's retune (ColdFire)",
                  "microtuning: KB SETUP's TUNE, the TUNING page, the frame's retune (ColdFire)",
                  [tu_cmd, sorted(EMU_ENV.items())], tu_body)

        # v0.61: each project's tuning record (scripts/emu_tune.py: power-on, a change written
        # after two seconds into its own sectors, LOAD / NEW / a power cycle, a corrupted copy, both
        # corrupted, another project's record refused, ERASE's lock, every write in its region)
        if "tn_poll" in lay:
            tr_syms = work / "tune_syms.json"
            tr_syms.write_text(json.dumps({k: v for k, v in lay.items() if k.startswith(("smp_", "tn_", "dm_"))}))
            tr_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", f"link16:{tr_syms}:tune", "--png-dir", work / "tunerec"]

            def tr_body(tdir):
                rc, out = run("tuning record", tr_cmd, logs, env=EMU_ENV, trace=tdir)
                res = work / "tunerec" / "link16_tune.json"
                if rc != 0 or not res.exists():
                    return False, out[-900:]
                r = json.loads(res.read_text())
                facts = r.get("facts", {})
                good = bool(r.get("ok")) and len(facts) >= 9 and all(facts.values())
                return good, ("each project's tuning: written after two seconds into its own sectors, read on "
                              "LOAD and at power-on, reset by NEW, a corrupted copy falls back, another project's "
                              "refused, nothing written under ERASE's lock, every write in its region" if good else
                              json.dumps({k: v for k, v in facts.items() if not v})[:800] + f" writes={r.get('writes')}")
            later("tunerec", "microtuning: each project's tuning record (ColdFire)",
                  "microtuning: each project's tuning record (ColdFire)", [tr_cmd, sorted(EMU_ENV.items())], tr_body)

        # v0.69: PERFORM (csrc/sampler/perf.c, docs/design/ui/perform.md). The UI: [FX] alone is stock's (the FX
        # page; nothing of ours opens); [MOD] held + [FX]: PERFORM; A pushed: MODULATION SETUP for
        # macro A; F takes target 1 to track 1 (its first LFO destination), G to the next, A sets its
        # depth (+30); NO back to PERFORM, where A turned moves macro A; FUNC + YES twice: PERF MUTE on
        # and off; FUNC + A pushed: macro A back to 0; [MOD] + [FX] again: closed. Every screen drawn,
        # each its own
        if "pf_poll" in lay and "pf_off" in lay:
            # v1.02 (the owner, 2026-12-13): PERFORM switched off (perf.c PF_ON 0). [FX] alone, [MOD] held + [FX],
            # then A pushed and turned: nothing of ours ever comes up, PERFORM is never opened, pf_off reads 1
            L = {n: lay[n] for n in ("pf_ui", "pf_opens", "pf_off")}
            M = lambda n, k=4: f"mem:{L[n]:#x}:{k}"                       # noqa: E731
            ps = ["wait:6", "tap:5", "wait:20", M("pf_ui"),
                  "press:6", "wait:10", "tap:5", "wait:20", "release:6", "wait:10", M("pf_ui"), M("pf_opens"),
                  "tap:41", "wait:20", "spin:0:20", "spin:5:2", "spin:6:2", "wait:10", M("pf_ui"), M("pf_off"), "png:off"]
            pf_js = work / "perform.json"
            pf_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(ps), "--png-dir", work / "perform", "--json", pf_js]

            def pf_body(tdir):
                rc, out = run("PERFORM", pf_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not pf_js.exists():
                    return False, out[-900:]
                mem = json.loads(pf_js.read_text())["memory"]

                def seq(addr):
                    a_ = hex(addr)
                    ks = sorted((k for k in mem if k == a_ or k.startswith(a_ + "@")),
                                key=lambda k: int(k.split("@")[1]) if "@" in k else -1)
                    return [struct.unpack(">i", bytes.fromhex(mem[k]))[0] for k in ks]
                ui, opens, off = seq(L["pf_ui"]), seq(L["pf_opens"]), seq(L["pf_off"])
                facts = {"pf_off reads 1": off == [1],
                         "nothing of ours up after [FX], [MOD] + [FX], A pushed and turned": ui == [0, 0, 0],
                         "PERFORM never opened": opens == [0]}
                good = all(facts.values())
                return good, ("PERFORM is off: [MOD] + [FX] opens nothing of ours, the knobs reach nothing of ours"
                              if good else json.dumps({k: v for k, v in facts.items() if not v}) + f" ui={ui} opens={opens} off={off}")
            later("perform", "PERFORM: [MOD] + [FX], the macros, MODULATION SETUP, PERF MUTE (ColdFire)",
                  "PERFORM: [MOD] + [FX], the macros, MODULATION SETUP, PERF MUTE (ColdFire)",
                  [pf_cmd, sorted(EMU_ENV.items())], pf_body)
        elif "pf_poll" in lay:
            L = {n: lay[n] for n in ("pf", "pf_ui", "pf_sel", "pf_mute", "pf_opens")}
            M = lambda n, k=4: f"mem:{L[n]:#x}:{k}"                       # noqa: E731
            ps = ["wait:6", "tap:5", "wait:20", M("pf_ui"), "png:fx_alone",
                  "press:6", "wait:10", "tap:5", "wait:20", "release:6", "wait:10", M("pf_ui"), "png:perform",
                  "tap:41", "wait:20", M("pf_ui"), M("pf_sel"), "png:setup0",
                  "spin:5:2", "wait:10", M("pf", 26), "spin:6:2", "wait:10", M("pf", 26),
                  "spin:0:30", "wait:10", M("pf", 26), "png:setup1",
                  "tap:12", "wait:10", M("pf_ui"), "spin:0:20", "wait:10", M("pf", 26), "png:turned",
                  "press:17", "tap:10", "release:17", "wait:10", M("pf_mute"), "png:muted",
                  "press:17", "tap:10", "release:17", "wait:10", M("pf_mute"),
                  "press:17", "tap:41", "release:17", "wait:10", M("pf", 26),
                  "press:6", "wait:10", "tap:5", "wait:20", "release:6", "wait:10", M("pf_ui"), "png:closed"]
            pf_js = work / "perform.json"
            pf_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", ",".join(ps), "--png-dir", work / "perform", "--json", pf_js]

            def pf_body(tdir):
                rc, out = run("PERFORM", pf_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not pf_js.exists():
                    return False, out[-900:]
                r = json.loads(pf_js.read_text())
                mem = r["memory"]

                def seq(addr):
                    a_ = hex(addr)
                    ks = sorted((k for k in mem if k == a_ or k.startswith(a_ + "@")),
                                key=lambda k: int(k.split("@")[1]) if "@" in k else -1)
                    return [bytes.fromhex(mem[k]) for k in ks]
                ui = [struct.unpack(">i", b)[0] for b in seq(L["pf_ui"])]
                sel = [struct.unpack(">i", b)[0] for b in seq(L["pf_sel"])]
                mute = [struct.unpack(">i", b)[0] for b in seq(L["pf_mute"])]
                A = [(b[11], b[12], struct.unpack(">b", b[13:14])[0], struct.unpack(">b", b[10:11])[0]) for b in seq(L["pf"])]
                shots = {n: pathlib.Path(r["screens"][n]).read_bytes() if n in r["screens"] else b""
                         for n in ("perform", "setup0", "setup1", "turned", "muted", "closed")}
                facts = {
                    "[FX] alone: stock's (nothing of ours opens)": ui[:1] == [0],
                    "[MOD] held + [FX]: PERFORM": ui[1:2] == [1],
                    "A pushed: MODULATION SETUP for macro A": ui[2:3] == [2] and sel[:1] == [0],
                    "F: target 1 on track 1 (a destination); G: the next; A: its depth +30":
                        len(A) >= 3 and A[0][0] == 0 and A[1][0] == 0 and A[1][1] != A[0][1] and A[2][2] == 30,
                    "NO: PERFORM; A turned: macro A's value": ui[3:4] == [1] and len(A) >= 4 and A[3][3] > 0,
                    "FUNC + YES: PERF MUTE on, again off": mute == [1, 0],
                    "FUNC + A pushed: macro A back to 0": len(A) >= 5 and A[4][3] == 0 and A[4][:3] == A[3][:3],
                    "[MOD] + [FX] again: closed": ui[-1:] == [0] and len(ui) == 5,
                    "the screens drawn, each its own": all(shots.values()) and len(set(shots.values())) == len(shots),
                }
                good = all(facts.values())
                return good, ("[MOD] + [FX] opens PERFORM and closes it, [FX] alone is stock's; MODULATION SETUP sets a "
                              "target's track, destination and depth; the macros turn, PERF MUTE and FUNC + push work" if good
                              else json.dumps({k: v for k, v in facts.items() if not v}) + f" ui={ui} sel={sel} mute={mute} A={A}")
            later("perform", "PERFORM: [MOD] + [FX], the macros, MODULATION SETUP, PERF MUTE (ColdFire)",
                  "PERFORM: [MOD] + [FX], the macros, MODULATION SETUP, PERF MUTE (ColdFire)",
                  [pf_cmd, sorted(EMU_ENV.items())], pf_body)

        # v1.14 (Q-D-20/21: two EXCEPTIONs in MODULATION SETUP, the screen once full of random letters; the
        # owner, 2026-12-20: PERFORM back): a kit of every stock machine (FM TONE, FM DRUM, WAVETONE, SWARMER,
        # MIDI) and ours on the 16 tracks, booted with this build, track 1 active. MODULATION SETUP for macro
        # A: F takes target 1 to each track in turn (the target's machine differs from the active track's on
        # most), G walks its destinations on each. No fault, no EXCEPTION, nothing refused while the OS's names
        # are its own. Then every record's name pointer in the parameter table is pointed at a string that
        # starts with a control byte (what a bad pointer shows as "random letters"): SETUP must refuse it
        # (pf_refused rises, its column reads "--") and keep walking with no fault. The refused count staying
        # at 0 before and rising after is the check's own control: without the name check nothing is refused
        if "pf_poll" in lay and "pf_refused" in lay and "pf_off" not in lay:
            pw_types = [0, 1, 2, 3, 4, 5, 14, 15, 8, 0, 1, 2, 3, 4, 16, 17]
            pw_snap, pw_bjs, pw_js = work / "performwalk.snap", work / "performwalk-boot.json", work / "performwalk.json"
            pw_boot = [a.venv, "-u", "scripts/emu_machine_boot.py", "--build", bdir, "--stock",
                       work / "stock_section_3_MAIN_OS.bin",
                       "--snapshot", ROOT.parent / "digikit/out/snapshots/dn2-1.11/boot400M.snap",
                       "--types", ",".join(map(str, pw_types)), "--out", pw_snap, "--json", pw_bjs]
            # a stock byte pair 0x01 0x00 in the OS's own image: a 1-character string that is not printable
            bad = next(MAIN_BASE + o for o in range(0x100000, len(stock3) - 2, 2) if stock3[o] == 1 and stock3[o + 1] == 0)
            R = lay["pf_refused"]
            ps = ["wait:6", "press:6", "wait:10", "tap:5", "wait:20", "release:6", "wait:10", "tap:41", "wait:20"]
            for t in range(16):
                ps += ["spin:5:2", "wait:6"] + ["spin:6:3", "wait:4"] * 4 + [f"png:t{t + 1}"]
            ps += [f"mem:{R:#x}:4"]
            ps += ["spin:5:-2", "wait:6"] * 14                       # back to track 2: FM DRUM, not the active track
            ps += [f"poke:{0x401F83A4 + 60 * rid + 0x30:#x}:{bad:08x}" for rid in range(1, 321)]
            ps += ["spin:6:3", "wait:6", "spin:6:-3", "wait:6", f"mem:{R:#x}:4", "png:refused"]
            ps += ["spin:6:3", "wait:4"] * 6 + ["spin:5:2", "wait:6", "spin:6:3", "wait:6", f"mem:{R:#x}:4", "png:after"]
            pw_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", pw_snap, "--steps", ",".join(ps), "--png-dir", work / "performwalk", "--json", pw_js]
            # audit F59 (the cause of Q-D-20/21): a track is MIDI by its bit in the kit's mask (kit + 0x5cda, read by
            # 0x40031274), not by its machine byte, so the kit above has no MIDI set. Here tracks 1 (the active one)
            # and 2 are really MIDI, and G walks both over their CC values (records 168..183, slots 48..33: one step
            # LEFT of a fresh target is VAL16). The set's name function (0x40036a06) returns a std::string through
            # %a0; called as a C function it wrote over its own first instruction and the next draw ran it: its bytes
            # must be stock's after each walk. pf_dbg[2] is the record G stopped on, so the walk is not vacuous (on T2
            # within the CC values: a turn that comes as uneven events leaves a detent over, and a step can be one short)
            NAME_FN, pw_mask, pw_js2 = 0x40036A06, 0x4210D08C + 0x5CDA, work / "performwalk-midi.json"
            dbg = lay["pf_dbg"]
            pm = [f"mem:{NAME_FN:#x}:32", f"poke:{pw_mask:#x}:0003", "press:6", "wait:10", "tap:5", "wait:20", "release:6",
                  "wait:10", "tap:41", "wait:20"]
            for tr in (1, 2):                       # T1: VAL16 down to VAL1; T2 keeps that slot: ten up, five down
                pm += ["spin:5:2", "wait:10"] + (["spin:6:-2", "wait:10"] if tr == 1 else ["spin:6:2", "wait:10"] * 10)
                pm += [f"mem:{dbg:#x}:16", f"png:m{tr}a"]
                pm += ["spin:6:-2", "wait:10"] * (15 if tr == 1 else 5)
                pm += ["wait:20", f"mem:{dbg:#x}:16", f"mem:{NAME_FN:#x}:32", f"png:m{tr}b"]
            pm += ["tap:12", "wait:10", "tap:12", "wait:10", "alive:end"]
            pm_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", pw_snap, "--steps", ",".join(pm), "--png-dir", work / "performwalk-midi", "--json", pw_js2]
            PW_ENV = {**EMU_ENV, "DT2_SYX": str(pathlib.Path(a.stock).resolve()), "DNFW_LOWTRAP": "1", "DNFW_HEAPTRAP": "1"}

            def pw_body(tdir):
                rc, out = run("PERFORM walk: power-on", pw_boot, logs, env=PW_ENV, trace=tdir)
                if rc != 0 or not pw_bjs.exists() or not json.loads(pw_bjs.read_text()).get("ok"):
                    return False, out[-800:]
                rc, out = run("PERFORM walk", pw_cmd, logs, env=PW_ENV, trace=tdir)
                if rc != 0 or not pw_js.exists():
                    return False, out[-900:]
                r = json.loads(pw_js.read_text())
                mem = r["memory"]
                a_ = hex(R)
                ks = sorted((k for k in mem if k == a_ or k.startswith(a_ + "@")),
                            key=lambda k: int(k.split("@")[1]) if "@" in k else -1)
                refused = [struct.unpack(">I", bytes.fromhex(mem[k]))[0] for k in ks]
                shots = {n: pathlib.Path(r["screens"][n]).read_bytes() if n in r["screens"] else b""
                         for n in [f"t{t + 1}" for t in range(16)] + ["refused", "after"]}
                facts = {
                    "no fault and no EXCEPTION": not r.get("faults") and not r.get("fault_reports")
                                                and "EXCEPTION" not in out.upper(),
                    "every track's SETUP drawn": all(shots.values()),
                    "the OS's own names: nothing refused": refused[:1] == [0],
                    "a name that is not printable: refused, and SETUP walks on":
                        len(refused) == 3 and refused[1] > 0 and refused[2] >= refused[1],
                }
                rc, out = run("PERFORM walk, MIDI tracks", pm_cmd, logs, env=PW_ENV, trace=tdir)
                if rc != 0 or not pw_js2.exists():
                    return False, out[-900:]
                r = json.loads(pw_js2.read_text())
                m2 = list(r["memory"].items())
                code = [v for k, v in m2 if k.startswith(hex(NAME_FN))]
                rids = [int(v[16:24], 16) for k, v in m2 if k.startswith(hex(dbg))]
                stock_fn = bytes(stock3[NAME_FN - MAIN_BASE:NAME_FN - MAIN_BASE + 32]).hex()
                facts |= {
                    "MIDI tracks: no fault and no EXCEPTION": not r.get("faults") and not r.get("fault_reports"),
                    "MIDI tracks: G walked VAL16 to VAL1 on the active track, and their CC values on another":
                        rids[:2] == [183, 168] and len(rids) == 4 and all(168 < x <= 183 for x in rids[2:]),
                    "MIDI tracks: stock's name function is still stock's": code == [stock_fn] * 3,
                }
                good = all(facts.values())
                return good, (f"SETUP on all 16 tracks of a kit of every stock machine and ours (track 1 active): no fault; "
                              f"two real MIDI tracks' CC values walked, stock's name function untouched; "
                              f"every name pointer made unprintable: refused ({refused[1]} then {refused[2]}), no fault"
                              if good else json.dumps({k: v for k, v in facts.items() if not v}) + f" refused={refused} rids={rids}")
            later("performwalk", "PERFORM: MODULATION SETUP on every track of a mixed kit, and names it cannot trust refused (ColdFire)",
                  "PERFORM: MODULATION SETUP on every track of a mixed kit, and names it cannot trust refused (ColdFire)",
                  [pw_boot, pw_cmd, pm_cmd, sorted(PW_ENV.items())], pw_body)

        # v0.69: PERFORM's offsets and each project's macros record (scripts/emu_perform.py: the offset
        # on the mirror, no piling up, two macros adding, bipolar, PERF MUTE, clamped, the sound untouched;
        # power-on, a change written after two seconds into its own sectors, LOAD / NEW / a power cycle,
        # corrupted copies, another project's record refused, ERASE's lock, every write in its region)
        if "pf_poll" in lay:
            pr_syms = work / "perform_syms.json"
            pr_syms.write_text(json.dumps({k: v for k, v in lay.items() if k.startswith(("smp_", "pf"))}))
            pr_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", f"link16:{pr_syms}:perform", "--png-dir", work / "performrec"]

            def pr_body(tdir):
                rc, out = run("PERFORM record", pr_cmd, logs, env=EMU_ENV, trace=tdir)
                res = work / "performrec" / "link16_perform.json"
                if rc != 0 or not res.exists():
                    return False, out[-900:]
                r = json.loads(res.read_text())
                facts = r.get("facts", {})
                good = bool(r.get("ok")) and len(facts) >= 10 and all(facts.values())
                if "pf_off" in lay:                    # v1.02: PERFORM off (emu_perform.py's own facts say so)
                    good = good and any(k.startswith("2off") for k in facts)
                if "pf_off" in lay and good:
                    return good, ("PERFORM off: no macro offset reaches a cell or a voice; each project's macros still "
                                  "written after two seconds into their own sectors, read on LOAD and at power-on, reset "
                                  "by NEW, a corrupted copy falls back, nothing written under ERASE's lock, every write "
                                  "in its region")
                return good, ("the macros' offsets land on the mirror exactly and come off again; each project's "
                              "macros written after two seconds into their own sectors, read on LOAD and at power-on, "
                              "reset by NEW, a corrupted copy falls back, nothing written under ERASE's lock, every "
                              "write in its region" if good else
                              json.dumps({k: v for k, v in facts.items() if not v})[:800]
                              + f" offsets={r.get('offsets')} writes={r.get('writes')}")
            later("performrec", "PERFORM: the offsets and each project's macros record (ColdFire)",
                  "PERFORM: the offsets and each project's macros record (ColdFire)",
                  [pr_cmd, sorted(EMU_ENV.items())], pr_body)

        # 2026-11-22 (v0.69.1, the User: "move our stuff"): the inserts' records from 0x6E0400.. (upstream's
        # tunings and PERFORM) to 0x5FF000.., moved once at power-on with a mark (csrc/inserts/store.c
        # move_once; scripts/emu_ins_move.py): v0.67.5's records copied byte for byte, a project loads its
        # inserts, PERFORM empty over the old working copy, no second move, an erase brings nothing back
        if "ins_st_moved" in lay:
            im_syms = work / "insmove_syms.json"
            im_syms.write_text(json.dumps(lay))
            im_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", f"link16:{im_syms}:insmove", "--png-dir", work / "insmove"]

            def im_body(tdir):
                rc, out = run("insmove", im_cmd, logs, env=EMU_ENV, trace=tdir)
                res = work / "insmove" / "link16_insmove.json"
                if rc != 0 or not res.exists():
                    return False, f"the harness did not finish (rc {rc})"
                r = json.loads(res.read_text())
                bad = [k for k, v in r.get("facts", {}).items() if not v]
                return (bool(r.get("ok")) and not bad), (f"{len(r.get('facts', {}))} facts" if not bad else
                                                        f"failed: {bad} notes={r.get('notes')}")
            later("insmove", "the inserts' records moved off upstream's sectors, old projects converted (ColdFire)",
                  "the inserts' records moved off upstream's sectors, old projects converted (ColdFire)",
                  [im_cmd, sorted(EMU_ENV.items())], im_body)

        # 2026-12-05 (the DN2: TAPE on T2-T5 came back on a project that never had them): record 128 names the project
        # it was written for and comes back only with the project stock restored, else that project's own record
        # (csrc/inserts/store.c W_OWN; scripts/emu_ins_owner.py): today's case, the unsaved edit kept, an old record
        # refused, SAVE / LOAD / NEW as before, no more +Drive writes
        if "ins_st_moved" in lay:
            io_syms = work / "insowner_syms.json"
            io_syms.write_text(json.dumps(lay))
            io_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", f"link16:{io_syms}:insowner", "--png-dir", work / "insowner"]

            def io_body(tdir):
                rc, out = run("insowner", io_cmd, logs, env=EMU_ENV, trace=tdir)
                res = work / "insowner" / "link16_insowner.json"
                if rc != 0 or not res.exists():
                    return False, f"the harness did not finish (rc {rc})"
                r = json.loads(res.read_text())
                bad = [k for k, v in r.get("facts", {}).items() if not v]
                return (bool(r.get("ok")) and len(r.get("facts", {})) >= 11 and not bad), (
                    f"{len(r.get('facts', {}))} facts" if not bad else f"failed: {bad} notes={r.get('notes')}")
            later("insowner", "the inserts' working copy comes back only with the project stock restored (ColdFire)",
                  "the inserts' working copy comes back only with the project stock restored (ColdFire)",
                  [io_cmd, sorted(EMU_ENV.items())], io_body)

        # v0.69.2 (the User: "our +Drive data lives where upstream names nothing"): csrc/sampler/dmove.c moves our
        # tunings (to upstream's 0x6E0400), the bank lists (back to upstream's 0x6E0600 / 0x6F0800), the wishes record
        # (to 0x5D8000, 92,160 cells, filed again) and, when their boot-time moves could not, SAFE MODE's record and
        # the DSP copy; once, the old places only read (scripts/emu_drive_move.py)
        if "dm_run" in lay:
            dv_syms = work / "drivemove_syms.json"
            dv_syms.write_text(json.dumps(lay))
            dv_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", f"link16:{dv_syms}:drivemove", "--png-dir", work / "drivemove"]

            def dv_body(tdir):
                rc, out = run("drivemove", dv_cmd, logs, env=EMU_ENV, trace=tdir)
                res = work / "drivemove" / "link16_drivemove.json"
                if rc != 0 or not res.exists():
                    return False, f"the harness did not finish (rc {rc}) " + out[-600:]
                r = json.loads(res.read_text())
                bad = [k for k, v in r.get("facts", {}).items() if not v]
                return (bool(r.get("ok")) and not bad and len(r.get("facts", {})) >= 10), (
                    f"{len(r.get('facts', {}))} facts" if not bad else f"failed: {bad} notes={r.get('notes')}")
            later("drivemove", "our +Drive data out of upstream's places: tunings, bank lists, wishes, SAFE, DSP copy (ColdFire)",
                  "our +Drive data out of upstream's places: tunings, bank lists, wishes, SAFE, DSP copy (ColdFire)",
                  [dv_cmd, sorted(EMU_ENV.items())], dv_body)

        # (v0.69's guardrail step is not ours: the guardrail is left out, VOICE BUDGET prices the notes;
        # docs/design/dsp-load/guardrail-vs-voice-budget.md, the User 2026-11-22)

        # v0.62: the slice editor's requests (impbox; scripts/emu_slicefine.py, the +Drive and the
        # DSP played by Python): an edit goes to the DSP and the +Drive 0.2 s after the knobs rest
        # (not while they move); FUNC + END lands on a zero crossing, the linked start with it
        # (END alone: no snap); ZOOM to a view of 128..255 frames, the view's own frames read and
        # drawn as the sample's lowest and highest per column (zoom 0: none read); a note on the
        # editor's track picks its slice (another track's, or SLCE fixed: nothing); NO keeps it all
        if "slc_live_sends" in lay:
            sf_syms = work / "slicefine_syms.json"
            sf_syms.write_text(json.dumps({k: v for k, v in lay.items() if k.startswith(("smp_", "slc_", "wr_"))}))
            sf_cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", ROOT, "--build", bdir,
                      "--snapshot", snap, "--steps", f"link16:{sf_syms}:slicefine", "--png-dir", work / "slicefine"]

            def sf_body(tdir):
                rc, out = run("slice editor", sf_cmd, logs, env=EMU_ENV, trace=tdir)
                res = work / "slicefine" / "link16_slicefine.json"
                if rc != 0 or not res.exists():
                    return False, out[-900:]
                r = json.loads(res.read_text())
                facts = r.get("facts", {})
                good = bool(r.get("ok")) and len(facts) >= 6 and all(facts.values())
                return good, ("the slice editor: live edits 0.2 s after the knobs rest, FUNC + END on a zero "
                              "crossing, the view's own frames at deep zoom, a played slice picked, all kept" if good else
                              json.dumps({k: v for k, v in facts.items() if not v})[:600] + f" {r.get('detail')}"[:300])
            later("slicefine", "SLICE editor: live edits, zero-crossing snap, deep zoom, a played slice picked (ColdFire)",
                  "SLICE editor: live edits, zero-crossing snap, deep zoom, a played slice picked (ColdFire)",
                  [sf_cmd, sorted(EMU_ENV.items())], sf_body)

        # 2.1 (the User, 2026-12-25): the stored analysis (csrc/sampler/peaks.c, DN2Y; scripts/emu_peaks.py): the
        # build's C chunk compiled again with its statics (load_speed_syms.py: byte for byte the committed one, which
        # the rebuild step ties to the build), then its analysis and its store on a model +Drive: a record made at the
        # first analysis and used at the next (no frame read, the same waveform and transients), a torn one, another
        # sample's, one with fields out of bounds and another firmware's header never used, a stale one swept, and no
        # write before the bank lists' move or during an erase, none outside 0x5F0000..0x5FC000
        if (ROOT / "csrc" / "sampler" / "peaks.c").exists():   # (the layout lists no smp_pk_ name: the source;
            pk_syms = work / "peaks_syms.json"                  # the rebuild step ties the build to this tree)
            pk_out = work / "peaks.json"
            pk_cmd = [a.venv, "-u", "scripts/load_speed_syms.py", pk_syms]
            pk_run = [a.venv, "-u", "scripts/emu_peaks.py", pk_syms, "--out", pk_out]

            def pk_body(tdir):
                rc, out = run("stored analysis: symbols", pk_cmd, logs, env=EMU_ENV, trace=tdir)
                if rc != 0 or not pk_syms.exists() or not json.loads(pk_syms.read_text()).get("same"):
                    return False, "the C chunk compiled again is not the committed one: " + out[-600:]
                rc, out = run("stored analysis", pk_run, logs, env=EMU_ENV, trace=tdir)
                if not pk_out.exists():
                    return False, out[-900:]
                r = json.loads(pk_out.read_text())
                bad = [c["case"] + ": " + c["why"] for c in r if not c["ok"]]
                good = rc == 0 and len(r) >= 10 and not bad
                return good, (f"{len(r)} cases: made, used, refused (torn, foreign, another key, fields out of bounds),"
                              " swept, nothing written before the lists moved or during an erase" if good
                              else "; ".join(bad)[:900] or out[-900:])
            later("peaks", "the stored sample analysis (DN2Y): made, used, refused when torn, foreign or another key, swept; nothing written before the lists moved (ColdFire)", "the stored sample analysis (DN2Y): made, used, refused when torn, foreign or another key, swept; nothing written before the lists moved (ColdFire)",
                  [pk_cmd, pk_run, sorted(EMU_ENV.items())], pk_body)

        # v0.48 (Error Kit): THRES on the coupled emulator (emu_coupled.py: the ColdFire and the
        # DSP together, block by block): a -34 dB tone on IN; THRES 30 (tick -45 dB) starts the
        # take on the ARM; THRES 110 holds it back, and turned to 30 while armed it starts
        th_js = work / "thres.json"
        th_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_thres.py", "--build", a.build, "--stock", a.stock,
                  "--snapshot", snap, "--json", th_js]

        def th_body(tdir):
            rc, out = run("thres coupled", th_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-900:]
            return True, (f"{last[6:]}: on the ColdFire and the DSP together, a -34 dB tone on IN: THRES 30 (its "
                          f"tick at -45 dB) starts the take on the ARM; THRES 110 holds it back, and turned to 30 "
                          f"while armed, it starts without a new ARM")
        later("thres", "THRES on both processors (coupled)", "THRES on both processors (coupled)",
              [th_cmd, sorted(EMU_ENV.items())], th_body)

        # 2026-11-13 (round 14 played nothing on the unit; no step played a note through both processors): a held
        # KEYBOARD note on stock track 2 (type 0), the ColdFire and the DSP together (emu_coupled_stocknote.py, the
        # stock smoother modelled); its voice must sound. Must pass on ours whatever clean does (report.MUST_PASS)
        sn_js = work / "stocknote.json"
        sn_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_stocknote.py", "--build", a.build, "--stock", a.stock,
                  "--snapshot", snap, "--json", sn_js]

        def sn_body(tdir):
            rc, out = run("stock note coupled", sn_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-900:]
            return True, "a held note on stock track 2 sounds through the ColdFire and the DSP together"
        later("stocknote", "a stock note through both processors (coupled)",
              "a stock note through both processors (coupled)", [sn_cmd, sorted(EMU_ENV.items())], sn_body)

        # 2026-12-27 (the User's DN2, 2026-12-26: 20-50 ms of a note unfiltered, then FILTER 2 engages): FILTER 2 LOWPASS
        # 4 at FREQ 0 on track 2, short KEYBOARD notes each on a new voice (emu_f2_onset.py, both processors): every
        # voice filtered by the 2-block floor, with the link idle and with TAPE's PGAIN packets always waiting beside it
        # (csrc/filter2/f2.c packs a voice in the frame its track changes; link.c sends it as an urgent packet). The
        # build before it: at the floor when idle, never filtered while the other packets kept the link busy
        fo_js = work / "f2onset.json"
        fo_cmd = [a.coupled_py, "-u", "scripts/emu_f2_onset.py", "--build", a.build, "--stock", a.stock,
                  "--snapshot", snap, "--json", fo_js]

        def fo_body(tdir):
            rc, out = run("FILTER 2 onset coupled", fo_cmd, logs, env=EMU_ENV, trace=tdir)
            good = rc == 0 and "FILTER 2 ONSET OK" in out
            return good, ("every new voice filtered by the 2-block floor, the link idle and busy" if good
                          else "\n".join(ln for ln in out.splitlines() if ln.startswith("FAIL"))[-900:] or out[-900:])
        later("f2onset", "FILTER 2 at a note's start: every new voice filtered by the 2-block floor, the link idle and busy (coupled)",
              "FILTER 2 at a note's start (coupled)", [fo_cmd, sorted(EMU_ENV.items())], fo_body)

        # 2026-12-14 (the User's DN2: an all-MIDI project idled at 71 % DSP; csrc/wishes/hooks.S wish_voice_type):
        # emu_coupled_midiv.py, the build against itself with stock's bytes back at the frame builder's type: an
        # all-MIDI kit's type words 4, the voices' sounds untouched, stock's frames with a synth in the kit, the next
        # note on a track back from MIDI (MACHINE SEL, a kit load) carries its type and sounds
        if "wish_voice_type" in lay:
            mv_js = work / "midiv.json"
            mv_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_midiv.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--json", mv_js]

            def mv_body(tdir):
                rc, out = run("midiv coupled", mv_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("MIDIV OK"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, last[10:][:800]
            mv_what = ("an all-MIDI kit sends MIDI as every voice's type, stock's frames otherwise, the next note on a "
                       "track back from MIDI sounds, on both processors (coupled)")
            later("midiv", mv_what, mv_what, [mv_cmd, sorted(EMU_ENV.items())], mv_body)

        # 2026-11-14 (the GATE GAP of 2026-11-13: our machines never sounded from a real ColdFire frame): the same for
        # DRONE and JUNO, each put on track 3 by MACHINE SEL's commit and played in its own run (voice slot 0), and
        # DRONE once more after 15 short stock notes on track 2, so its note lands on voice slot 15 (the runner's
        # G12-G14 and the warm snapshot built under them: every slot sounds as slot 0, docs/guides/tools/coupled-emulator.md).
        # Track 3's filter is the Multimode: the stock Equalizer gives NaN in the harness whatever the machine. Must
        # pass on ours
        on_runs = [(name, [a.coupled_py, "-u", "scripts/emu_coupled_stocknote.py", "--build", a.build, "--stock",
                           a.stock, "--snapshot", snap, "--tracks", "", "--ours", spec, *extra,
                           "--json", work / f"ournote_{name}.json"])
                   for name, spec, extra in (("drone", "2:52", ()), ("juno", "2:57", ()),
                                             ("drone15", "2:52", ("--advance", "15", "--expect-slot", "15")))]

        def on_body(tdir):
            for name, cmd in on_runs:
                rc, out = run(f"our note coupled ({name})", cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, f"{name}: " + out[-900:]
            return True, ("a held note on DRONE and on JUNO (track 3, each its own run), and on DRONE on voice slot 15, "
                          "sounds through both processors")
        later("ournote", "our machines' notes through both processors (coupled)",
              "our machines' notes through both processors (coupled)",
              [[c for _n, c in on_runs], sorted(EMU_ENV.items())], on_body)

        # 2026-11-17 (v0.57.1 on the unit, a8fbf921: a PARA chord took one slot but only its lowest note sounded; the
        # ColdFire check and the runner's rows came before the note-on, the TDM link's come after): a 3-note PARA chord
        # on JUNO and on ANALOG 2 (track 3) through both processors: one slot, its row as the link wrote it, every
        # note's fundamental in the leader's render (emu_coupled_para.py)
        pc_runs = [(name, [a.coupled_py, "-u", "scripts/emu_coupled_para.py", "--build", a.build, "--stock", a.stock,
                           "--snapshot", snap, "--engine", str(ty), "--json", work / f"parachord_{name}.json"])
                   for name, ty in (("juno", 57), ("analog2", 51))]   # (JUNO: 57 since 2026-12-04)

        def pc_body(tdir):
            for name, cmd in pc_runs:
                rc, out = run(f"para chord coupled ({name})", cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, f"{name}: " + out[-900:]
            return True, ("a 3-note PARA chord on JUNO and on ANALOG 2 plays on one voice slot through both "
                          "processors, every note heard in its render")
        later("parachord", "a PARA chord through both processors: one slot, every note heard (coupled)",
              "a PARA chord through both processors: one slot, every note heard (coupled)",
              [[c for _n, c in pc_runs], sorted(EMU_ENV.items())], pc_body)

        # 2026-11-25 (the User, v0.71.1-vb1 on the DN2: "unison is not working when para is on"; the decision: each unison
        # voice carries a copy of the whole PARA chord, with its own detune and SPREAD, as stock's UNISON does for one
        # note): a 3-note PARA chord with UNISON 3 (ANALOG 2) and 2 (JUNO) set by stock's VOICE SETUP setters, SPREAD 100,
        # through both processors: one copy a voice slot, each its row, every note heard in every copy, each copy's pitch
        # and its joined notes' at stock's detune for a unison copy of one note, each copy's pan stock's
        # (scripts/emu_coupled_para.py --unison)
        pu_runs = [(name, [a.coupled_py, "-u", "scripts/emu_coupled_para.py", "--build", a.build, "--stock", a.stock,
                           "--snapshot", snap, "--engine", str(ty), "--unison", str(u),
                           "--json", work / f"paraunison_{name}.json"])
                   for name, ty, u in (("analog2", 51, 3), ("juno", 57, 2))]   # (JUNO: 57 since 2026-12-04)

        def pu_body(tdir):
            for name, cmd in pu_runs:
                rc, out = run(f"para unison coupled ({name})", cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, f"{name}: " + out[-1500:]
            return True, ("a 3-note PARA chord with UNISON 3 (ANALOG 2) and 2 (JUNO): a copy of the chord on each unison "
                          "voice, every note heard in every copy, each copy detuned and panned as stock's UNISON of one "
                          "note")
        later("paraunison", "PARA with UNISON through both processors: a copy of the chord on each unison voice (coupled)",
              "PARA with UNISON through both processors: a copy of the chord on each unison voice (coupled)",
              [[c for _n, c in pu_runs], sorted(EMU_ENV.items())], pu_body)

        # 2026-12-14 (the up099 merge, upstream v0.99's slotedge on ANALOG 2 / JUNO): a PARA voice's row (frame words
        # 50..61) reaches the DSP exactly as pv_out wrote it, with an LFO, a route of our matrix and a sliding lock on
        # those words (each also moving a word of its own, the control): pv_out runs after them (scripts/emu_pararow.py)
        pr_runs = [(name, [a.coupled_py, "-u", "scripts/emu_pararow.py", "--build", a.build, "--stock", a.stock,
                           "--snapshot", snap, "--engine", str(ty), "--json", work / f"pararow_{name}.json"])
                   for name, ty in (("analog2", 51), ("juno", 57))]

        def pr_body(tdir):
            for name, cmd in pr_runs:
                rc, out = run(f"para row ({name})", cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, f"{name}: " + out[-1500:]
            return True, ("ANALOG 2 and JUNO: a held chord's row reaches the DSP as pv_out wrote it in every frame, with an "
                          "LFO, a matrix route and a sliding lock on its words (each moving its control word)")
        later("pararow", "PARA's row as pv_out wrote it, whatever modulates those words (ColdFire)",
              "PARA's row as pv_out wrote it, whatever modulates those words (ColdFire)",
              [[c for _n, c in pr_runs], sorted(EMU_ENV.items())], pr_body)

        # 2026-11-18 (v0.59.1 on the unit: chords never ended, joined notes ended a frame after they joined, no key-up
        # released a member): PARA chords of 3, 4, 6 and 8 notes played on the KEYBOARD 0, 1, 5 and 20 ms apart through
        # the ColdFire's own UI, ISR and allocator: one start and N - 1 joins, every note held to its own key-up, the
        # chord's note-off when the last key is up, the chord kept for the DSP's release tail and ended once the DSP
        # reports its slot quiet (scripts/emu_coupled_paralive.py)
        pl_js = work / "paralive.json"
        pl_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_paralive.py", "--build", a.build, "--stock", a.stock,
                  "--snapshot", snap, "--json", pl_js]

        def pl_body(tdir):
            rc, out = run("paralive", pl_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, "\n".join(ln for ln in out.splitlines() if "FAIL" in ln)[-900:] or out[-900:]
            return True, next((ln for ln in out.splitlines() if "checks pass" in ln), last).strip()
        later("paralive", "PARA chords played live: every note joins and is held to its own key-up, a chord ends after "
              "its tail (ColdFire)", "PARA chords played live (ColdFire)", [pl_cmd, sorted(EMU_ENV.items())], pl_body)

        # v0.49 FLEX on the coupled emulator (emu_coupled.py: the ColdFire and the DSP together): a
        # one-shot recorder trig on step 1 placed with [TRIG 1] on FLEX REC, PLAY, the DSP's take into
        # buffer 1 (the input to the sample), the one-shot spent, then a FLEX note playing the take
        # (its render read after the voices, correlated with the take)
        fx_js = work / "flex.json"
        fx_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_flex.py", "--build", a.build, "--stock", a.stock,
                  "--snapshot", snap, "--json", fx_js]

        def fx_body(tdir):
            rc, out = run("flex coupled", fx_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-900:]
            return True, ("on the ColdFire and the DSP together: [TRIG 1] on FLEX REC places a one-shot on step "
                          "1; the step fires it, the DSP records R.LEN into buffer 1 (the input, sample for "
                          "sample), the one-shot is spent; a FLEX note plays the take (the voice's render "
                          "correlates with it)")
        later("flex", "FLEX: a recorder trig's take played by a note, on both processors (coupled)",
              "FLEX: a recorder trig's take played by a note, on both processors (coupled)",
              [fx_cmd, sorted(EMU_ENV.items())], fx_body)

        # v0.55 (owner: the FLEX buffers in every sample machine): the take recorded as in flex,
        # then a ONESHOT track on SAMP B1 plays it (emu_coupled_flex.py --pool, links P0..P3)
        if "rt_buf_code" in lay:
            fp_js = work / "flexplay.json"
            fp_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_flex.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--pool", "--json", fp_js]

            def fp_body(tdir):
                rc, out = run("flexplay coupled", fp_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, out[-900:]
                return True, ("on the ColdFire and the DSP together: a take recorded into buffer 1; a ONESHOT "
                              "track on SAMP B1: its voice sent buffer 1's playing half (SAMP 129), the DSP "
                              "renders it, the render is the take at the note's pitch; v0.57: MUTE SRC holds "
                              "its SRC muted only while the FLEX track plays the take (M1..M3)")
            later("flexplay", "FLEX buffers played by a ONESHOT track, on both processors (coupled)",
                  "FLEX buffers played by a ONESHOT track, on both processors (coupled)",
                  [fp_cmd, sorted(EMU_ENV.items())], fp_body)

        # v0.87 (QA E, 2026-12-05; the Octatrack's way, flex-ot): trigs on steps 1 and 2, R.LEN 2: the
        # second starts the running take again; the DSP records on through it and the take is the
        # input from the restart, whole (emu_coupled_flex.py --restart, R1..R4). Its first run found
        # the status bug (rec_rt_take lost to another command's echo: the restart refused as a manual
        # take's turn, R1); rt_buf_live fixed it
        if "rt_trig" in lay:                                     # every build with FLEX
            fr_js = work / "flexrestart.json"
            fr_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_flex.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--restart", "--json", fr_js]

            def fr_body(tdir):
                rc, out = run("flexrestart coupled", fr_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, out[-900:]
                return True, ("on the ColdFire and the DSP together: a recorder trig into the running take "
                              "starts it again (none refused), the DSP records on through it and stops once, "
                              "the entry holds the restarted take's R.LEN, and the take is the input from the "
                              "restart, its start and end at one lag")
            later("flexrestart", "FLEX: a recorder trig restarts the running take, on both processors (coupled)",
                  "FLEX: a recorder trig restarts the running take, on both processors (coupled)",
                  [fr_cmd, sorted(EMU_ENV.items())], fr_body)

        # v0.76 (Dubmaster: FLEX takes a tick late on playback): SRC IN fed a known noise, a fresh
        # note on track 1's step 2 and a recorder trig on the same step, the pattern playing (a step
        # reached while it plays); the take is the input (correlation), and its playback a pattern
        # on starts on the step within 3 ms (scripts/emu_coupled_flexlag.py; v0.75, its negative
        # control, fails with +1,456 samples, 0.98 tick)
        if "rt_late" in lay:
            fl_js = work / "flexlag.json"
            fl_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_flexlag.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--json", fl_js]

            def fl_body(tdir):
                rc, out = run("flexlag coupled", fl_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, out[-900:]
                lag = json.loads(fl_js.read_text())["numbers"].get("lag", {}) if fl_js.exists() else {}
                return True, (f"on the ColdFire and the DSP together: a take of IN, recorded by a recorder trig "
                              f"on step 2 while the pattern plays, plays back on the step: lag {lag.get('samples')} samples "
                              f"({lag.get('ms')} ms), correlation {lag.get('corr')}")
            later("flexlag", "FLEX: a take plays back on the step, the sequencer's own notes, on both processors (coupled)",
                  "FLEX: a take plays back on the step, the sequencer's own notes, on both processors (coupled)",
                  [fl_cmd, sorted(EMU_ENV.items())], fl_body)

            # v0.77: PLAY's own first step (its notes go out at once, so the take starts at once:
            # v0.76's exception, measured by hand on v0.76 before; now gated)
            f0_js = work / "flexlag0.json"
            f0_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_flexlag.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--step", "0", "--json", f0_js]

            def f0_body(tdir):
                rc, out = run("flexlag0 coupled", f0_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, out[-900:]
                lag = json.loads(f0_js.read_text())["numbers"].get("lag", {}) if f0_js.exists() else {}
                return True, (f"on the ColdFire and the DSP together: a take of IN, recorded by a recorder trig "
                              f"on step 1 as PLAY starts it, plays back on the step: lag {lag.get('samples')} "
                              f"samples ({lag.get('ms')} ms), correlation {lag.get('corr')}")
            later("flexlag0", "FLEX: a take on PLAY's own first step plays back on it, on both processors (coupled)",
                  "FLEX: a take on PLAY's own first step plays back on it, on both processors (coupled)",
                  [f0_cmd, sorted(EMU_ENV.items())], f0_body)

        # v0.52 FLEX MUTE SRC (owner, option B): knob H on REC SETUP turns it ON; a note on the SRC
        # track: its voices' frame LEVEL and FX sends 0 (the DSP's LEVEL too), the other voices' as
        # unmuted, its block after the chain (the TRK source) as loud; OFF gives them back
        if "ms_frame" in lay:
            mu_js = work / "mute.json"
            mu_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_mute.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--json", mu_js]

            def mu_body(tdir):
                rc, out = run("mute coupled", mu_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, out[-900:]
                return True, ("on the ColdFire and the DSP together: knob H on FLEX REC SETUP turns MUTE ON; the "
                              "SRC track's voices get LEVEL and FX sends 0 in the frame and the DSP, the other "
                              "voices' LEVEL unchanged, its block after the chain (the TRK source) as loud; OFF "
                              "gives LEVEL and the sends back; v0.57: none of it without a take, or while the "
                              "FLEX track is not playing (1b..1e)")
            later("mute", "FLEX MUTE SRC: the SRC track out of the mix, still recorded, on both processors (coupled)",
                  "FLEX MUTE SRC: the SRC track out of the mix, still recorded, on both processors (coupled)",
                  [mu_cmd, sorted(EMU_ENV.items())], mu_body)

        # 2026-12-04 (the User: a BRIGHT track stayed on the main): the cue's BRIGHT through both processors, the
        # ColdFire's own frame into the DSP; what the main-bus loop adds is read against the tracks' blocks
        if "cue_set" in lay:
            cb_js = work / "cuebus.json"
            cb_cmd = [a.coupled_py, "-u", "scripts/emu_coupled_cue.py", "--build", a.build, "--stock", a.stock,
                      "--snapshot", snap, "--json", cb_js]

            def cb_body(tdir):
                rc, out = run("cue bus coupled", cb_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, out[-900:]
                return True, ("on the ColdFire and the DSP together: BRIGHT and DIM on a stock note's track set the frame's "
                              "TO MAIN bit and zero its voices' sends; the DSP's main-bus loop adds every other "
                              "track's block and not T's (residual 0), T's own block sounds; off: T back on the bus "
                              "and its sends back; stock's own TO MAIN setting read the same, and kept over a cue; the switch's "
                              "crossfade (v1.0.1): the TO MAIN bit flips only while T's block is silent, the USB gain and "
                              "LEVEL step at most 1/8 a block")
            later("cuebus", "CUE DIM / BRIGHT: the cued track out of the DSP's main-bus loop, its own block kept, on both processors (coupled)", "CUE DIM / BRIGHT: the cued track out of the DSP's main-bus loop, its own block kept, on both processors (coupled)", [cb_cmd, sorted(EMU_ENV.items())], cb_body)

        # v0.95 (RIFT v0.54's 91a0a7ed0): HEAPTRAP's negative control: stock's free called on the allocator's own
        # state on the build must fail its process (exit 98), so every other emulator step's HEAPTRAP can fail
        hp_cmd = [a.venv, "-u", "scripts/emu_heaptrap_control.py", "--build", bdir, "--snapshot", snap]

        def hp_body(tdir):
            rc, out = run("heaptrap control", hp_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-600:]
            return True, ("stock's free called on the allocator's own state: the guard fails that process (exit 98), "
                          "so every other emulator step's HEAPTRAP can fail")
        later("heaptrap", "HEAPTRAP: its negative control (ColdFire)", "HEAPTRAP: its negative control (ColdFire)",
              [hp_cmd, sorted(EMU_ENV.items())], hp_body)

        # v0.96 (Ericxgao, PR #6 item 1; csrc/sampler/recclear.S, docs/record-clear.md): live recording's
        # step clear in one setter call. The same live take on the build and on it with the hook's 8 bytes
        # put back to stock: patterns and kit identical byte for byte; and --break (a wrong mask) must FAIL
        rc_cmd = [a.venv, "-u", "scripts/emu_recclear.py", "--build", bdir, "--snapshot", snap,
                  "--venv", a.venv]   # (its default is upstream's digikit venv path: absent here)

        def rc_body(tdir):
            rc, out = run("recclear", rc_cmd, logs, env=EMU_ENV, trace=tdir)
            if rc != 0 or "each fact passed" not in out:
                return False, out[-900:]
            rcb, outb = run("recclear --break", rc_cmd + ["--break"], logs, env=EMU_ENV, trace=tdir)
            if rcb == 0 or "FAIL  3 " not in outb:
                return False, "the negative control (a wrong mask in the batch) did not fail fact 3: " + outb[-600:]
            facts_ = [ln for ln in out.splitlines() if ln.startswith("PASS")]
            return True, "; ".join(f.split(": ", 1)[1] for f in facts_) + "; a wrong mask fails it"
        later("recclear", "live recording's step clear in one call: patterns identical to stock's, and its control (ColdFire)",
              "live recording's step clear in one call: patterns identical to stock's, and its control (ColdFire)",
              [rc_cmd, sorted(EMU_ENV.items())], rc_body)

        # v0.96's step fastpaths (PR #6's compiled checks of v0.79's PERFORM and tuning idle paths) is not here: those
        # idle skips were dropped in our v0.79.1 merge, with test/test_interrupt_fastpaths.py (the User's rule: only
        # the worst-case frame counts; docs/history/upstream-history.md v0.79 "For us")

        # v0.48 (impbox, the owner: "exact dt2"): STRT, LEN, LOOP's fine records (fmt.c
        # smp_fine), on the ColdFire emulator: swapped in on ONESHOT/STRETCH/REPITCH/BOUNCE,
        # every byte back on WaveTone, none on GRID/SLICE/WERP, a fresh machine's LEN 120.00
        fs_js = work / "fineswap.json"
        fs_cmd = [a.venv, "-u", "scripts/emu_fine_swap.py", "--build", a.build, "--snapshot", snap, "--json", fs_js]

        def fs_body(tdir):
            rc, out = run("fine swap", fs_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0:
                return False, "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:]
            return True, (f"{last}: STRT/LEN/LOOP carry FREQ's fine words while ONESHOT (all three), STRETCH, "
                          f"REPITCH, BOUNCE (STRT, LEN) is the active track; every byte of the records and "
                          f"runtime entries back on WaveTone; none on GRID, SLICE, WERP; a fine STRT kept "
                          f"through track changes; a fresh machine's LEN at 120.00")
        later("fineswap", "STRT/LEN/LOOP fine records swapped in and out (ColdFire)",
              "STRT/LEN/LOOP fine records swapped in and out (ColdFire)", [fs_cmd, sorted(EMU_ENV.items())], fs_body)

        # ... and STRT's knob: every knob step with the inputs of one of stock FREQ's makes
        # the same change (emu_fine_knob.py over emu_encoder_trace.py)
        fk_js = work / "fineknob.json"
        fk_cmd = [a.venv, "-u", "scripts/emu_fine_knob.py", "--build", a.build, "--snapshot", snap, "--json", fk_js]

        def fk_body(tdir):
            rc, out = run("fine knob", fk_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, out[-900:]
            return True, last[6:]
        later("fineknob", "STRT's knob against stock's fine FREQ (ColdFire)",
              "STRT's knob against stock's fine FREQ (ColdFire)", [fk_cmd, sorted(EMU_ENV.items())], fk_body)

        # 2026-11-11 (owner: "Open 13 closed controls, Moving controls, Feedback is okay for lfo";
        # docs/design/modulation/modulation-more.md, scripts/emu_modulation.py): the destination builder called for
        # LFO1-3 and MOD SETUP on WaveTone, FM TONE and PERC against stock's lists; the frame's LFO
        # path called by hand with LFO1 <-> LFO2 SPD at full depth (heard one frame late, bounded,
        # also at the speeds' extremes), and its cost against its bounds; the FLTR page's FREQ cell
        # drawing its heard-value line
        mo_js = work / "modulation.json"
        mo_cmd = [a.venv, "-u", "scripts/emu_modulation.py", "--build", a.build, "--snapshot", snap, "--json", mo_js]

        def mo_body(tdir):
            rc, out = run("modulation", mo_cmd, logs, env=EMU_ENV, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            if rc != 0 or not last.startswith("PASS"):
                return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
            return True, (f"{last[6:]}: every stock list kept, the 13 closed records and the other LFOs' "
                          f"controls added (never an LFO's own, never DEST); LFO1 -> LFO2 SPD heard one frame "
                          f"late, every cell in range, the cost under its bounds; the heard-value line drawn, "
                          f"redrawn and let go")
        later("modulation", "modulation: the destination lists, the LFO cascade, the moving controls (ColdFire)",
              "modulation: the destination lists, the LFO cascade, the moving controls (ColdFire)",
              [mo_cmd, sorted(EMU_ENV.items())], mo_body)

        # 6m2b. 2026-11-17 (the User: "why do we redraw the whole screen? we could redraw only the knob/line?"): a
        # moving line rewritten alone in BACK and its groups sent (csrc/modulation/moving.c mv_lines_only).
        # scripts/emu_line_redraw.py: the glass modelled from every group sent; after every step (MONOMACHINE's,
        # MACHINEDRUM's, ONESHOT's and WaveTone's pages, page changes, the meter, the routes popup and the inserts
        # overview over moving lines, the test channel's inverted glass) the glass is BACK and a full redraw then
        # draws exactly BACK; the cells left clean move alone; the cost against the full path
        if "mv_end" in lay:
            lo_work = work / "lineonly"
            lo_cmd = [a.venv, "-u", "scripts/emu_line_redraw.py", "--build", a.build, "--snapshot", snap,
                      "--work", lo_work]

            def lo_body(tdir):
                rc, out = run("lines alone", lo_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "LINES OK" in out
                return good, ("every step: the glass as a full redraw would draw it (pages, page changes, the meter, "
                              "the routes popup, the inserts overview, the inverted glass); the clean cells' lines "
                              "moved alone" if good else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:]
                              or out[-900:])
            later("lineonly", "moving lines updated alone: the glass always as a full redraw (ColdFire)",
                  "moving lines updated alone: the glass always as a full redraw (ColdFire)",
                  [lo_cmd, sorted(EMU_ENV.items())], lo_body)

        # 6m2c. 2026-11-17 (the User: "oscilloscope is creating cpu issues", "the ui [is] lagging behind"): the scope's
        # frames drawn alone (BACK copied, the scope drawn over it, stock's panel_diff), word-wise, and only when the
        # panel UART's ring is all but empty (csrc/scope/scope.c). scripts/emu_scope.py --proof: the UART at the unit's
        # 156,250 baud; every frame drawn alone has the strip v1's SET_PIXEL drawing gives for the same ring, pixel for
        # pixel, and a full redraw then draws exactly the glass
        # 2026-11-21 (gate gaps): every write of the scope's own code in its place (scripts/scope_area.py: scope_draw's
        # canvas pixels in x 18..127, rows 0..53; elsewhere only its C chunk and its stack), a stub's stray writes seen
        # (control); after the page out and in, a track change and back, the title's message runs out and a full redraw
        # draws the glass (a title left standing seen: control)
        if "scope_alone" in lay:
            sc_work = work / "scope"
            sc_cmd = [a.venv, "-u", "scripts/emu_scope.py", "--build", a.build, "--snapshot", snap, "--work", sc_work,
                      "--feed", "noise", "--proof"]

            def sc_body(tdir):
                rc, out = run("scope", sc_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "SCOPE OK" in out
                return good, ("every scope frame drawn alone as v1 drew it, a full redraw the same as the glass, the UART "
                              "at the unit's rate; every gain reached and drawn as the model, AUTO below x1 on full scale "
                              "with no edge-row pixel, back up to x16 when quiet; every write of its code in its place "
                              "(a stray write seen); the title back after every page and track change"
                              if good else "\n".join(l for l in out.splitlines() if "proof" in l or "area" in l
                                                     or "autozoom" in l or "FAIL" in l)[-900:] or out[-900:])
            later("scope", "the oscilloscope: its frames as v1 drew them, alone, never queued behind the panel UART; every gain x1/8..x16, AUTO below x1 on full scale and never on an edge row (ColdFire)",
                  "the oscilloscope: its frames as v1 drew them, alone, never queued behind the panel UART; every gain x1/8..x16, AUTO below x1 on full scale and never on an edge row (ColdFire)",
                  [sc_cmd, sorted(EMU_ENV.items())], sc_body)

        # 6m2d. 2026-11-20 (the User: the alert and the mixer pages' meters; scratch/mixer-overview.md): the meters on
        # Internal Mixer 2/5, 3/5, FX Mixer 4/5, External Mixer 5/5 exactly as the model draws them over stock's page
        # (every other pixel stock's), alone updates the glass a full redraw draws, nothing over Compressor 1/5, a SYN
        # page or the TEMPO screen, the latches' and the CLIP label's timing, the outputs in use
        if "mix_poll" in lay:
            mm_work = work / "mixmeter"
            mm_cmd = [a.venv, "-u", "scripts/emu_mixmeter.py", "--build", a.build, "--snapshot", snap, "--work", mm_work]

            def mm_body(tdir):
                rc, out = run("mixmeter", mm_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "MIXMETER OK" in out
                return good, ("the meters on 2/5..5/5 as the model over stock's pixels, every other pixel stock's; "
                              "updates alone the glass a full redraw draws; latches and the CLIP label on time; "
                              "the outputs in use" if good else
                              "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            later("mixmeter", "the MIXER pages' meters over stock's pixels, alone updates, latches and the CLIP label (ColdFire)",
                  "the MIXER pages' meters over stock's pixels, alone updates, latches and the CLIP label (ColdFire)",
                  [mm_cmd, sorted(EMU_ENV.items())], mm_body)

        # 6m2d2. 2026-11-21 (the User: "a MIXER OVERVIEW ... a LONG PRESS of FUNC + MOD", "all channels, return and main"):
        # csrc/inserts/ovw.c (FUNC + [MOD]'s press held back, the tap played on an early release), ovw_draw.c mix_view,
        # csrc/meter/mixer.c (the levels 10 a second). scripts/emu_mix_overview.py: a tap opens and steps stock's MIXER;
        # held a second the overview, pixel for pixel dnfw.overviews.outs_render with the levels and marks read back
        # (2026-11-21: the OUTPUTS overview in its place, every fixed-point output; Overbridge, USB audio, recording);
        # let go, the screen of before (over the MIXER: the MIXER page as before); another key: no overview; the cost
        # under 1 % of the CPU with every bar moving; stock 1.12 as the negative control
        if "mix_ovw_takes" in lay:
            mo_work = work / "mixovw"
            mo_cmd = [a.venv, "-u", "scripts/emu_mix_overview.py", "--build", a.build, "--snapshot", snap,
                      "--work", mo_work]

            def mo_body(tdir):
                rc, out = run("mixovw", mo_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "MIXER OVERVIEW OK" in out
                return good, ("FUNC + [MOD]: a tap stock's MIXER; held a second the overview as the model; let go, the "
                              "screen of before; the cost under 1 % of the CPU" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l or "cost" in l)[-900:] or out[-900:])
            mo_what = ("the OUTPUTS overview: FUNC + [MOD] held a second, every fixed-point output and its clip marks, "
                       "live; a tap still opens stock's MIXER; let go, the screen of before (ColdFire)")   # (the trace
            # folder is named after it: a longer one passes the file system's 255 bytes)
            later("mixovw", mo_what, mo_what, [mo_cmd, sorted(EMU_ENV.items())], mo_body)

        # 6m2d3. 2026-11-21 (the User: the CPU/RAM overview "on a long press of the METRONOME button and not FUNC
        # click-and-hold"; "SAMPLE BROWSER on a long press of PRESET"; 2026-11-28: "[TEMPO] double tap toggles the CPU
        # meter"): csrc/inserts/ovw.c. scripts/emu_long_keys.py: [TEMPO] and [PRESET] taps, half-second holds, FUNC + each
        # pixel for pixel stock 1.12's; [TEMPO] tapped twice the meter on and off (it stays up on other pages), held 6 s
        # the USB black box (gone at the release, no TEMPO screen); [PRESET] held a second the browser (LOAD TRK on a sample track, browse only otherwise; up
        # after the release, no PRESET menu); stock 1.12 as the negative control
        if "ovw_tempo_opens" in lay:
            lk_work = work / "longkeys"
            lk_cmd = [a.venv, "-u", "scripts/emu_long_keys.py", "--build", a.build, "--snapshot", snap,
                      "--work", lk_work]

            def lk_body(tdir):
                rc, out = run("longkeys", lk_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "LONG KEYS OK" in out
                return good, ("[TEMPO] and [PRESET]: taps and FUNC combos as stock; held a second the meter and the "
                              "browser" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            lk_what = ("[TEMPO] tapped twice: the meter on/off (NO off, knobs dropped while up); held 1 s: the meter "
                       "while held, 6 s: the USB black box; [PRESET] held 1 s: the sample browser; taps and FUNC combos as "
                       "stock (ColdFire)")
            later("longkeys", lk_what, lk_what, [lk_cmd, sorted(EMU_ENV.items())], lk_body)
        # 2026-12-25 (the User, on the DN2: "sample browser got unresponsive. up/down is not working"): opened over the FX page,
        # DOWN stepped that page under it. scripts/emu_browser_keys.py: over each page UP and DOWN move the browser alone
        if "smp_fb_open" in lay:
            bk_cmd = [a.venv, "-u", "scripts/emu_browser_keys.py", "--build", a.build, "--snapshot", snap,
                      "--work", work / "browserkeys"]

            def bk_body(tdir):
                rc, out = run("browserkeys", bk_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "BROWSER KEYS OK" in out
                return good, ("the browser's arrows are its own over every page" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            bk_what = "the sample browser over every page: UP and DOWN are its own, the page under it does not step (ColdFire)"
            later("browserkeys", bk_what, bk_what, [bk_cmd, sorted(EMU_ENV.items())], bk_body)

        # 6m2d3a. 2026-12-15 (the User: "a double press on the PRESET key opens the preset list directly"): csrc/inserts/ovw.c.
        # scripts/emu_preset_double.py: one tap the stock menu; two taps within 0.3 s the preset list (stock's own LOAD of the
        # menu), pixel for pixel stock's menu + YES, whatever item the menu's cursor is on; two taps far apart the menu opened
        # and closed; 2026-12-16: the list's NO after a double press the screen before, after PRESET and YES the menu; 2026-12-17: its YES
        # loads the preset as stock's YES and, after a double press, leaves the screen before too; stock 1.12 the control
        if "ovw_preset_dbl" in lay:
            pd_work = work / "preset2x"
            pd_cmd = [a.venv, "-u", "scripts/emu_preset_double.py", "--build", a.build, "--snapshot", snap,
                      "--work", pd_work]

            def pd_body(tdir):
                rc, out = run("preset2x", pd_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "PRESET DOUBLE OK" in out
                return good, ("[PRESET] twice: the preset list as the menu's LOAD; once or far apart: stock's menu" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            pd_what = ("[PRESET] pressed twice (the second within 0.3 s of the first tap's release) opens the preset list, "
                       "its NO and its YES (the preset loaded) the screen before; one tap, two far apart and PRESET, YES, "
                       "NO or YES are stock's (ColdFire)")
            later("preset2x", pd_what, pd_what, [pd_cmd, sorted(EMU_ENV.items())], pd_body)

        # 6m2d3a2. 2026-12-16 (the User, on the DN2: browsing presets on 2.0 played nothing): stock's preset list plays its
        # own preview sound, never the kit's, so load on use never wanted a previewed genie. scripts/emu_preset_preview.py:
        # a MACHINEDRUM preset previewed is LOADed (both parts, LIVE), let go on the next preset and when the list closes;
        # a stock preset asks for nothing; the kit unchanged (csrc/sampler/lou.c "The preset preview")
        if "lou_pv_type" in lay:
            pv_work = work / "pvlamp"
            pv_cmd = [a.venv, "-u", "scripts/emu_preset_preview.py", "--build", a.build, "--snapshot", snap,
                      "--work", pv_work]

            def pv_body(tdir):
                rc, out = run("pvlamp", pv_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "PRESET PREVIEW OK" in out
                return good, ("the previewed genie loaded while previewed, let go after; stock presets ask nothing" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            pv_what = ("the preset list's preview of a genie machine: loaded while previewed, unloaded on the next preset "
                       "and when the list closes; a stock preset asks for nothing; the meter's DSP RAM row shows what a genie takes (ColdFire)")
            later("pvlamp", pv_what, pv_what, [pv_cmd, sorted(EMU_ENV.items())], pv_body)

        # 6m2d3a3. 2026-12-22 (the User: "a preset, unless i am wrong, load/set the whole track"): the inserts travel with the
        # sound (csrc/inserts/snd.c, WT_INS). scripts/emu_preset_load.py: stock's PRESET, YES, DOWN, YES with a stock preset
        # (no record: ENV2, the swaps and both inserts cleared) and with one carrying them (set), the control, an edit
        # written into the sound and SAVEd with it, an old project's record imported once into every kit
        if "ins_snd_poll" in lay:
            pl_work = work / "presetload"
            pl_cmd = [a.venv, "-u", "scripts/emu_preset_load.py", "--build", a.build, "--snapshot", snap,
                      "--work", pl_work]

            def pl_body(tdir):
                rc, out = run("presetload", pl_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "PRESET LOAD OK" in out
                return good, ("a preset sets ENV2, the swaps and the inserts; a stock preset clears them; old projects imported"
                              if good else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            pl_what = ("a preset loaded into a track sets the whole track: ENV2, FX 1/3's swaps and INSERT 1/2 from the preset, "
                       "OFF from a stock preset; the inserts written into the sound and SAVEd with it; an old project's "
                       "inserts imported once into every kit (ColdFire)")
            later("presetload", pl_what, pl_what, [pl_cmd, sorted(EMU_ENV.items())], pl_body)

        # 6m2d3a2b. 2026-12-20 (the User: third-party lamps are ONE entry, OTHER, not one a machine): the ENGINE list's OTHER
        # row (csrc/presets/engfilt.c, docs/design/ui/engine-filter.md), opened with the keys, with no wide machine, a
        # Wishes-owned one and the test lamp's two in; OTHER ticked keeps the test lamp's presets alone (scripts/emu_eng_other.py)
        if "eng_shown" in lay:
            eo_work = work / "engother"
            eo_cmd = [a.venv, "-u", "scripts/emu_eng_other.py", "--build", a.build, "--snapshot", snap, "--work", eo_work]

            def eo_body(tdir):
                rc, out = run("engother", eo_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "ENGINE OTHER OK" in out
                return good, ("OTHER listed only with a third-party wide machine in; its presets alone kept" if good else
                              "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            eo_what = "the preset ENGINE list with lamps' wide machines in: ONE OTHER row for every third-party lamp's machines, none for Wishes' own; ticked, it keeps their presets alone (ColdFire)"
            later("engother", eo_what, eo_what, [eo_cmd, sorted(EMU_ENV.items())], eo_body)

        # 6m2d3a2c. 2026-12-22 (the User: "in preset selector, could funct+left/right move bank per bank ?", banks only): FUNC +
        # LEFT / RIGHT steps stock's bank filter (csrc/presets/bankstep.c), checked against stock's own SEL BANK and plain
        # LEFT (scripts/emu_bank_step.py)
        if "bks_steps" in lay:
            bk_work = work / "bankstep"
            bk_cmd = [a.venv, "-u", "scripts/emu_bank_step.py", "--build", a.build, "--snapshot", snap, "--work", bk_work]

            def bk_body(tdir):
                rc, out = run("bankstep", bk_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "BANK STEP OK" in out
                return good, ("FUNC + arrows step the bank A..H as SEL BANK would; plain LEFT opens SORTING" if good else
                              "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            bk_what = "FUNC + LEFT / RIGHT in the preset list steps stock's bank filter A..H, wrapping (ALL to A or H), shown in our message box; the list as stock's SEL BANK gives it; plain LEFT still opens SORTING (ColdFire)"
            later("bankstep", bk_what, bk_what, [bk_cmd, sorted(EMU_ENV.items())], bk_body)

        # 6m2d3a2. 2026-12-16 (the User: "the keys dont work while in the cpu/dsp meter"; "like on other pages. this page
        # should not be special"): csrc/meter/meter.c mtr_key, covered. scripts/emu_meter_keys.py: each key from the SYN page
        # with the meter off and on, fresh machines: the same state words and views; PTN's and SONG's views over the meter
        # pixel for pixel, the meter back after; NO after the others the meter-off screen; stock 1.12 the control
        if "mtr_covers" in lay:
            mk_work = work / "meterkeys"
            mk_cmd = [a.venv, "-u", "scripts/emu_meter_keys.py", "--build", a.build, "--snapshot", snap,
                      "--work", mk_work]

            def mk_body(tdir):
                rc, out = run("meterkeys", mk_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "METER KEYS OK" in out
                return good, ("the keys with the meter on as with it off; stock's views over it" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            mk_what = ("with the meter on, TRK + a trig, a trig, KEYBOARD, PTN and SONG do what they do with it off (stock's state words, views and screen); PTN's and SONG's own views win the glass, the meter back after (ColdFire)")
            later("meterkeys", mk_what, mk_what, [mk_cmd, sorted(EMU_ENV.items())], mk_body)

        # 6m2d3a2. 2026-12-27 (2.1.1, the User: "in cpu monitor, going right we would have a "live" readyness, with indications
        # of what should be reduced to gain"; "Meter takes LEFT/RIGHT"): csrc/meter/ready.c, meter.c mtr_key's plain arrows.
        # scripts/emu_ready.py: from the SYN page, RIGHT with the meter off stock's; on, the READY page, its figures and gains
        # exactly dnfw.load.ready's (the init project, then FILTER 2 SVF on T3: OVER); a knob dropped; LEFT back; NO off, the
        # page as before; FUNC + RIGHT and RIGHT under PTN's view stock's; a page key off; stock 1.12 the control
        if "rdy_st" in lay:
            rd_work = work / "ready"
            rd_cmd = [a.venv, "-u", "scripts/emu_ready.py", "--build", a.build, "--snapshot", snap, "--work", rd_work]

            def rd_body(tdir):
                rc, out = run("ready", rd_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "READY PAGE OK" in out
                return good, ("the READY page on RIGHT, its figures and gains as dnfw.load.ready's; the arrows' other uses "
                              "stock's" if good else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            rd_what = ("RIGHT on the system meter shows the READY page, its figures and gains as dnfw.load.ready's; LEFT back, NO off, the page as before; FUNC + RIGHT and covered RIGHT stock's (ColdFire)")
            later("ready", rd_what, rd_what, [rd_cmd, sorted(EMU_ENV.items())], rd_body)

        # 6m2d3a3. (2.2.0) CMP3's ColdFire module (csrc/cmp3/module.c, the wish-fx lamp's kind 3 entry; LAMPS STATUS op 5
        # passed on the DN2 2026-12-28). scripts/emu_cmp3_pages.py builds it for this build's CF key, places it as the
        # power-on loader would, and checks the Compressor page (FUNC + MOD): without it stock's; with it page 1 stock's
        # glass, FUNC taps through TYPE and LOW MID HIGH, TYPE CMP3 taking page 1's references, the band knobs' ends and
        # FUNC + turn defaults, WORDS (op 5) exactly dnfw.cmp3.design.effective, page 1's THR moving every band, NO back;
        # (12-28) a panel turn on page 1 moves THR's kit word as on stock 1.12 (stock's ui1200M, the control), WORDS follow,
        # and on a band page the same turn never moves the kit's word (the negative control)
        if "cf_hook" in lay and "cmp3_ptr" in W.SPEC.get("c_text_symbols", {}):
            c3p_cmd = [a.venv, "-u", "scripts/emu_cmp3_pages.py", "--build", a.build, "--snapshot", snap,
                       "--stock-snapshot", snap.parent / "ui1200M.snap", "--json", work / "cmp3pages.json"]

            def c3p_body(tdir):
                rc, out = run("cmp3pages", c3p_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "CMP3 PAGES OK" in out
                return good, ("CMP3's pages, TYPE, the bands and WORDS as the design's" if good
                              else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            c3p_what = ("CMP3's ColdFire module on the Compressor page: page 1 stock's, FUNC taps through TYPE and the three bands, the references, the knobs' ends and defaults, WORDS as dnfw.cmp3.design's offset rule, NO back (ColdFire)")
            later("cmp3pages", c3p_what, c3p_what, [c3p_cmd, sorted(EMU_ENV.items())], c3p_body)

        # 6m2d3a3b. (2.2.0, POOL22) a lamp absent or its module refused leaves the unit usable: scripts/emu_cf_absent.py
        # leaves each Wishes lamp's module out of what the power-on loader leaves (dnfw.mods.platform.emu_runtime,
        # DNFW_EMU_CF_ABSENT), one at a time and then all, and walks their pages: the hooks are the stub (stock's page)
        if "cf_chain" in lay and "fxs_open" in lay:
            cfa_cmd = [a.venv, "-u", "scripts/emu_cf_absent.py", "--build", a.build, "--snapshot", snap,
                       "--json", work / "cfabsent.json"]

            def cfa_body(tdir):
                rc, out = run("cfabsent", cfa_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "ABSENT OK" in out
                return good, ("every lamp's module absent: stock's pages, no exception, no fault" if good
                              else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            cfa_what = ("each Wishes lamp's ColdFire module absent (one at a time, then all): its hooks the stub, its pages walked (FX 1/3's long push, the send pages' TYPE and FUNC, the Compressor page), no exception, no fault, the UI still answering (ColdFire)")
            later("cfabsent", cfa_what, cfa_what, [cfa_cmd, sorted(EMU_ENV.items())], cfa_body)

        # 6m2d3a2. 2026-12-17 (the User: "fix it once for all. this problem comes back every 2 days"): remote turns. Stock's knob
        # step keeps a rest that eats the first ~8 counts after a pause; a remote turn is one or two records, so `dn2ui turn B +5`
        # moved nothing on the DN2 (2026-11-14, 12-14, 12-15, 12-17). csrc/devtest dt_knob empties it for the channel's own
        # records. scripts/emu_remote_turn.py drives dn2tools' own Keys through smp_rx (the stock-booted ui1200M, the build
        # installed): every turn after a pause moves ATK / LEVEL, no record eaten, BUILDINFO's TURN set; the control empties the
        # rest itself (a failure is the rest's doing). Main 8b33cd9e, before the fix: every turn eaten (its negative control)
        if "smp_rx" in lay:
            rt_cmd = [a.venv, "-u", "scripts/emu_remote_turn.py", "--build", a.build, "--stock-image", a.stock,
                      "--snapshot", snap.parent / "ui1200M.snap", "--json", work / "remoteturn.json"]

            def rt_body(tdir):
                rc, out = run("remoteturn", rt_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and out.rstrip().endswith("PASS")
                return good, ("remote turns after a pause move ATK and LEVEL, no record eaten by the knob's rest; TURN in "
                              "BUILDINFO; the control moves" if good else
                              "\n".join(l for l in out.splitlines() if l.startswith("FAIL"))[-900:] or out[-900:])
            rt_what = ("remote turns through the test channel move the knob: dn2tools' own turns after a pause, as SysEx "
                       "through the link's receive path, never eaten by stock's knob rest (TURN in BUILDINFO); the rest "
                       "emptied by the harness the control (ColdFire)")
            later("remoteturn", rt_what, rt_what, [rt_cmd, sorted(EMU_ENV.items())], rt_body)

        # 6m2d3b. 2026-12-01 (the User: "All our own pages/overlays: NO always exits"): scripts/emu_no_exits.py: each page
        # or overlay of ours opened from its stock page, NO tapped: closed, the stock page under it exactly as before;
        # stock 1.12 (ui1200M) the control: NO on those stock pages changes nothing
        if "fxp_up" in lay and "mtr_no_offs" in lay:
            ne_work = work / "noexits"
            ne_cmd = [a.venv, "-u", "scripts/emu_no_exits.py", "--build", a.build, "--snapshot", snap,
                      "--stock-snapshot", snap.parent / "ui1200M.snap", "--work", ne_work]

            def ne_body(tdir):
                rc, out = run("noexits", ne_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "NO EXITS OK" in out
                return good, ("NO closes every page and overlay of ours, the stock page under it as before" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            ne_what = ("NO exits every page and overlay of ours, the stock page under it as before; stock's NO there changes "
                       "nothing (ColdFire)")
            later("noexits", ne_what, ne_what, [ne_cmd, sorted(EMU_ENV.items())], ne_body)

        # 6m2d4. 2026-11-22 (the User, an OS upgrade sent with the scope up, stock's UPGRADE OS NOW? hidden under it:
        # "we should make sure all our screens are not showing on top of the upgrade stuff for sure. bug!"): page.c
        # wr_dialog_up, one check for every screen of ours. scripts/emu_dialogs.py: with each overlay up, Transfer's
        # whole upload arrives over the RPC; stock's receiving screen and its question on the glass, pixel for pixel the
        # control's (no overlay); the scope, overviews and big meter closed
        if "wr_dialog_draws" in lay:
            dg_work = work / "dialogs"
            dg_cmd = [a.venv, "-u", "scripts/emu_dialogs.py", "--build", a.build, "--snapshot", snap,
                      "--work", dg_work]

            def dg_body(tdir):
                rc, out = run("dialogs", dg_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "DIALOGS OK" in out
                return good, ("an OS upgrade's screens and question over every overlay of ours, as stock's" if good else
                              "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            dg_what = "our screens never over stock's system dialogs: an OS upgrade arriving (receiving screen, UPGRADE OS NOW?) with the scope, the overviews, the big meter or the browser up shows stock's screens pixel for pixel; those overlays close (ColdFire)"
            later("dialogs", dg_what, dg_what, [dg_cmd, sorted(EMU_ENV.items())], dg_body)

        # 6m2d5. 2026-11-25 (the User: "some of our page resist the screen saver. the paging dots remained while the
        # rest of the screen was off"): stock's saver is a TimeoutView that fills the glass black; page.c wr_saver_up
        # counts it as a stock dialog. scripts/emu_saver.py brings stock's own saver up (the UI loop's idle count set
        # just short of its limit) on each page that carries a drawing of ours, and with the scope up
        if "wr_dialog_draws" in lay:
            sv_work = work / "saver"
            sv_cmd = [a.venv, "-u", "scripts/emu_saver.py", "--build", a.build, "--snapshot", snap, "--work", sv_work]

            def sv_body(tdir):
                rc, out = run("saver", sv_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "SAVER OK" in out
                return good, ("the glass black under stock's screen saver on every page of ours, back at a key" if good
                              else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            sv_what = "nothing of ours over stock's screen saver: on FLTR's, AMP's and FX's page dots and with the scope up, the glass black while the saver is up, and back at a key (ColdFire)"
            later("saver", sv_what, sv_what, [sv_cmd, sorted(EMU_ENV.items())], sv_body)

        # 6m2d5b. 2.2.0 GROOVE (csrc/groove, docs/design/modulation/groove.md): scripts/emu_groove.py, stock's own sequencer
        # tick; every built step's queue time, base time and callback time. off: the trace is --stock's, bit for bit; on (the
        # page through the keys: S62, DRIFT 20) and clamp (LEN 2, 1 / 95, per track): every step as dnfw.groove.offset,
        # and its own negative controls (a wrong groove mismatches; on --stock, no GROOVE, must FAIL its check)
        if "gr_cur" in lay:
            gr_work = work / "groove"
            gr_snap = snap.parent / "ui1200M.snap"
            gr_base = [a.venv, "-u", "scripts/emu_groove.py", "--build", a.build,
                       "--snapshot", gr_snap if gr_snap.exists() else snap, "--work", gr_work]
            gr_runs = (("off", ["--scenario", "off"], 0), ("offstock", ["--scenario", "off", "--stock"], 0),
                       ("on", ["--scenario", "on"], 0), ("clamp", ["--scenario", "clamp"], 0),
                       ("onstock", ["--scenario", "on", "--stock"], 1))
            gr_cmds = [[*gr_base, *args, "--json", gr_work / f"{name}.json"] for name, args, _ in gr_runs]

            def gr_body(tdir):
                gr_work.mkdir(parents=True, exist_ok=True)
                digests = {}
                for (name, _, want_rc), cmd in zip(gr_runs, gr_cmds):
                    rc, out = run("groove", cmd, logs, env=EMU_ENV, trace=tdir)
                    line = next((l for l in out.splitlines() if l.startswith("emu_groove ")), "")
                    if rc != want_rc or not line:
                        why = "the negative control passed (no GROOVE, its check must fail)" if want_rc else line[-700:]
                        return False, f"{name}: {why or out[-700:]}"
                    digests[name] = json.loads(line.split(": ", 1)[1])["digest"]
                if digests["off"] != digests["offstock"]:
                    return False, f"GROOVE off is not stock: trace {digests['off']} vs stock's {digests['offstock']}"
                return True, ("off: every step's times stock's bit for bit; on (S62, DRIFT 20, set on the page) and "
                              "clamp: every step as dnfw.groove; the negative controls fail")
            gr_what = "GROOVE: off, the sequencer's every queue time stock's; on, each step at the pattern's groove (dnfw.groove), never before now; the page by [PTN] + [TEMPO] (ColdFire)"
            later("groove", gr_what, gr_what, [*gr_cmds, sorted(EMU_ENV.items())], gr_body)

        # 6m2d5c. 2.2.0 the envelope followers FOL1 / FOL2 (csrc/follow, docs/design/modulation/followers.md):
        # scripts/emu_follow.py, the build's own frame with FOL routes and the followers' field in every sound, the DSP's tap
        # levels written each frame: each follower as dnfw.follow, each voice's row its track's, each routed cell the
        # matrix's route of it; an OFF track's routes add nothing; constant cost. Its negative control (--control: the
        # model one tap off) must FAIL
        if "fol_frame" in lay:
            fo_work = work / "follow"
            fo_base = [a.venv, "-u", "scripts/emu_follow.py", "--build", a.build, "--snapshot", snap]
            fo_runs = (("exact", ["--scenario", "exact,cost"], 0), ("control", ["--scenario", "exact", "--control"], 1),
                       ("packet", ["--scenario", "packet"], 0), ("nofeed", ["--scenario", "packet", "--no-feed"], 1))
            fo_cmds = [[*fo_base, *args, "--json", fo_work / f"{name}.json"] for name, args, _ in fo_runs]

            def fo_body(tdir):
                fo_work.mkdir(parents=True, exist_ok=True)
                for (name, _, want_rc), cmd in zip(fo_runs, fo_cmds):
                    rc, out = run("follow", cmd, logs, env=EMU_ENV, trace=tdir)
                    if rc != want_rc or ("PASS: follow" if want_rc == 0 else "FAIL: ") not in out:
                        why = "the negative control passed (the model one tap off must mismatch)" if want_rc else out[-900:]
                        return False, f"{name}: {why}"
                return True, ("every follower, row and FOL-routed cell as dnfw.follow and the matrix's route, every frame; the "
                              "DSP's levels packets through mix_lvl_in move them; an OFF track adds nothing; constant cost; "
                              "the negative controls (the model one tap off, no packet) fail")
            fo_what = "the envelope followers FOL1 / FOL2: each a sound's field, each frame as dnfw.follow, routed through the matrix as ENV1's; constant cost (ColdFire)"
            later("follow", fo_what, fo_what, [*fo_cmds, sorted(EMU_ENV.items())], fo_body)

        # 6m2d6. 2026-11-26 (the User: the DN2 stops answering USB SysEx, its port still listed; docs/research/coldfire/usb-stall.md):
        # scripts/emu_usb_stall.py, stock's USB path with the controller's few registers modelled: our pushes and replies
        # never spin or wait in stock's sender (a host reading nothing); the USB black box (csrc/livectl/usbbox.c) read
        # through 39 USBBOX and shown with [TEMPO] held 6 s; the receive path's faults, closed when the build has usbrx.c
        if "ubx_req" in lay:
            us_work = work / "usbstall"
            us_cmd = [a.venv, "-u", "scripts/emu_usb_stall.py", "--build", a.build, "--snapshot", snap,
                      "--work", us_work]

            def us_body(tdir):
                rc, out = run("usbstall", us_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "USBSTALL OK" in out
                return good, ("our USB sends never spin or wait on a silent host; the black box as the memory; the "
                              "receive path's faults as the build has them" if good
                              else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            us_what = dict(EMU)["usbstall"]
            later("usbstall", us_what, "the USB SysEx stall (ColdFire)", [us_cmd, sorted(EMU_ENV.items())], us_body)

        # 6m2d6a. 2026-12-05 (docs/design/sampling/cue-usb.md section 12): scripts/emu_usb_cue4.py, USB CUE's 4 channels to a
        # high-speed host and USB AUDIO/MIDI byte for byte stock's (control: stock's image)
        if "usbcue4" in lay:
            u4_work = work / "usbcue4"
            u4_cmd = [a.venv, "-u", "scripts/emu_usb_cue4.py", "--build", a.build, "--snapshot", snap, "--work", u4_work]

            def u4_body(tdir):
                rc, out = run("usbcue4", u4_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "USBCUE4 OK" in out
                return good, ("USB AUDIO/MIDI: stock's bytes; USB CUE: 4 channels, whole frames, in order; re-enumeration on a hand change"
                              if good else "\n".join(ln for ln in out.splitlines() if "BAD" in ln)[-900:] or out[-900:])
            u4_what = dict(EMU)["usbcue4"]
            later("usbcue4", u4_what, "USB CUE's 4 channels (ColdFire)", [u4_cmd, sorted(EMU_ENV.items())], u4_body)

        # 6m2d6b. 2026-11-29 (docs/design/system/usb-fs-audio.md): scripts/emu_usb_fs.py, hook P at 0x40006f94: mode 5's SETUP
        # packets with the port speed forced to full speed and to high speed, against stock's own image
        if "usbfs_rec" in lay:
            uf_work = work / "usbfs"
            uf_cmd = [a.venv, "-u", "scripts/emu_usb_fs.py", "--build", a.build, "--snapshot", snap, "--work", uf_work]

            def uf_body(tdir):
                rc, out = run("usbfs", uf_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "USBFS OK" in out
                return good, ("full speed: the full-speed descriptors and setup; high speed: stock's words; other modes untouched"
                              if good else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            uf_what = dict(EMU)["usbfs"]
            later("usbfs", uf_what, "full-speed USB AUDIO/MIDI, stage 1 (ColdFire)", [uf_cmd, sorted(EMU_ENV.items())], uf_body)

        # 6m2d6c. 2026-12-17 (docs/design/system/usb-temp-mode.md): scripts/emu_usb_tmp.py, 87 USB MODE (csrc/usbfs/usbtmp.c):
        # a host's app switches the USB mode for a while; the same rig as usbfs, stock's own switch as the control
        if "ut_rx" in lay:
            ut_work = work / "usbtmp"
            ut_cmd = [a.venv, "-u", "scripts/emu_usb_tmp.py", "--build", a.build, "--snapshot", snap, "--work", ut_work]

            def ut_body(tdir):
                rc, out = run("usbtmp", ut_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "USBTMP OK" in out
                return good, ("the reply before the switch, the refusals and their controls, the ends, the notes, stock's own switch's state"
                              if good else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            later("usbtmp", dict(EMU)["usbtmp"], "87 USB MODE, a host's temporary USB mode (ColdFire)", [ut_cmd, sorted(EMU_ENV.items())], ut_body)

        # 6m2d6d. 2026-12-25 (docs/design/system/usb-transfer-mode.md): scripts/emu_usb_xfer.py, USB TRANSFER (csrc/usbfs/usbxfer.c):
        # a USB mode of our own, raw blocks into the sample library; the usbtmp rig, this script the controller and the +Drive
        if "xf_entry" in lay:
            xf_work = work / "usbxfer"
            xf_cmd = [a.venv, "-u", "scripts/emu_usb_xfer.py", "--build", a.build, "--snapshot", snap, "--work", xf_work]

            def xf_body(tdir):
                rc, out = run("usbxfer", xf_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "USBXFER OK" in out
                return good, ("the mode in and out, the descriptors, the blocks on the +Drive, every bad block refused, the ends"
                              if good else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            later("usbxfer", dict(EMU)["usbxfer"], "USB TRANSFER, raw blocks into the sample library (ColdFire)", [xf_cmd, sorted(EMU_ENV.items())], xf_body)

        # 6m2d7. 2026-11-28 (the User: "the unit cannot cope with transfer plus daily duties"): csrc/sampler/pause.c, a
        # transfer message with the "pause engine" bit (bit 15 of its seq, 7D 01 or 7D 03) puts TRANSFER: ENGINE PAUSED
        # over the page and skips our UI work that can wait until 2 s after the last one. scripts/emu_xfer_pause.py: the
        # same messages without the bit as the negative control
        if "xfer_wants_pause" in lay:
            xp_work = work / "xferpause"
            xp_cmd = [a.venv, "-u", "scripts/emu_xfer_pause.py", "--build", a.build, "--snapshot", snap,
                      "--work", xp_work]

            def xp_body(tdir):
                rc, out = run("xferpause", xp_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "XFER PAUSE OK" in out
                return good, ("the pause bit: the message up and our waiting polls skipped, back 2 s after the last; "
                              "without the bit nothing" if good
                              else "\n".join(l for l in out.splitlines() if "BAD" in l)[-900:] or out[-900:])
            xp_what = dict(EMU)["xferpause"]
            later("xferpause", xp_what, "the transfer pause (ColdFire)", [xp_cmd, sorted(EMU_ENV.items())], xp_body)

        # 6m2d8. 2026-12-12: our +Drive sectors and stock's DMA (scripts/emu_dma_secs.py). Stock's block read fills a
        # 16-aligned whole-sector destination by eSDHC DMA, and the RAM guard refuses a DMA write into a chunk the build
        # places; the steps above that take these paths play the +Drive from Python (a harness write, never DMA to the
        # guard) or read zeros into zeros. Here every path runs stock's own read against the emulated card holding bytes
        # that are never zero: no destination inside a placed chunk (pages.DMA_SEC), the RAM guard in the process
        if "mt_slotchk_load_hook" in lay:
            ds_work = work / "dmasecs"
            ds_cmd = [a.venv, "-u", "scripts/emu_dma_secs.py", "--build", a.build, "--snapshot", snap, "--work", ds_work]

            def ds_body(tdir):
                rc, out = run("dmasecs", ds_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "DMA SECS OK" in out
                return good, ("every path's reads by stock's own driver, its DMA, none into a placed chunk; the RAM guard "
                              "quiet" if good
                              else "\n".join(l for l in out.splitlines() if "BAD" in l or "CODEGUARD" in l)[-900:]
                              or out[-900:])
            later("dmasecs", dict(EMU)["dmasecs"], "our +Drive sectors and stock's DMA (ColdFire)",
                  [ds_cmd, sorted(EMU_ENV.items())], ds_body)

        # 6m2e. 2026-11-20 (the User on the unit: "cpu is 94%", "we need to optimise mixer pages"): stock redraws the
        # MIXER pages in full 30 times a second and our meters with every draw; the User: "10 per sec is fine" (held in
        # mixer.c mix_dirty, a key or knob drawn at once); the meters' cost on each page with every meter moving (on
        # against off, the panel UART at the unit's rate) and a full draw's meters under scripts/emu_mixcpu.py's LIMITS,
        # so it cannot grow back unseen
        if "mix_poll" in lay:
            mc_work = work / "mixcpu"
            mc_cmd = [a.venv, "-u", "scripts/emu_mixcpu.py", "--build", a.build, "--snapshot", snap, "--work", mc_work,
                      "--check"]

            def mc_body(tdir):
                rc, out = run("mixcpu", mc_cmd, logs, env=EMU_ENV, trace=tdir)
                good = rc == 0 and "MIXCPU OK" in out
                return good, ("stock's MIXER redraws at 10 a second, a knob drawn at once; the meters' CPU on 2/5..5/5 under its ceilings"
                              if good else "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:])
            later("mixcpu", "the MIXER pages' CPU: stock's redraws held to 10 a second (a key or knob at once), a full draw's meters, what they add on each page, under their ceilings (ColdFire)",
                  "the MIXER pages' CPU: stock's redraws held to 10 a second (a key or knob at once), a full draw's meters, what they add on each page, under their ceilings (ColdFire)",
                  [mc_cmd, sorted(EMU_ENV.items())], mc_body)

        # 6m3. lfowaves (2026-11-14, the User: "Port both"; docs/design/modulation/lfo-112-port.md): when the shipped build carries it
        from dnfw.mods import SHIPPED as SHIPPED_MODS   # noqa: PLC0415  (the patcher's list)
        if "lfowaves" in SHIPPED_MODS:
            lw_js = work / "lfowaves.json"
            lw_cmd = [a.venv, "-u", "scripts/emu_lfowaves.py", "--build", a.build, "--snapshot", snap, "--json", lw_js]

            def lw_body(tdir):
                rc, out = run("lfowaves", lw_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, ("stock's seven waves unchanged; STEP PULS NOIS TRAP WTB1 WTB2 WTB3 each moving its "
                              "destination with its own shape, reachable through the cascade, named and drawn")
            later("lfowaves", "LFO waveforms: the seven new waves modulating and drawn (ColdFire)",
                  "LFO waveforms: the seven new waves modulating and drawn (ColdFire)",
                  [lw_cmd, sorted(EMU_ENV.items())], lw_body)

        # 2.2.0 (the User, 12-27: Digiwerk's random-melody LFO and Turing arp, docs/design/modulation/dejavu-tm.md):
        # the Deja vu waves on lfo_fast (WAVE 14..23, each check with its control: WAVE 13, what main plays; DV-F on a
        # tuning row; a MIDI track) and the arp's modes 5..107 in the arp step (UP the control)
        if "dv_wave_s" in lay:
            dv_js = work / "dejavu.json"
            dv_cmd = [a.venv, "-u", "scripts/emu_dejavu.py", "--build", a.build, "--snapshot", snap, "--json", dv_js]

            def dv_body(tdir):
                rc, out = run("dejavu", dv_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l)[-900:] or out[-900:]
                return True, ("DV-F and the scale waves hold their loop's values (2 on MODE 0, 8 repeating on MODE 2), "
                              "SPH 0 changes them; on WAVETONE's TUN1 every scale wave a note of its scale, DV-F and a "
                              "MIDI track not rounded; WAVE 13 (the control) fails the loop check; named DV-F .. KEY")
            later("dejavu", "Deja vu LFO waves (Digiwerk's): DV-F, DV-T and the scale waves looping, rounded to their scale on a tuning row, named (ColdFire)",
                  "Deja vu LFO waves (Digiwerk's): DV-F, DV-T and the scale waves looping, rounded to their scale on a tuning row, named (ColdFire)",
                  [dv_cmd, sorted(EMU_ENV.items())], dv_body)
        if "am_mode" in lay:
            ta_js = work / "tmarp.json"
            ta_cmd = [a.venv, "-u", "scripts/emu_tmarp.py", "--build", a.build, "--snapshot", snap, "--json", ta_js]

            def ta_body(tdir):
                rc, out = run("tmarp", ta_cmd, logs, env=EMU_ENV, trace=tdir)
                last = out.strip().splitlines()[-1] if out.strip() else ""
                if rc != 0 or not last.startswith("PASS"):
                    return False, "\n".join(l for l in out.splitlines() if "FAIL" in l or "MODE" in l)[-1200:] or out[-900:]
                return True, ("the arp step with C4 E4 G4 held: UP one order (the control), SHUF each cycle the three notes "
                              "in new orders, RAND held notes with repeats, TM's loop in C major repeating every LEN at LOOP "
                              "CHANGE 0 and changing at 100, MODE 108 stock's CYCL")
            later("tmarp", "the arp's SHUF, RAND and TM modes (Digiwerk's): each mode's notes, TM's loop held and changing (ColdFire)",
                  "the arp's SHUF, RAND and TM modes (Digiwerk's): each mode's notes, TM's loop held and changing (ColdFire)",
                  [ta_cmd, sorted(EMU_ENV.items())], ta_body)

        # the setup is done: from here on, nothing may import a module of ours (cached())
        setup_mods |= repo_modules()

        # 7. unit tests (v0.38: first of the long steps, on both cores: pytest-xdist, test by
        # test (--dist load: test_mnm.py alone is over half the time, so file by file one core
        # would wait on it). No test of TESTS shares a file with another (test_safety's
        # out/safety/waverider.syx is one test's own); module fixtures and lru_caches are built
        # in each worker. Before the SHARC runner starts, so they have both cores)
        tests = [t for t in TESTS if (ROOT / t).exists()]
        py_cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-m", "not slow",
                  "-n", os.environ.get("DNFW_GATE_UNIT_JOBS", "2"), "--dist", "load", *tests]

        def py_body(tdir):
            import importlib.util               # noqa: PLC0415
            if importlib.util.find_spec("xdist") is None:
                return False, ("pytest-xdist is not installed for this python (pip install "
                               "--break-system-packages pytest-xdist): unchecked is not passing")
            # v0.40 (owner, 2026-11-05): the Monomachine golden runs were lost with the old
            # workspace. The owner approved ONE exception, for this DSP image only: if they are
            # missing, test_mnm's cases may go unrun when the build's section 7 and the MnM code
            # and its test are byte-identical to v0.39's (source dbbe804), which passed against
            # the real golden runs. Every other skip still counts: exactly test_mnm's cases plus
            # the one skip every run has had (EFM-SD's eighth knob) may be skipped, no more
            exc = mnm_exception()
            if isinstance(exc, str):
                return False, exc
            rc, out = run("pytest", py_cmd, logs, env={"PYTHONPATH": "src"}, trace=tdir)
            last = out.strip().splitlines()[-1] if out.strip() else ""
            # "586 passed, 1 skipped in 512.3s (0:08:32)": the counts, as serial pytest prints them
            ok = rc == 0 and re.search(r"\b\d+ passed\b", last) is not None
            missing = [] if exc is not None else mnm_golden_missing()
            if ok and missing:                  # the folder is here, some machines' golden runs are not (v0.59: FM+)
                last += (f" [MNM golden: not checked for {', '.join(missing)} ({len(missing)} of "
                         f"{len(MNM_GOLDEN_NAMES)} machines: no golden runs). dn2-wishes, the User 2026-11-11: upstream's "
                         "Monomachine golden runs are not available to the fork, so those machines' golden cases are not "
                         "collected; every other test counts as before]")
            if ok and exc == NO_MNM_GOLDEN:
                last += (" [MNM golden: not checked (no MNM golden). dn2-wishes, the User 2026-11-11: upstream's "
                         "Monomachine golden runs are not available to the fork, so test_mnm's golden cases are not "
                         "collected; every other test counts as before]")
            elif ok and exc is not None:
                m = re.search(r"\b(\d+) skipped\b", last)
                skipped = int(m.group(1)) if m else 0
                if skipped != exc + 1 or exc != MNM_EXC_REST:
                    return False, (f"{last} -- under the MnM exception test_mnm must collect exactly "
                                   f"{MNM_EXC_REST} tests (it collected {exc}) and exactly "
                                   f"{MNM_EXC_REST + 1} may be skipped (those and EFM-SD's eighth knob), "
                                   f"not {skipped}")
                last += (f" [owner exception 2026-11-05: the Monomachine golden runs are missing, so "
                         f"test_mnm's 366 golden cases are not collected and its {exc} other tests "
                         f"skip; section 7, src/dnfw/mnm and test_mnm.py byte-identical to v0.39's "
                         f"(dbbe804), which passed them all]")
            return ok, last

        def mnm_golden_missing():
            """test_mnm's machines (dnfw.mnm.bench.GOLDEN_NAMES) whose golden runs are missing"""
            golden = pathlib.Path(os.environ.get("MNM_GOLDEN",
                                                 str(ROOT.parent / "mnm132" / "research" / "golden")))
            return [n for n in MNM_GOLDEN_NAMES if not (golden / f"{n}.json").is_file()]

        def mnm_exception():
            """None: the golden runs are there, nothing excepted. An int: the exception applies,
            that many test_mnm cases go unrun. A str: why it does not apply (a failure)."""
            golden = pathlib.Path(os.environ.get("MNM_GOLDEN",
                                                 str(ROOT.parent / "mnm132" / "research" / "golden")))
            if golden.is_dir():
                return None
            if hashlib.sha256(sec7).hexdigest() != MNM_EXC_SEC7:
                return NO_MNM_GOLDEN                # dn2-wishes (the User, 2026-11-11): not checked, reported
            for path, want in MNM_EXC_TREES.items():
                got = subprocess.run(["git", "rev-parse", f"HEAD:{path}"], cwd=ROOT,
                                     capture_output=True, text=True).stdout.strip()
                dirty = subprocess.run(["git", "status", "--porcelain", "--", path], cwd=ROOT,
                                       capture_output=True, text=True).stdout.strip()
                if got != want or dirty:
                    return (f"the Monomachine golden runs are missing and {path} differs from "
                            f"v0.39's: the owner's exception (2026-11-05) does not cover it")
            r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q",
                                "-p", "no:cacheprovider", "test/test_mnm.py"], cwd=ROOT,
                               capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "src"})
            m = re.search(r"\b(\d+) tests? collected\b", r.stdout)
            if r.returncode != 0 or not m:
                return "the MnM exception could not count test_mnm's cases: unchecked is not passing"
            return int(m.group(1))
        # 2026-12-25 (FIX21): the UI snapshot the emulator steps load is the build's own, checked before any of them runs
        # or is reused (scripts/gate_snapshot.py: another build's, left in the folder, failed voices1 on a correct build)
        if any(str(snap) in str(c) for sid, (_g, _c, cmds, _b) in plan.items() if wanted(sid)
               for cmd in cmds if isinstance(cmd, list) for c in cmd):
            ok, text = gate_snapshot.ensure(snap, bdir, pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_3_MAIN_OS.bin",
                                            logs / "ui_snapshot.log", python=str(a.venv))
            print(f"  {text}", flush=True)
            if not ok:
                gate("the build's own UI snapshot", False, text)
        ran = set()
        brick = [sid for sid, _g in EMU if sid in BRICK_EMU and sid in plan and wanted(sid)]
        if a.jobs > 1:                          # 2026-12-27: side by side, still all before the unit tests
            emu_parallel(brick, lambda: False)
            ran |= set(brick)
        for sid in brick:                       # 2026-11-16: the brick risks first, before the unit tests
            if sid not in ran:
                gname, cname, cmds, body = plan[sid]
                gate(gname, *cached(cname, cmds, body, step=sid))
                ran.add(sid)

        if wanted("unit"):
            gate("unit tests", *cached("unit tests", [py_cmd], py_body, step="unit"))

        # the SHARC runner (v0.25: beside the ColdFire steps, on its own core)
        if dsp_changed and sharc_want:
            sharc = threading.Thread(target=sharc_thread, daemon=True)
            sharc.start()

        # 5, 5b, 6, 6b..6r. the ColdFire emulator steps, quickest first (EMU); after each, a
        # SHARC part that has failed stops the gate
        rest = [sid for sid, _g in EMU if sid in plan and wanted(sid) and sid not in ran]
        if a.jobs > 1:                          # 2026-12-27: side by side; a failed SHARC part starts no new step
            sharc_failed()
            emu_parallel(rest, lambda: any(not ok for ok, _ in list(sharc_box)))
            ran |= set(rest)
            sharc_failed()
        for sid in rest:
            if sid not in ran:
                gname, cname, cmds, body = plan[sid]
                sharc_failed()
                feat = sid in FEATURE_STEPS
                gate(gname, *cached(cname, cmds, body, feature=feat, step=sid), feature=feat)
                ran.add(sid)
                sharc_failed()

        if sharc is not None:
            print("  (waiting for the SHARC runner)", flush=True)
            sharc.join()
            if only is None:
                good = len(sharc_box) == len(gate_sharc.parts()) and all(ok for ok, _ in sharc_box)
                gate("SHARC runner", good, "; ".join(d for _, d in sharc_box) if sharc_box
                     else "the runner did not finish")
            else:
                for k, steps in enumerate(sharc_want):
                    ok, d = sharc_box[k] if k < len(sharc_box) else (False, "did not run: an earlier part failed")
                    gate(f"SHARC runner: {','.join(steps)}", ok, d)
                    ran.add("sharc:" + "+".join(steps))

        # December stability plan (2026-12-11, upstream v0.97): the DSP's memory, from every part's record
        # (scripts/sharc_memmap.py): no word of ours shared outside docs/memmap.json's reviewed shares, and no object
        # touching memory outside its reviewed footprint (docs/memmap-footprint.json). After the parts: they made the
        # records. dn2-wishes (2026-12-13): outside the runner's block, so a run whose parts were all reused (their
        # records in out/memmap from the per-step runs) or an --only memmap run still checks them; every record must
        # have been made on this tree's DSP objects (--same-code); never reused (docs/memmap*.json are its inputs alone)
        if wanted("memmap") and all(ok for ok, _ in sharc_box):
            have, missing = gate_sharc.memmap_files()
            if missing:
                gate("DSP memory map", False, f"no record for the parts {missing}: run them again (out/memmap/)")
            else:
                rc_m, out_m = run("memmap", [a.sharc_py or sys.executable, "scripts/sharc_memmap.py", "--merge",
                                             *map(str, have), "--same-code", "--out", work / "memmap.json"], logs)
                gate("DSP memory map", rc_m == 0, "every shared word reviewed, every object inside its footprint"
                     if rc_m == 0 else out_m.strip()[-800:])
            ran.add("memmap")

    except Stop as s:
        for proc in list(LIVE):                 # the SHARC runner, if it is still going
            proc.kill()
        print(f"\nGATE FAILED at: {s}\n\n  DO NOT FLASH {a.build.name}.\n  Logs: {logs}")
        return 1

    if only is not None:
        # v0.38: --only: the steps asked for, each recorded in the reuse cache as a full run
        # would record it. Never a gate pass: no record beside the build, no clearance
        ran |= {sid for sid, _ in FIRST if sid in only and sid not in ("dsp-identity", "hwrules")}
        ran |= {sid for sid in ("dsp-identity", "hwrules") if sid in only and dsp_changed}
        missing = sorted(only - ran)
        print(f"ONLY {', '.join(sorted(only))}: " + ("each asked-for step passed" if not missing else
              f"passed, but {', '.join(missing)} did not apply to this build (not run)")
              + "".join(f"\n  KNOWN ISSUE (feature step, not blocking): {k}: {v[:300]}" for k, v in known.items())
              + f"\n  logs: {logs}\n\n  A PARTIAL RUN, NOT A GATE: do not flash on it. Only a full run of "
              f"ship_gate.py on {a.build.name} can clear it.")
        return 0 if not missing else 3

    record = {"build": a.build.name, "sha256": sha, "stock": a.stock.name,
              "date": datetime.datetime.now().isoformat(timespec="seconds"),
              "gates": results, "logs": str(logs),
              "known_issues": known,          # FEATURE_STEPS that failed: not blocking (the User, 2026-11-16)
              "feature_steps": list(FEATURE_STEPS),
              "interpreters": {"SHARC runner": a.sharc_py, "coupled (THRES, FLEX)": a.coupled_py,
                               "ColdFire steps": a.venv},
              "reused": {k: f"the pass of {v}: every file it read is byte-identical" for k, v in reused.items()}}
    out = a.build.with_name(a.build.name + ".gate.json")
    out.write_text(json.dumps(record, indent=2))
    if known:
        print("KNOWN ISSUES (feature steps, not blocking; in the record):\n"
              + "".join(f"  {k}: {v[:400]}\n" for k, v in known.items()))
    print(f"ALL {'BLOCKING ' if known else ''}GATES PASS on sha256 {sha[:16]}…\n  record: {out}\n\n"
          f"  CLEARED TO FLASH: {a.build.name}\n  (only this exact file; any change needs a new gate)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
