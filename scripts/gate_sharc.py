"""ship_gate's SHARC runner step, on its own (v0.28).

The step's verdict reads only this file and the runner's own run: the command below, its
exit code and its log. Its reuse record (gate_cache) holds what the runner read (traced:
its scripts, the repository modules it imported, the committed SHARC objects, digikit)
plus this file, gate_cache.py and the tracer -- not ship_gate.py and not the ColdFire's
build artefacts, which the runner never reads. So a change to a ColdFire test or to the
ColdFire code no longer throws away an unchanged DSP's pass (owner, 2026-10-27), while any
change to anything the runner reads still makes it run again. DSP identity (ship_gate,
never reused) ties the pass to the build: the build's section 7 must be exactly
dnfw.waverider.dsp.section7(stock), the image the runner ran.
"""

from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent


def default_steps() -> list[str]:
    """the runner's own default step list, read from its source (so no step is ever left out)"""
    import re
    src = (HERE / "sharc_waverider_m5.py").read_text(encoding="utf-8")
    m = re.search(r'add_argument\("--steps", default="([^"]+)"', src)
    return m.group(1).split(",")


# v0.28: the runner in parts, each a step of its own with its own reuse record, so a gate cut
# off by a time limit keeps the parts that passed (the whole runner took more than two hours
# beside the ColdFire steps). The parts together are exactly the runner's default steps.
# v0.38: quickest first (v0.37's times: wipe 3 min, stock/ping 9, garbage 13, stress 15,
# chords 16, smp 17, mnm/frame 20, decode..guard 35, link..tdm 46), so a failing part shows
# early (v0.45: ping dropped with PING; the part is stock alone); ship_gate stops at the first part that fails. Each part runs in its own process, so
# the order changes nothing a part checks.
GROUPS = (("wipe",), ("fdn8",), ("xdly",), ("jsend",), ("sendfx",), ("boost",), ("inserts",), ("inspost",), ("stock",), ("stockout",), ("cuemain",), ("trkbuf",), ("tableready",), ("garbage",), ("stress",), ("chords",), ("smp",), ("smplamp",),
          ("mnm-ma", "frame"), ("mnm-mb",), ("mnm-drone",), ("mnm-a2",), ("mnm-para-a2",), ("mnm-para-juno",),
          ("mnm-plaits",),
          # 2026-11-20: DRUM (sharc_drum_step); 2026-12-04 in its parts (sharc_drum_step.PARTS: one process ran its 87
          # runs one after another, 10,610 s on the sandbox), each a process of its own
          ("drum-kick",), ("drum-snare",), ("drum-hats",), ("drum-tom-clap",), ("drum-cym",), ("drum-retrig",),
          ("drum-guard",), ("drum-choke",),
          ("partstale",),         # 2026-12-08 (plaitsfix): PLAITS PART on stale delay buffers (sharc_part_stale_step)
          ("ghost-z",), ("ghost-d",), ("ghost-h",),   # 2026-11-20: the ghost audit (sharc_ghost_step: stale memory, the write watch)
          # (2026-11-16: mnm in its parts (sharc_waverider_m5.MNM_PARTS), each a process
          ("decode", "map", "voice", "guard"), ("link", "rec", "mainrec", "pvmix", "tdm"),
          ("flexlevel",),         # v0.50: a FLEX take's level, unity and GAIN
          ("mainmark",),          # v0.66: FLEX takes of MAIN and IN marked, made up on playback
          ("smpcost",),           # v0.86: the sample voices' cost held (LEAN; bounds ours)
          ("reserve",),           # v0.91: the sample voices' reserve against PERC's time
          ("mtune",),             # v0.96: the Monomachine machines follow MASTER TUNE (Q-D-5)
          ("recwhole",),          # v0.39: whole takes with the link at work (about 70 min)
          # 2026-11-16 (gate speed): the insert steps, each its own part (together they took 75 min in one process
          # on the farm, v0.54.2); each builds its own start from the snapshot, so a process of its own checks the same
          ("insall",), ("a2f",), ("insbus",), ("insstop",), ("pitrack",), ("mainmix",), ("insorder",), ("twin",),
          ("dacover", "levels"),   # 2026-11-20: the analog outputs' overs, the mixer meters' peaks and clip bits
          ("cueout",),             # 2026-12-21: the cue output (OUT = HP MIX) on the analog outputs, stock's when idle
          ("clipinner",),          # 2026-11-20 (clip-inner): a voice's own clips and limiters
          ("slotedge",),           # v0.99: every machine-page slot at its edge words, as MIDI CCs can leave them (Q-D-17)
          ("pageslip",),           # upstream v1.05: a skipped block flips the output page too (audit F28)
          ("lockout",),            # upstream v1.06: a changed machine is not locked out by ringing samples (audit F29)
          ("scenes",),             # upstream v1.07..v1.09: the guard's scenes (audit F31, F32, F33, F34, F36)
          # 2.0: RIFT's genies through their walk, bit for bit to the model; on the wide slots 64, 95 too; their guard
          # (2026-12-19 in its parts: sharc_rift_step.part_of)
          ("rift-light",), ("rift-heavy",), ("rift-guard",), ("rift-fascia",), ("rift-beside",), ("rift-turned",), ("rift-frame",),
          ("heldnote",),           # 2026-12-19: a held note turned down plays on, a finished one rests (sharc_heldnote_step)
          ("parains",),            # 2026-12-22: a PARA chord's level into the inserts (sharc_parains_step, inserts.paragain)
          # 2026-12-19: the render scratch, shared by the Monomachine and the sample voices, holds nothing from one to the next
          ("scratch-1",), ("scratch-2",), ("scratch-3",), ("scratch-4",),
          ("park",),               # upstream v1.12: a silent stock voice parked until its next trigger (audit F48, trial AB)
          ("lateguard",))          # upstream v1.06: a late block does not raise the guard's limit (audit F30)


def parts() -> list[list[str]]:
    want = default_steps()
    out = [[s for s in g if s in want] for g in GROUPS]
    out = [g for g in out if g]
    left = [s for s in want if not any(s in g for g in out)]
    if left:
        out.append(left)                        # any step not grouped runs in a part of its own
    assert sorted(s for g in out for s in g) == sorted(want)
    return out


def command(stock: str, digikit_sharc: str, steps: list[str] | None = None, tag: str = "",
            python: str | None = None) -> list:
    """PYTHON: the interpreter (2026-11-12: the gate passes PyPy; scripts/gate_crosscheck.py CPython)."""
    # December stability plan (2026-12-11): each part runs under scripts/sharc_memmap.py, which records who touches
    # which DSP word (MEMMAP_DIR/TAG.json) and exits with the runner's own code; ship_gate's step "memmap" merges them
    cmd = [python or sys.executable, "scripts/sharc_memmap.py", "--runner-rc",
           "--out", str(MEMMAP_DIR / f"{tag or 'part'}.json"),
           "--image", stock, "--digikit", digikit_sharc]
    if steps is not None:
        cmd += ["--steps", ",".join(steps), "--tag", tag or "part"]
    return cmd


def verdict(rc: int, out: str) -> tuple[bool, str]:
    return rc == 0, ("all steps PASS, incl. types 0-4 bit-identical to stock" if rc == 0 else out[-800:])


OWN = (HERE / "gate_sharc.py",)
MEMMAP_DIR = HERE.parent / "out" / "memmap"


def memmap_files() -> tuple[list[pathlib.Path], list[str]]:
    """each current part's record, and the parts that have none (a part never run under the recorder)"""
    have, missing = [], []
    for g in parts():
        f = MEMMAP_DIR / ("part_" + "_".join(g) + ".json")
        (have if f.exists() else missing).append(f if f.exists() else ",".join(g))
    return have, missing
