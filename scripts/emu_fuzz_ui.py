"""v0.33: the sample machines' UI, driven at random in the ColdFire emulator, looking for a
freeze (the owner's, zugada_'s and Pablo's reports: the sample list up, keys doing nothing,
no audio).

    DT2_SECTIONS=../sec111 python scripts/emu_fuzz_ui.py BUILD_DIR SEEDS [--steps N] [--json OUT]

BUILD_DIR holds section_3_MAIN_OS.bin (as ship_gate's work/build). For each seed, a pool of
four samples in two folders (as gate 6h's), a random sample machine on every track, then N
random actions of the kind that led to the reports: SAMP turned (the list opens), UP/DOWN,
YES, NO, FUNC + YES (the browser), RIGHT (its menu), LEFT, page keys, [TRIG] keys, MACHINE
SEL in and out, the machine changed under the page, and the audio ISR's frame build between
them (the emulator does not run the ISR by itself: `frame:` enters it, so modulation and
the link's per-frame work interleave with the keys as on the unit). After every few actions
an `alive` checkpoint. A seed fails on:

- the run not finishing (an exception stops the emulator: unicorn does not dispatch them);
- a new memory fault (an access no stock run makes) whose PC is in the mod's code;
- a last probe (out of whatever is up, then two page keys) that changes nothing on the
  screen: hung. (Checkpoints with no new frame are reported, not failed: nothing may have
  needed a redraw.)

v0.38 (blskk: "arpeggiator, note edit and sampler make the digitone crash"): first a fixed
scenario (`scenario_steps`: a SLICE track with SLCE at NOTE, its arp on, KEYBOARD in CHORD
MEMORY mode with 12-note chords, PLAY, keys held while the sequencer ticks through its ISR,
the RECORDER and the ARP page up), which must also show the arp's state changed; the seeds' actions
gain the arp, KEYBOARD, its setup's MODE, chord memories, the ARP page and sequencer ticks
(`seq:`); and every run fails on a heap free() of an address on the running stack
(`stack_frees`: v0.26..v0.37's slc_keynotes handed stock an 8-note stack vector, which stock
grew and freed).

Exit 0 when every seed passes. Each seed's steps are printed, so a failure is replayed by
running emu_waverider_menu.py with them.

v0.34 (docs/research/coldfire/timing-model.md): by default the audio interrupt fires on its own, every
--isr-frame instructions of the UI's, through the real path (digikit's SSI0/eDMA event
source: the DMA's major loop, vector 170, the forced vector 191, the ISR's rte), so it
preempts the mod's UI code at random points as on the unit, the firmware's clocks run, and
a seed also fails on a CPU exception (on the unit: the EXCEPTION screen), on the interrupt
no longer being delivered, or on more than one frame in twenty overrunning its budget.

2.0 (--lamps, 2026-12-15): the units of emu_lou's test lamps put into lamps.c's table, wr_ld played by Python at the
interrupt's real rate (emu_waverider_menu.py --lou-dsp, emulib/loudsp.py), and the seeds' actions gain machine genies on
the tracks (TRX-SD's type 58, MACHINEDRUM's type 5: two parts) and insert genies in the insert slots and FX swaps, so
csrc/sampler/lou.c loads and unloads them while the UI is driven. A seed then also fails on a slot overlapping another
or outside the pool's blocks, on an op the DSP's x_key / x_inuse rules refuse (the plan must never ask for one), or on
no genie ever going LIVE (the run would prove nothing).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import struct
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

KIT = 0x4210D08C
SOUND = 1163
# v0.38 (blskk: "arpeggiator, note edit and sampler make the digitone crash"): the stock arp,
# KEYBOARD and its chord memories (what NOTE EDIT stores) on the sample machines. The arp's
# own settings in the sound (docs/research/coldfire/arp-hidden-modes.md): MODE, RNG, LEN, the step mask
ARP_MODE, ARP_RNG, ARP_LEN, ARP_MASK = 351, 353, 355, 356
SLCE_AT = 0x6C                          # SLCE's value (record 257, slot 44): 0 is NOTE
# the snapshot's project settings (the getter at 0x401944f2, read in the emulator): +29 the
# KEYBOARD's scale, +30 its MODE when +33 bit 0 is clear (5: the chord memories), and the
# chord memories, one a [TRIG] key: 16 notes at +35 + 16 k, ended by -1 (0x4003c17c)
PROJ = 0x412376CC
KB_MODE, KB_TRACKWISE, CHORDS = 30, 33, 35
BIG_CHORD = bytes([0, 3, 7, 10, 12, 15, 19, 22, 24, 27, 31, 34, 0xFF, 0xFF, 0xFF, 0xFF])    # 12 notes


def chord_steps(keys) -> list[str]:
    """KEYBOARD in CHORD MEMORY mode, the KEYS' memories holding 12 notes each (NOTE EDIT
    allows 16): stock then gives a [TRIG] key 12 notes"""
    return ([f"poke:{PROJ + KB_TRACKWISE:#x}:00", f"poke:{PROJ + KB_MODE:#x}:05"]
            + [f"poke:{PROJ + CHORDS + 16 * k:#x}:{BIG_CHORD.hex()}" for k in keys])


def arp_steps(track: int, mode: int, rng: int = 2) -> list[str]:
    s = KIT + 52 + SOUND * track
    return [f"poke:{s + ARP_MODE:#x}:{mode:02x}", f"poke:{s + ARP_RNG:#x}:{rng:02x}",
            f"poke:{s + ARP_LEN:#x}:0f", f"poke:{s + ARP_MASK:#x}:ffff"]


def scenario_steps(lay) -> list[str]:
    """v0.38, fixed: a SLICE track with SLCE at NOTE, its arp on (UP), KEYBOARD in CHORD
    MEMORY mode with 12-note chords; PLAY, KEYBOARD, [TRIG] keys held while the sequencer
    ticks (the arp running), the RECORDER up over it, keys again, the arp page"""
    from dnfw.sampler import machines as SMx
    sl = SMx.TYPE_OF["SLICE"]
    # 2026-11-21 (SAFE MODE): the build is installed over a snapshot, so normal.c's sm_poll counts its "first ~3 s
    # after boot" (SM_STOP_TICKS) from this run's first UI pass, and the scenario's STOP tap (alone) fell inside it:
    # the firmware went SAFE as designed (its soft reset) and the arp was never played. A unit is long past that window
    # when anyone plays an arp: the panel tick is run one second on first (dt:age, 1,000 ticks > SM_STOP_TICKS 360,
    # < SM_HEALTHY 3,630) after one UI pass has started sm_poll's count. STOP at boot is safeboot's (emu_safeboot.py).
    st = ["wait:2", "dt:age:1"] + [f"poke:{KIT + 52 + SOUND * t + 0xDE:#x}:{sl:02x}" for t in range(16)]
    st += [f"poke:{KIT + 52 + SOUND * t + 0x6A:#x}:0100" for t in range(16)]
    st += [f"poke:{KIT + 52 + SOUND * t + SLCE_AT:#x}:0000" for t in range(16)]
    st += pool_steps(lay) + ["wait:6", "tap:2", "wait:8", "alive:start"]
    st += arp_steps(0, 2) + chord_steps(range(16))
    st += ["mem:0x405994a8:4", "tap:20", "wait:4", "seq:2", "tap:18", "wait:4", "press:25", "wait:2", "seq:6",
           "press:27", "seq:6", "png:held", "release:25", "release:27", "seq:2", "alive:s1",
           "press:17", "tap:50", "release:17", "wait:8", "press:30", "seq:4", "release:30", "png:rec",
           "no", "wait:4", "tap:53", "wait:6", "press:26", "seq:4", "release:26", "mem:0x405994a8:4",
           "tap:18", "wait:4", "tap:21", "wait:4", "alive:s2"]
    st += ["no", "wait:4", "no", "wait:4", "tap:3", "wait:8", "alive:p1", "png:p1", "tap:2", "wait:8", "alive:p2", "png:p2"]
    return st


# 2026-12-08 (LFO 4 as the MOD key's 4th page, csrc/matrix/l4mod.c): the ENV2 record (wishes tag 0x11, 8 bytes) of a sound
# written through wish_put: byte 6 = 2 is OFF = LFO 4 on, byte 6 = 1 is RESET = off. The 8 bytes are staged in free DDR
# (0x47F00000, the top of the 128 MiB: nothing of the firmware's lives there)
ENV_TAG, STAGE = 0x11, 0x47F00000


def lfo4_steps(lay, track: int, on: bool) -> list[str]:
    """track T's LFO 4 on (OFF) or off (RESET), through the record's own setter"""
    if "wish_put" not in lay:
        return []
    rec = bytes([90, 5, 64, 2, 30, 1, 2 if on else 1, 27])
    return [f"poke:{STAGE:#x}:{rec.hex()}", f"call:{lay['wish_put']:#x}:sound{track}:{ENV_TAG:#x}:{STAGE:#x}:8"]


def lfo4_page_steps(rnd) -> list[str]:
    """MOD taps (the page keys of the MOD view, whose list becomes four long), a track switch (TRK held, a TRIG key: tracks
    1..4, LFO 4 on for 1 and 3 only), LFO 4 switched on and off under the page, the knobs and pushes of the page"""
    kind = rnd.randrange(6)
    if kind == 0:
        return ["tap:6", "wait:3", "tap:6", "wait:3", "tap:6", "wait:3", "tap:6"]
    if kind == 1:
        return ["tap:6", "wait:3", "tap:6", "wait:3", "tap:6", "wait:3", "tap:6", "wait:3", "press:16",
                f"tap:{25 + rnd.randrange(4)}", "release:16"]
    if kind == 2:
        return ["press:16", f"tap:{25 + rnd.randrange(4)}", "release:16", "wait:4"]
    if kind == 3:
        return ["tap:6"]
    if kind == 4:
        return [f"turn:{rnd.randrange(8)}:{rnd.choice((-3, -1, 1, 3))}", "wait:2", f"turn:{rnd.randrange(8)}:{rnd.choice((-1, 1))}"]
    return [f"tap:{41 + rnd.randrange(8)}"]


def pool_steps(lay) -> list[str]:
    """gate 6h's pool: four slots (one empty), two folders, long names, overviews"""
    from dnfw.sampler import machines as SMx
    M = SMx.MIRROR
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
    st = [f"poke:{M:#x}:{d[:0xC10].hex()}"] + [f"poke:{M + 0x1000 + 100 * k:#x}:{ov.hex()}" for k in (0, 1, 3)]
    st += [f"poke:{M + 0x80000:#x}:{mt.hex()}", f"poke:{lay['smp_dir_ok']:#x}:00000001",
           f"poke:{lay['smp_meta_ok']:#x}:00000001"]
    return st


def lamp_steps(lay, rnd, sample_types) -> list[str]:
    """(--lamps) one change of the genies wanted: a track's machine, an insert slot or an FX swap"""
    from emulib import loudsp
    t = rnd.randrange(16)
    r = rnd.randrange(3)
    if r == 0:
        y = rnd.choice((loudsp.GENIE_TYPE, loudsp.MD_TYPE, rnd.choice(sample_types)))
        return [f"poke:{KIT + 52 + SOUND * t + 0xDE:#x}:{y:02x}", f"poke:{lay['smp_overlay_dirty']:#x}:00000001"]
    y = rnd.choice((0, 0, *loudsp.INSERTS))
    if r == 1:
        return [f"poke:{lay['ins_sel'] + 2 * t + rnd.randrange(2):#x}:{y:02x}"]
    return [f"poke:{lay['fxs_pick'] + 3 * t + rnd.randrange(3):#x}:{y:02x}"]


def seed_steps(lay, seed: int, n: int, real_isr: bool = False, lamps: bool = False) -> list[str]:
    from dnfw.sampler import machines as SMx
    rnd = random.Random(seed)
    types = [SMx.TYPE_OF[m] for m in ("ONESHOT", "WERP", "STRETCH", "REPITCH", "GRID", "SLICE")]
    samp_rec = SMx.RECORDS[SMx.SAMP_REC][0]
    st = ["wait:2"] + [f"poke:{KIT + 52 + SOUND * t + 0xDE:#x}:{rnd.choice(types):02x}" for t in range(16)]
    st += [f"poke:{KIT + 52 + SOUND * t + 0x6A:#x}:{rnd.choice((1, 2, 3, 4)):02x}00" for t in range(16)]
    st += [f"poke:{KIT + 52 + SOUND * t + SLCE_AT:#x}:0000" for t in range(16)]      # v0.38: SLCE at NOTE
    st += pool_steps(lay) + ["wait:6", "tap:2", "wait:8", "alive:start"]
    st += lfo4_steps(lay, 0, True) + lfo4_steps(lay, 2, True)
    if lamps:
        from emulib import loudsp
        st += loudsp.unit_pokes(lay)

    def turn():
        v = rnd.choice((0, 1, 2, 3, 4, 5, 9, 60, 127))
        t = 0                                   # the snapshot's active track
        return [f"call:{lay['smp_quant']:#x}:sound0:{samp_rec}:{v << 8:#x}:{SMx.SAMP_REC}",
                f"poke:{KIT + 52 + SOUND * t + 0x6A:#x}:{v:02x}00", f"poke:{lay['smp_overlay_dirty']:#x}:00000001"]
    acts = [
        (6, lambda: turn()),
        (6, lambda: [rnd.choice(("up", "down"))]),
        (5, lambda: ["yes"]),
        (4, lambda: ["no"]),
        (3, lambda: ["press:17", "wait:2", "yes", "wait:2", "release:17"]),     # FUNC + YES
        (2, lambda: ["press:17", "wait:2", "no", "wait:2", "release:17"]),      # FUNC + NO
        (3, lambda: ["right"]),
        (2, lambda: ["left"]),
        (2, lambda: [f"tap:{rnd.choice((1, 2, 2, 3, 4, 5))}"]),                  # TRIG, SYN, FLTR, AMP, FX
        (3, lambda: [f"press:{25 + rnd.randrange(16)}", "wait:3", f"release:{25 + rnd.randrange(16)}"]),
        (1, lambda: ["func-src", "wait:20", rnd.choice(("no", "down", "up")), "wait:4", rnd.choice(("no", "yes"))]),
        (2, lambda: [f"poke:{KIT + 52 + 0xDE:#x}:{rnd.choice(types):02x}", f"poke:{lay['smp_overlay_dirty']:#x}:00000001"]),
        # (v0.34: with the audio interrupt firing on its own, no frame: steps: the ISR runs
        # every F instructions anyway, preempting whatever the UI is doing; a wait instead)
        (5, lambda: [f"wait:{rnd.choice((1, 2, 4))}"] if real_isr else [f"frame:f{rnd.randrange(1 << 30)}"]),
        (1, lambda: ["tap:20"]),                                                  # PLAY
        # v0.38: the arp, KEYBOARD (its setup's MODE turned), chord memories, the
        # sequencer ticking (it does not tick here by itself), the ARP page
        (2, lambda: arp_steps(0, rnd.choice((0, 1, 2, 3, 4)), rnd.choice((1, 2, 3)))),
        (2, lambda: ["tap:18"]),                                                  # KEYBOARD
        (1, lambda: ["press:17", "tap:18", "release:17", "wait:6", f"turn:4:{rnd.choice((-2, -1, 1, 2))}",
                     "wait:3", "no"]),                                            # FUNC + KEYBOARD: MODE
        (1, lambda: chord_steps(rnd.sample(range(16), 4))),
        (1, lambda: ["tap:53"]),                                                  # ARP
        (3, lambda: [f"seq:{rnd.choice((1, 2, 4))}"]),
        # 2026-12-08: LFO 4's page (MOD taps and track switches with LFO 4 on, its switch under the page)
        (4, lambda: lfo4_page_steps(rnd)),
        (1, lambda: lfo4_steps(lay, rnd.choice((0, 1, 2, 3)), bool(rnd.randrange(2)))),
    ]
    if lamps:
        acts.append((8, lambda: lamp_steps(lay, rnd, types)))
    weights = [w for w, _ in acts]
    for i in range(n):
        st += rnd.choices([f for _w, f in acts], weights)[0]()
        st.append(f"wait:{rnd.choice((1, 2, 3, 6))}")
        if i % 8 == 7:
            st.append(f"alive:a{i}")
    if lamps:                                   # (lamp_facts reports them: what lou.c saw)
        st += [f"mem:{lay[k]:#x}:4" for k in LOU_WORDS]
    # the last probe: out of whatever is up, then two page keys must each change the screen
    st += ["no", "wait:4", "no", "wait:4", "tap:3", "wait:8", "alive:p1", "png:p1", "tap:2", "wait:8", "alive:p2", "png:p2"]
    return st


def our_ranges(lay) -> list[tuple[int, int]]:
    out = [(lay["c_load"], lay["c_text_end"])]
    if "c_cold_load" in lay:                     # 2026-12-27 (cfcold): the cold half's code
        out.append((lay["c_cold_load"], lay["c_cold_text_end"]))
    if "ping_slot" in lay:
        out.append((lay["ping_slot"], lay["ping_code_end"]))
    if "slot_shim" in lay:
        out.append((lay["slot_shim"], lay.get("mchunk_code_end", lay["slot_shim"] + 0x10000)))
    return out


def judge(r: dict, lay, baseline_pages: set, real_isr: bool = False) -> tuple[bool, dict]:
    ours = our_ranges(lay)
    new = [f for f in r.get("faults", []) if f.get("page") not in baseline_pages]
    in_ours = [f for f in new if any(a <= int(f["first_pc"], 16) < b for a, b in ours)]
    al = r.get("alive", [])
    stalls = [b["name"] for a, b in zip(al, al[1:]) if b["frames"] <= a["frames"]]
    shots = {k: pathlib.Path(v).read_bytes() for k, v in r.get("screens", {}).items() if pathlib.Path(v).exists()}
    probe_ok = "p1" in shots and "p2" in shots and shots["p1"] != shots["p2"]
    # v0.34: with the interrupt delivered as the hardware delivers it (an exception frame,
    # the ISR's own rte), the firmware's fault reporter is a real sign: a CPU exception on
    # the unit draws EXCEPTION and halts (docs/research/coldfire/timing-model.md). (Entered by `frame:` as a
    # subroutine, the ISR's rte faulted every time, which is why v0.33 dropped the sign.)
    isr = r.get("isr") or {}
    exceptions = [(f.get("step"), f.get("vector"), f.get("fault_pc")) for f in r.get("fault_reports", [])]
    # (an exception aborts the emulator itself -- unicorn does not dispatch them -- so it shows
    # as a run that did not finish. 0x4011ed4a, the firmware's formatter, runs on stock too:
    # it is no fault sign. A checkpoint with no new frame is not a freeze by itself -- nothing
    # may have needed redrawing -- so the stalls are kept for the report, and the verdict is the
    # last probe's)
    facts = {"no memory fault from the mod's code": not in_ours,
             # v0.38: a heap free() of an address on the running stack corrupts the heap
             # (slc_keynotes' 8-note stack vector, grown by stock: blskk's crash)
             "no stack address freed to the heap": not r.get("stack_frees"),
             "the last probe: out of everything, two page keys each change the screen": probe_ok,
             "frames composed by the end": len(al) >= 2 and al[-1]["frames"] > al[0]["frames"]}
    if real_isr:
        facts["no CPU exception (the firmware's fault reporter never ran)"] = not exceptions
        facts["the audio interrupt kept being delivered (its frames count up to the end)"] = isr.get("frames", 0) > 0 \
            and isr.get("delivered", 0) >= isr.get("vector170", 0) - 1
        facts["no audio frame overran its budget by more than one in twenty"] = \
            isr.get("overruns", 0) * 20 <= max(1, isr.get("delivered", 0))
    return all(facts.values()), {"facts": facts, "new_faults": new[:5], "stalls": stalls[:5],
                                 "fault_reports": r.get("fault_reports", [])[:3], "exceptions": exceptions[:5],
                                 "isr": isr}


LOU_WORDS = ("smp_tables", "smp_lamps_units", "lou_st", "lou_pages", "lou_reqs", "lou_req_n", "lou_live", "lou_done")


def lamp_facts(r: dict, info: dict, lay: dict) -> bool:
    """(--lamps) the DSP model's counts -> the seed's load-on-use facts (added to INFO's), all of them held"""
    d = r.get("lou_dsp") or {}
    mem = r.get("memory", {})
    info["lou_dsp"] = d
    info["lou_words"] = {k: mem.get(f"{lay[k]:#x}") for k in LOU_WORDS}
    facts = {"lamps: no slot overlapping another, none outside the pool's blocks": d.get("overlap", 1) == 0
             and d.get("outside", 1) == 0,
             "lamps: no op the DSP's genie rules refuse (a later part before its first, a part freed under a later one)":
             d.get("refused_key", 1) == 0 and d.get("refused_inuse", 1) == 0 and d.get("bad_unit", 1) == 0,
             "lamps: genies went LIVE (requests served)": d.get("requests", 0) > 0 and d.get("ever_live", 0) != 0}
    info["facts"].update(facts)
    return all(facts.values())


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("build_dir", type=pathlib.Path)
    p.add_argument("seeds", help="a range A-B or a list a,b,c")
    p.add_argument("--steps", type=int, default=60)
    p.add_argument("--venv", default=str(ROOT.parent / "digikit/.venv/bin/python"))
    p.add_argument("--snapshot", default=str(ROOT.parent / "digikit/out/snapshots/dn2-1.11/ui800M-v014.snap"))
    p.add_argument("--json", type=pathlib.Path)
    p.add_argument("--isr-frame", type=int, default=75_000,
                   help="v0.34: the audio interrupt fires on its own every F instructions of the UI's "
                        "(emu_waverider_menu.py --isr-frame; the unit's ISR takes about 55 %% of a frame, "
                        "and runs about 40,000 instructions here, so 75,000). 0: the old way, `frame:` steps")
    p.add_argument("--lamps", action="store_true",
                   help="2.0: the test lamps' units in, genies picked by the seeds, wr_ld played by Python (needs the "
                        "interrupt at its real rate)")
    p.add_argument("--no-scenario", action="store_true", help="v0.38: the seeds only, not the fixed arp scenario")
    a = p.parse_args(argv)
    from dnfw.mods import waverider as W
    lay = W.SPEC["layout"]
    seeds = (list(range(int(a.seeds.split("-")[0]), int(a.seeds.split("-")[1]) + 1)) if "-" in a.seeds
             else [int(x) for x in a.seeds.split(",")])
    env = {**os.environ, "DT2_MAIN_IMG": str(pathlib.Path(os.environ["DT2_SECTIONS"]) / "section_3_MAIN_OS.bin"),
           "DNFW_EMU_FLAGS": '{"weakptr": false}'}
    work = a.build_dir.parent / "fuzz"
    work.mkdir(exist_ok=True)

    def run(name, steps):
        js = work / f"{name}.json"
        cmd = [a.venv, "-u", "scripts/emu_waverider_menu.py", "--root", str(ROOT), "--build", str(a.build_dir),
               "--snapshot", a.snapshot, "--steps", ",".join(steps), "--png-dir", str(work / name), "--json", str(js)]
        if a.isr_frame:
            cmd += ["--isr-frame", str(a.isr_frame)]
        if a.lamps:
            cmd += ["--lou-dsp"]
        proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
        if proc.returncode != 0 or not js.exists():
            return None, proc.stdout[-1500:] + proc.stderr[-1500:]
        return json.loads(js.read_text()), ""

    # the baseline: the same pool, nothing pressed (the pages stock touches anyway)
    base, why = run("baseline", seed_steps(lay, 0, 0, bool(a.isr_frame)))
    if base is None:
        print("FAIL: the baseline run did not finish:", why)
        return 1
    baseline_pages = {f.get("page") for f in base.get("faults", [])}
    report, bad = {}, []
    # v0.38: the fixed scenario first (the arp, KEYBOARD's chord memories, the RECORDER, on a
    # SLICE track at NOTE); it must also show the arp's state changed (its step counter)
    if not a.no_scenario:
        steps = scenario_steps(lay)
        r, why = run("arpnote", steps)
        if r is None:
            ok, info = False, {"crashed": why}
        else:
            ok, info = judge(r, lay, baseline_pages, bool(a.isr_frame))
            mem = r.get("memory", {})
            ran = [v for k, v in mem.items() if k.startswith("0x405994a8")]
            info["facts"]["the arp ran (its state's step counter changed)"] = len(ran) == 2 and ran[0] != ran[1]
            ok = all(info["facts"].values())
        report["arpnote"] = {"ok": ok, **info}
        print(f"arpnote: {'PASS' if ok else 'FAIL'} {'' if ok else json.dumps(info)[:600]}", flush=True)
        if not ok:
            bad.append("arpnote")
            (work / "arpnote.steps.txt").write_text(",".join(steps))
    for s in seeds:
        steps = seed_steps(lay, s, a.steps, bool(a.isr_frame), a.lamps)
        r, why = run(f"seed{s}", steps)
        if r is None:
            ok, info = False, {"crashed": why}
        else:
            ok, info = judge(r, lay, baseline_pages, bool(a.isr_frame))
            if a.lamps:
                ok = lamp_facts(r, info, lay) and ok
        report[s] = {"ok": ok, **info}
        print(f"seed {s}: {'PASS' if ok else 'FAIL'} {'' if ok else json.dumps(info)[:600]}", flush=True)
        if not ok:
            bad.append(s)
            (work / f"seed{s}.steps.txt").write_text(",".join(steps))
    if a.json:
        a.json.write_text(json.dumps(report, indent=1))
    n = len(seeds) + (0 if a.no_scenario else 1)
    print(f"{n - len(bad)}/{n} runs pass (the arp scenario and {len(seeds)} seeds)" + (f"; failing: {bad}" if bad else ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
