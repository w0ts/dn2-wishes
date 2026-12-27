"""The section 7 a flashable build ships, run in the SHARC runner (offline; Waverider M5 began it).

    python scripts/sharc_waverider_m5.py \\
        --image 00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip \\
        --digikit D:/01_Code/Z_Personal/digikit-wt-sharcemu \\
        [--blocks 8] [--frame FILE | --frame-be FILE | --frames PATTERN]

The image is `dnfw.waverider.dsp.section7(stock)` -- byte for byte what the mod
applies -- and nothing is poked or redirected: the type-5 loop is entered by the JUMP
in the image, and every voice parameter arrives through a 2,688-byte frame image run
through the firmware's own per-block routine `sw 0x1c2712` (frame unpack, slot
dispatch, per-track chain), as Milestone 4 does. Steps, each PASS/FAIL
(`docs/waverider-m5-dsp.md`):

1. **decode** -- the section 7 is the builder's; every instruction of our code (PERC in
   L2 included) reads the same to digikit's decoder and to selache's `selmap` as its
   source line says, on the assembler's boundaries; the entry decodes as a 48-bit jump.
2. **map** -- frame words land where the machines read them, the trig note in the note
   cell; a type-5 frame reaches record +0x1b4 as 5, or with the md lamp (2.0) as 4, stock's
   silent MIDI machine, until the loader patches type 5's lookup word (control: without the
   lookup patch it is squashed to 0); every span we add (L1 and L2) reads back as the image put it.
3. **PERC** (docs/design/machines/perc.md) -- at PERC's entry every block, `dnfw.perc.program` is run on
   the DSP's own memory; every type-5 track's buffer and voice state when PERC hands on
   must be bit-exact to it. All 24 machines (eight tracks at a time), pitch, retrigger,
   TYPE turned mid-note, every parameter at its top and bottom, silence without a note.
4. **stock** -- types 0-4 are bit-identical: the same frames with no type-5 track on
   the modded and the stock image give identical buffers on all 16 tracks, and in a
   type-5 run tracks 1-15 match a stock run; the stock filter types likewise.
4o. **stockout** (2026-11-12, `sharc_stockout_step.py`) -- with stock machines only, what leaves the engine (main mix,
   tracks' routed and panned blocks, FX returns, TDM slots 0-13, Overbridge records) is the stock image's, every block.
4c. **cuemain** (2026-12-04, `sharc_cuemain_step.py`) -- the cue's BRIGHT words (the frame's TO MAIN bit, the
   slot's sends 0) take the track off the main bus: DM(0x257aa8) = the frame word, the bus silent solo and the others'
   sum in a mix, the track's own block and TDM pair kept; build = stock bit for bit (the cue changes no DSP code).
4k. **trkbuf** (2026-11-15, `sharc_trkbuf_step.py`) -- after trackbuf.asm's first pass (entry_mark.asm, as the
   firmware runs it), every voice slot's buffer reaches its TRK bucket (0x259f68 + 0x100 k, FLEX's TRK sources) as on
   stock: 16 of 16, a marker per slot; a control with the old interleaved pointer table must be seen.
4s. **sendfx** (2026-11-14, `sharc_sendfx_step.py`) -- real voices with their sends up through the chorus, delay and reverb
   inside full blocks (the voices' stereo copied to where the sends read it, as the unit has it): with stock FX the
   build is the stock image's, every block; with ours (FDN8, XDLY, JUNO) a reference build's; each wet sounds, finite.
4t. **tableready** (2026-11-12, `sharc_table_ready.py`) -- the tables' READY with this build's checksum: another build's
   ready word waits, the same build's decodes at once, a cold DDR waits; JUNO plays after each (docs/design/md-mnm/mnm.md).
5. **frame** (with --frame/--frame-be/--frames) -- a caller's frame(s), used verbatim
   every block; every type-5 track bit-exact to the model.
6-7. **PING, SHFT, GRAN** -- removed (SHFT, GRAN v0.27; PING v0.45); their step functions are kept only where shared.
8. **The Monomachine machines** (v0.26) -- bit-exact to PERC's program, as PERC's voice.

Every step writes WAVs under out/waverider/m5_*.wav (48 kHz, 16-bit mono, >= 2 s).
Runner blocks are short, so a WAV made of them is LOOPED and says so.
`m5_report.json` has the numbers. Exit 0 when
every step passes.
"""

from __future__ import annotations

import argparse
import collections
import dataclasses
import gc
import importlib
import glob
import hashlib
import json
import math
import os
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import sharc_dn2_fixups as fx                                  # noqa: E402
import sharc_step_names                                         # noqa: E402
import sharc_waverider_m3 as m3                                # noqa: E402
import sharc_waverider_m4 as m4
from dnfw import switches, voices as VOICES                      # noqa: E402
import sharc_waverider_render as m1                            # noqa: E402
import sharc_waverider_voice as m2                             # noqa: E402
from dnfw.image import bootstream, sharc_object                # noqa: E402
from dnfw.waverider import dsp, testtable                       # noqa: E402
from dnfw.perc import live as PL                                # noqa: E402
from dnfw.perc import machines as PM                            # noqa: E402
from dnfw.perc import mf                                       # noqa: E402
from dnfw.perc import program as PP                             # noqa: E402
from dnfw.sampler import live as SL                             # noqa: E402
from dnfw.sampler import machines as SM                         # noqa: E402
from dnfw.sampler import program as SP                          # noqa: E402
from dnfw.md import core as MDK                                 # noqa: E402
from dnfw.waverider import frame as FR                         # noqa: E402
from dnfw.waverider import voice as V                          # noqa: E402

OUT = ROOT / "out" / "waverider"
SHARC = ROOT / "csrc" / "waverider" / "sharc"
RATE, BLOCK = 48000, 32
LOOP_RESUME = 0x1C944C          # where the chain after PERC (RESONATOR, CZ, PING) rejoins the per-track chain
AMP_RETURN = 0x1C99D3
SETUP_GUARD, SETUP_TABLE_READ, SETUP_NONE = 0x1C905D, 0x1C90A9, 0x1C90D4
CLAMP_MIN = 0x1C294C
NOTE_CELL = V.ENGINE + 0x1387C
WAV1, TBL1 = 26, 27             # WaveTone's Osc1 Waveform, Osc1 Wave Table
DRIF = 38                       # W5: WaveTone's Osc Drift, TBL on Waverider's page
TRIG_WORD = 0x25C4AC            # W5: the frame copy's word holding TRIG_NOTE (offset 34), high half
TUN1 = 25                       # WaveTone's Osc1 Tune (Milestone 6)
TUN1_ZERO = 0x4000              # the frame word for 0 semitones: the sound's own (probe, 2026-09-30)
FRAME_COPY = 0x25C48C           # where sw 0x1c2712 copies the frame image
PERC_L = PL.layout()            # where the build puts PERC (dnfw.waverider.dsp)
LAST_MODEL_MEM = None           # the model's memory at the last PERC entry, after its run (run_blocks; a diagnosis)
SMP_L = SL.layout()             # and the sample machines (v0.13)
SMP_RENDERED = tuple(SM.TYPE_OF[n] for n in SM.ENGINED)


# -- the machine ------------------------------------------------------------------------------

class Image:
    def __init__(self, dk, stream: bytes):
        self.stream = stream
        self.memory = dk.ldr.LoadedMemory.from_stream(stream)
        self.sha = hashlib.sha256(stream).hexdigest()


def _preloaded(stream: bytes) -> bytes:
    """(2.1) a guard part's image as the device runs it: every lamp's engines LIVE (dnfw.waverider.loader.preloaded).
    Since the dt2 lamp split the base keeps neither MACHINEDRUM's engines nor the sample voice (its site is a stub that
    silences the slot), so on the bare section 7 the TRX and sample tracks of lockout, scenes and lateguard cost
    almost nothing and never sound: the 2.1 gate's lateguard left no voice out and scenes saw no re-struck note begin"""
    from dnfw.waverider import loader as LD
    return LD.preloaded(stream) if LD.ENABLED else stream


def snapshot_path(dk, stock: bytes, work: pathlib.Path) -> pathlib.Path:
    reader, _, _ = m1.reader_code(False, work)
    m2mach = m2.Machine(dk, stock, reader, testtable.table())
    snap = OUT / f"m2_init_{m2mach.sha[:12]}{fx.INIT_REV}.snap"
    if not snap.exists():
        raise SystemExit(f"{snap.name} missing: run scripts/sharc_waverider_voice.py once "
                         "(it builds and caches the engine-init snapshot, ~18 min)")
    return snap, m2mach


def init_on(snap, m2mach, image: Image, warm: bool = False, loader: bool = False):
    """The Milestone 2 post-init snapshot, re-pointed at IMAGE (engine init never
    touches the spans we add or the two words we patch; step 2 checks the spans).
    2.0 (dnfw.waverider.loader): the DSP loader's boot part runs in entry_mark's hook once the tables are READY, copies
    code the runner only decodes from its image and calls the cache steps; it is held off (BOOT = BOOT_BAD: the hook
    goes straight back) unless LOADER (scripts/sharc_loader_step.py, which runs it). The word is free in stock's state
    block too (dnfw.waverider.mbx), so a stock image's run gets the same poke and never reads it"""
    runner = fx.sr.load_snapshot(str(snap), m2mach.memory)
    runner.data = image.memory
    runner.state = dataclasses.replace(runner.state, concrete=image.memory)
    # v0.17: the build ships an empty pool; the test sounds go in as the ColdFire's loader
    # would put samples there
    # (v0.19: BEAT with sixteen slices of its own, for SLICE)
    beat = len(SL.test_samples()[3])
    pool = SL.pool_bytes(SL.test_samples(), dsp.SMP_POOL_DDR, SL.test_rates(), SL.test_fmts(),
                         SL.TEST_NAMES, [(), (), (), [(beat * k // 16, beat * (k + 1) // 16, beat * k // 16)
                                                      for k in range(16)]])
    for k in range(0, len(pool), 4):
        m2.poke(runner.state, dsp.SMP_POOL_DDR + k, struct.unpack_from("<I", pool, k)[0])
    # v0.26: the tables the ColdFire sends over the link at power-on (the host's pitch table
    # and zpack, at the pool's table area), then the word that says they are whole
    Lm = PL.layout().md
    shipped = MDK.tables_bytes()
    for k in range(0, len(shipped), 4):
        m2.poke(runner.state, Lm.T[MDK.SHIPPED] + k, struct.unpack_from("<I", shipped, k)[0])
    m2.poke(runner.state, Lm.ready, SM.TABLE_MAGIC)
    m2.poke(runner.state, Lm.ready + SM.TABLE_SUM_AT, MDK.table_sum())   # 2026-11-12: and this build's checksum
    from dnfw.waverider import loader as LD
    if LD.ENABLED and not loader:
        m2.poke(runner.state, LD.S["BOOT"], LD.BOOT_BAD)
    _twin_copy(runner.state, image)            # 2026-11-10: as entry_mark.asm leaves B (step_twin checks it)
    _chorus_copy(runner.state, image)          # 2026-11-12: as the build's FX init leaves the chorus (in L2)
    if warm:
        # v0.17: the Machinedrum's sine and tables as the DSP has them 0.7 s after power-on
        # (it fills them itself, 32 blocks; the "sine" run checks that fill word for word),
        # so the machines' runs hear them from their first note
        from dnfw.md import bench as MDB
        L = PL.layout().md
        l2 = MDK.l2_copy_spans(L)              # 2026-11-14: and the tables_in_l2 copies, as the fill's last block
        for a, w in MDB.table_mem(L).items():  # leaves them (the fill word says done: the DSP will not copy again)
            if L.tables <= a < L.T[MDK.SHIPPED] or any(lo <= a < hi for lo, hi in l2):
                m2.poke(runner.state, a, w)
        m2.poke(runner.state, L.C["fill"], MDK.Z_N)
        # v0.26: and the Digibank stand-in DENS and DDRW read, built (8 s after the tables)
        from dnfw.mnm import dpro as MNP
        for a, w in MNP.bench_words(L.mnm).items():
            m2.poke(runner.state, a, w)
    return runner


def fixups(hooks=None) -> fx.Fixups:
    return m4.fixups(hooks)


# -- frames --------------------------------------------------------------------------------------

def base_frame(sound, machines, *, t0=5, others=None, overrides=None, note=0x3C00,
               trigger=False, trigger_others=False) -> FR.Frame:
    """Track 0 on machine T0 with WaveTone's machine page (group 1) plus OVERRIDES;
    OTHERS = {track: machine type} for tracks 1-15 (default MIDI)."""
    # machines' defaults are the sound's scale, which is what the instrument's frame
    # carries (read through the USB probe, 2026-09-30)
    track0 = {**machines.get(1, {}), TUN1: TUN1_ZERO, **(overrides or {})}
    f = FR.init_frame(sound, t0, trigger=trigger, track0=track0)
    f.header(FR.NOTE, 0, note)
    for t, m in (others or {}).items():
        f.header(FR.MACHINE, t, m)
        f.sound(t, machines.get(m, {}) if m in machines else {})
        if trigger and trigger_others:
            f.trigger(t)
    return f


REST_OFF, REST_CLOSE = 3, 4                      # 2026-12-19: a rest run's note-off; the blocks REL 0 takes to close


def let_go(frame: bytes, b: int, off: bool = True, t: int = 0) -> bytes:
    """a rest run's frame: track T's AMP release at 0, its note-off at block REST_OFF (OFF)"""
    f = FR.Frame(bytearray(frame))
    f.param(t, 85, 0)
    if off and b == REST_OFF:
        f.trigger(t, masks=(36, 40))
    return f.to_bytes()


def swap16(data: bytes) -> bytes:
    out = bytearray(data)
    out[0::2], out[1::2] = data[1::2], data[0::2]
    return bytes(out)


def load_frames(a) -> list[bytes] | None:
    if a.frame:
        return [pathlib.Path(a.frame).read_bytes()]
    if a.frame_be:
        return [swap16(pathlib.Path(a.frame_be).read_bytes())]
    if a.frames:
        return [pathlib.Path(p).read_bytes() for p in sorted(glob.glob(a.frames))]
    return None


# -- running blocks ------------------------------------------------------------------------------

def run_blocks(init, frames, blocks: int, extra_hooks=None):
    """BLOCKS calls of sw 0x1c2712, FRAMES(b) -> frame bytes. Records, per block: every
    track buffer after the type-5 loop (at 0x1c944c) and at the end of the dispatch;
    track 0 at the amp's input and output; each type-5 track's inputs as the DSP holds
    them at PERC's entry, PERC's output and state against the model's (dnfw.perc.program
    run on the DSP's memory at that entry); loop entries."""
    state = init
    out = {"machine": [], "amp_in": [], "amp_out": [], "buffers": [], "buffer_bits": [], "t5_inputs": [],
           "perc": [], "smp": [], "loop_entries": 0, "smp_entries": 0, "setup": []}
    instr = wall = 0
    for b in range(blocks):
        tap = {}

        def at_dispatch(r):
            tap["bufs"] = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]

        def at_loop(r):
            # PERC's entry: each type-5 track's inputs, and the model (dnfw.perc.program,
            # the same program as the assembled code) run on the DSP's memory as it is here
            out["loop_entries"] += 1
            ins, model = {}, {}
            # wr_perc first fills more of the Machinedrum's sine and tables (until whole):
            # the model does the same on the memory here before its voices run
            from dnfw.perc.dsl import Mem as _Mem, Prog as _Prog
            st0 = r.state
            filled = _Mem(lambda a, st0=st0: m2.word(st0, a) or 0)
            global LAST_MODEL_MEM                     # 2026-11-16: the model's memory, for a step's diagnosis
            LAST_MODEL_MEM = filled
            fp = _Prog("run", mem=filled)
            fp.spill = PERC_L.md.C["ash"]
            PP.frame_guard(fp)                         # 2026-11-26 (t9): first, the frame guard (dnfw.perc.fresh)
            MDK.table_fill(fp, PERC_L.md)
            from dnfw.mnm import dpro as MNP           # v0.26: and the Digibank stand-in's build
            MNP.build(fp, PERC_L.md.mnm)
            filled.put(PERC_L.C["mcost"], 0)           # and the Monomachine voices' cost, carried slot to slot
            PP.mnm_ages(fp, PERC_L)                    # v0.29: and their ages (the newest first)
            PP.para_prepass(fp, PERC_L)                # 2026-11-15: ANALOG 2's PARA chords and roles
            # 2026-11-15 (PARA): the slots in the DSP's order (ORDER, the newest first) on one memory, as wr_perc runs
            # them: a chord's leader reads its members' streams, written earlier in the block (until then each slot
            # ran on its own copy, in slot order: the same outputs for slots that share nothing)
            for t in [filled.get(PERC_L.md.mnm.scratch + PP.ORDER_OFF + 4 * k) for k in range(16)]:
                rec = V.track_record(t)
                if (m2.word(r.state, rec + V.TRACK_MACHINE) == 5
                        and frame_word(r.state, FR.header_offset(FR.MACHINE, t))
                        in (PP.MACHINE_TYPE, *PP.VOICE_TYPES)):       # v0.26: and the Monomachine's ((2.0 item 7) a genie's)
                    ins[t] = {"note": V.bits_f32(m2.word(r.state, NOTE_CELL + 4 * t) or 0),
                              "trig": bool(((m2.word(r.state, TRIG_WORD) or 0) >> 16) & (1 << t)),
                              "type": frame_word(r.state, FR.slot_offset(t, PM.TYPE_REC[1])),
                              "params": [frame_word(r.state, FR.slot_offset(t, slot))
                                         for _rid, slot, _lo, _top in PM.PARAMS]}
                    st = r.state
                    if filled.get(PERC_L.md.C["fill"]) < MDK.Z_N:
                        # v0.26: wr_perc runs no voice until the tables are whole (perc.program):
                        # the slot's buffer and state stay as they are
                        buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                        model[t] = {"out": [filled.get(buf + 4 * k) for k in range(BLOCK)],
                                    "state": [filled.get(PERC_L.state + 128 * t + 4 * k)
                                              for k in range(PM.STATE_WORDS)],
                                    "steps": 0}
                        continue
                    p, mem = PP.run_voice(PERC_L, None, t, mem=filled)
                    buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                    model[t] = {"out": [mem.get(buf + 4 * k) for k in range(BLOCK)],
                                "state": [mem.get(PERC_L.state + 128 * t + 4 * k)
                                          for k in range(PM.STATE_WORDS)],
                                "steps": p.steps}
            tap["t5_inputs"] = ins
            tap["perc_model"] = model

        def at_after_perc(r):
            # the sample machines' entry, PERC's tail: what PERC left in each type-5
            # track's buffer and state; then the sample machines' model (dnfw.sampler.program
            # run on the DSP's memory here) for every track on a rendered sample machine
            if "perc_dsp" in tap:
                return
            tap["perc_dsp"] = {t: {"out": [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)],
                                   "state": [m2.word(r.state, PERC_L.state + 128 * t + 4 * k) or 0
                                             for k in range(PM.STATE_WORDS)]}
                               for t in tap.get("perc_model", {})}
            out["smp_entries"] += 1
            model = {}
            for t in range(16):
                ty = frame_word(r.state, FR.header_offset(FR.MACHINE, t))
                if ty in SMP_RENDERED:
                    st = r.state
                    p, mem = SP.run_voice(SMP_L, lambda a, st=st: m2.word(st, a) or 0, t, ty)
                    buf = m2.word(st, PP.BUFFERS + 4 * t) or 0
                    model[t] = {"type": ty, "out": [mem.get(buf + 4 * k) for k in range(BLOCK)],
                                "state": [mem.get(SMP_L.state + SP.STATE_STRIDE * t + 4 * k)
                                          for k in range(SP.STATE_STRIDE // 4)],
                                "steps": p.steps}
            tap["smp_model"] = model

        def at_after_smp(r):
            # RESONATOR's entry, the sample machines' tail
            if "smp_dsp" in tap:
                return
            tap["smp_dsp"] = {t: {"out": [m2.word(r.state, tap["bufs"][t] + 4 * k) or 0 for k in range(BLOCK)],
                                  "state": [m2.word(r.state, SMP_L.state + SP.STATE_STRIDE * t + 4 * k) or 0
                                            for k in range(SP.STATE_STRIDE // 4)]}
                              for t in tap.get("smp_model", {})}

        def at_resume(r):
            tap["machine"] = [m2.floats(r.state, tap["bufs"][t], BLOCK) for t in range(16)]

        def amp(r):
            if m2.word_reg(r, "R12") == tap["bufs"][0] and "amp_in" not in tap:
                tap["amp_in"] = m2.floats(r.state, tap["bufs"][0], BLOCK)

        def amp_ret(r):
            if "amp_in" in tap and "amp_out" not in tap:
                tap["amp_out"] = m2.floats(r.state, tap["bufs"][0], BLOCK)

        def guard(r):
            out["setup"].append(("guard", b, m2.word_reg(r, "R2")))

        def table_read(r):
            out["setup"].append(("table", b, m2.word_reg(r, "M4")))

        def none_arm(r):
            out["setup"].append(("none-arm", b, None))

        hooks = {m3.DISPATCH: at_dispatch, dsp.PERC_SW: at_loop, dsp.SMP_SW: at_after_perc,
                 dsp.PING_SW: at_after_smp,
                 LOOP_RESUME: at_resume,
                 m3.AMP_STAGE: amp, AMP_RETURN: amp_ret, SETUP_GUARD: guard,
                 SETUP_TABLE_READ: table_read, SETUP_NONE: none_arm}
        for k, fn in (extra_hooks or {}).items():
            if k in hooks:                      # both: ours first, then the step's
                hooks[k] = (lambda f0, f1: lambda r: (f0(r), f1(r)))(hooks[k], fn)
            else:
                hooks[k] = fn
        f = fixups(hooks)
        r = m4.unpack_call(state, frames(b))
        t0 = time.perf_counter()
        res = fx.run(r, 8_000_000, f)
        wall += time.perf_counter() - t0
        if not (res[0] == "halt" and res[1].pc_sw == m4.UNPACK_RETURN):
            halt = f"{res[1].reason} at {res[1].pc_sw:#x}" if res[0] == "halt" else f"{res[0]} at {res[1]:#x}"
            return {**out, "ok": False, "blocks": b, "halt": halt}
        out["machine"].append(tap.get("machine"))
        out["amp_in"] += tap.get("amp_in", [0.0] * BLOCK)
        out["amp_out"] += tap.get("amp_out", [0.0] * BLOCK)
        out["buffers"].append([m2.floats(r.state, tap["bufs"][t], BLOCK) for t in range(16)])
        out["buffer_bits"].append([[m2.word(r.state, tap["bufs"][t] + 4 * k) for k in range(BLOCK)]
                                   for t in range(16)])
        out["t5_inputs"].append(tap.get("t5_inputs", {}))
        model, got = tap.get("perc_model", {}), tap.get("perc_dsp", {})
        out["perc"].append({t: {"out_mismatches": sum(1 for x, y in zip(model[t]["out"], got.get(t, {}).get("out", [])) if x != y)
                                + (0 if t in got else BLOCK),
                                "state_mismatches": sum(1 for x, y in zip(model[t]["state"], got.get(t, {}).get("state", [])) if x != y)
                                + (0 if t in got else PM.STATE_WORDS),
                                "out": [V.bits_f32(x) for x in got.get(t, {}).get("out", [])],
                                # 2026-11-16: where they differ, (sample, the model's word, the DSP's) (a diagnosis)
                                "differ": [(k, x, y) for k, (x, y) in enumerate(zip(model[t]["out"],
                                                                                   got.get(t, {}).get("out", [])))
                                           if x != y][:8],
                                "model_out": [V.bits_f32(x) for x in model[t]["out"]],   # v0.94: the fade in's input
                                "model_steps": model[t]["steps"],
                                "state": got.get(t, {}).get("state", [])} for t in model})   # v0.96: step persist reads it
        model, got = tap.get("smp_model", {}), tap.get("smp_dsp", {})
        out["smp"].append({t: {"type": model[t]["type"],
                               "out_mismatches": sum(1 for x, y in zip(model[t]["out"], got.get(t, {}).get("out", [])) if x != y)
                               + (0 if t in got else BLOCK),
                               "state_mismatches": sum(1 for x, y in zip(model[t]["state"], got.get(t, {}).get("state", [])) if x != y)
                               + (0 if t in got else SP.STATE_STRIDE // 4),
                               "out": [V.bits_f32(x) for x in got.get(t, {}).get("out", [])],
                               "model_steps": model[t]["steps"]} for t in model})
        instr += res[2]
        state = r
    return {**out, "ok": True, "blocks": blocks, "instructions": instr, "wall_s": round(wall, 1),
            "state": state}


def frame_word(state, offset: int) -> int:
    """The 16-bit word at OFFSET of the frame copy the unpack made."""
    a = FRAME_COPY + offset
    w = m2.word(state, a & ~3) or 0
    return (w >> 16) & 0xFFFF if a & 2 else w & 0xFFFF


def track_series(run, t) -> list[float]:
    return [x for blk in run["machine"] if blk for x in blk[t]]


def mismatches(a, b) -> int:
    if len(a) != len(b):
        return -1
    return sum(1 for x, y in zip(a, b) if x != y)


def zero_crossings(s) -> int:
    return sum(1 for a, b in zip(s, s[1:]) if (a < 0) != (b < 0))


# -- step 1: decode --------------------------------------------------------------------------------

def norm(text: str) -> str:
    t = text.split("//", 1)[0].strip().rstrip(";").lower()
    t = re.sub(r"\bf(\d+)\b", r"r\1", t)
    t = re.sub(r"(?<![\w.])(-?)(\d+)\b(?!x)", lambda m: f"{m.group(1)}0x{int(m.group(2)):x}", t)
    t = re.sub(r"0x0*([0-9a-f]+)", r"0x\1", t)
    # an absolute DDR address the assembler takes signed (DM(-0x7c000000)) and selmap prints
    # unsigned (dm (0x84000000)): one 32-bit address either way
    t = re.sub(r"dm\((\s*)-0x([0-9a-f]{7,8})\)",
               lambda m: f"dm({(-int(m.group(2), 16)) & 0xFFFFFFFF:#x})", t)
    return re.sub(r"\s+", "", t)


def selmap_text(code: bytes, work: pathlib.Path) -> dict[int, tuple[int, str]]:
    blob = work / "walk.bin"
    blob.write_bytes(code)
    r = m1._wsl(f"{m1.SELMAP} < {m1._wsl_path(blob)}\n", work)
    out = {}
    for line in r.stdout.splitlines():
        p = line.split("\t", 2)
        if len(p) == 3:
            out[int(p[0])] = (int(p[1]), p[2])
    return out


def selmap_move(word: int, text: str) -> str:
    """selmap's TEXT of a 48-bit WORD, its two misreadings of the compute-and-move forms undone from the word's own bits
    (2026-12-25; selinstr's decoder, not the code: digikit reads both as the source, and stock's own code has 17 of the first
    and 107 of the second). Type 3a: M is bits 40:38, selmap reads 39:38 and adds 4, so M0..M3 come out as M4..M7. Type 4a: bit
    38 is U (post-modify), selmap reads it as G and prints `PM (n,I)`, though PM goes through I8..I15 only"""
    form = word >> 45
    if form == 0b010 and not word >> 40 & 1:
        return re.sub(r"(\(|,)(\s*)m([4-7])\b", lambda m: f"{m.group(1)}{m.group(2)}m{int(m.group(3)) - 4}", text, count=1)
    if form == 0b011 and not word >> 44 & 1 and not word >> 40 & 1 and word >> 38 & 1:
        return re.sub(r"\bpm \((-?\w+),(i\d+)\)", r"dm (\2,\1)", text, count=1)
    return text


MOVE = re.compile(r"\b(DM|PM)\(\s*(I\d+|M\d+|-?\w+)\s*,\s*(I\d+|M\d+|-?\w+)\s*\)")


def move_disagrees(insn, line: str) -> str | None:
    """LINE's one memory operand against digikit's fields of a compute-and-move form (types 3a and 4a): what differs, or None"""
    kind, src = insn.type_name[:2], line.split("//", 1)[0]
    ops = list(MOVE.finditer(src))
    if kind not in ("3a", "4a") or len(ops) != 1:
        return None
    f = {k if k.startswith("data") else k.split("[")[0]: v for k, v in (insn.fields or {}).items()}
    space, a, b = ops[0].groups()
    post = a.startswith("I")
    index, step = (a, b) if post else (b, a)
    if kind == "3a":
        got_step = f"M{f['m'] + 8 * f['g']}"
    else:
        n = f["data[5:5]"] << 5 | f["data[4:0]"]
        got_step, step = n - 64 * (n > 31), int(step, 0)
    want = (space == "PM", index, step, post, src[ops[0].end():].lstrip().startswith("="))
    got = (bool(f["g"]), f"I{f['i'] + 8 * f['g']}", got_step, bool(f["u"]), bool(f["d"]))
    return None if got == want else f"digikit (PM, I, step, post-modify, write) {got} vs {want}"


def perc_links_ok() -> bool:
    """PERC: the block counter's jump into wr_perc (L2), wr_perc's tail into smp.asm's wr_smp, its
    tail into inserts.asm's wr_ins (2026-11-09), and that one's into ping.asm's wr_ping (v0.26:
    RESONATOR and CZ gone): addresses, not labels."""
    count = (SHARC / "block_count.asm").read_text(encoding="utf-8")
    perc = (SHARC / "perc.asm").read_text(encoding="utf-8")
    return (f"JUMP {dsp.PERC_SW:#x};" in count
            and re.findall(r"JUMP (0x[0-9a-f]+);\s*// smp.asm's wr_smp", perc) == [f"{dsp.SMP_SW:#x}"]
            and _smp_tail_ok()
            and _ins_tail_ok())


def _smp_tail_ok() -> bool:
    """smp.asm's tail: into inserts.asm's wr_ins; (2.0, the rift lamps: dnfw.rift.walk) with RIFT's walk built, into
    rift.asm's wr_rift, whose tail JUMPs on to wr_ins"""
    from dnfw.waverider import loader as LD
    smp = (SHARC / "smp.asm").read_text(encoding="utf-8")
    if not LD.RIFT_UNITS:
        return re.findall(r"JUMP (0x[0-9a-f]+);\s*// inserts.asm's wr_ins", smp) == [f"{dsp.INS_SW:#x}"]
    rift = (SHARC / "rift.asm").read_text(encoding="utf-8")
    return (re.findall(r"JUMP (0x[0-9a-f]+);\s*// 2.0: rift.asm's wr_rift", smp) == [f"{dsp.RIFT_SW:#x}"]
            and re.findall(r"JUMP (0x[0-9a-f]+);\s*// inserts.asm's wr_ins", rift) == [f"{dsp.INS_SW:#x}"]
            and not re.findall(r"JUMP (0x[0-9a-f]+);\s*// inserts.asm's wr_ins", smp))


def perc_span_links_ok() -> bool:
    """2026-11-12 (perc-layout): PERC's spans jump into each other by address: every `JUMP 0x..; // -> label.` and
    `= 0x..; // return address - 1: label. - 1` of perc.asm, perc2a.asm and perc2b.asm holds that label's address
    (its source's offsets from selas, at its span's sw), whichever span defines it"""
    import sharc_resolve_jumps as R                      # noqa: PLC0415
    names = {"perc": dsp.PERC_SW, **{n: sw for n, (_a, _s, sw) in dsp.PERC_SPANS.items()}}
    addr, texts = {}, {}
    for name, sw in names.items():
        texts[name] = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        offs = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))["instruction_offsets"]
        for lab, k in R.labels(texts[name]).items():
            if k < len(offs):
                addr[lab] = sw + offs[k] // 2
    for text in texts.values():
        for m in R.JUMP.finditer(text):
            if addr.get(m.group(4)) != int(m.group(2), 16):
                return False
        for m in R.RET.finditer(text):
            if addr.get(m.group(4)) is None or addr[m.group(4)] - 1 != int(m.group(2), 16):
                return False
    return True


def _ins_tail_ok() -> bool:
    """inserts.asm's last JUMP: to the A2 filter machines' pass when it is built (2026-11-09), which
    JUMPs on to PING; else straight to PING"""
    ins = (SHARC / "inserts.asm").read_text(encoding="utf-8")
    from dnfw.engines.analog2.filters import design as AD                    # the build's choice, not a file left over
    a2f = SHARC / "a2f.asm"
    if not AD.BUILT_MODELS:
        return re.findall(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_ping", ins) == [f"{dsp.PING_SW:#x}"]
    # 2026-11-25: FILTER 2 (2026-11-22, scripts/gen_inserts_asm.py's own choice) puts its wr_f2cap between the A2
    # filter pass and PING: a2f -> wr_f2cap -> PING
    from dnfw.filter2 import design as F2                                     # noqa: PLC0415
    if F2.BUILT:
        return (re.findall(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_ping", ins) == [f"{dsp.A2F_SW:#x}"]
                and re.findall(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_ping, or FILTER 2's wr_f2cap",
                               a2f.read_text(encoding="utf-8")) == [f"{F2.CAP_SW:#x}"]
                and re.findall(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_ping",
                               (SHARC / "f2cap.asm").read_text(encoding="utf-8")) == [f"{dsp.PING_SW:#x}"])
    return (re.findall(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_ping", ins) == [f"{dsp.A2F_SW:#x}"]
            and f"JUMP {dsp.PING_SW:#x};" in a2f.read_text(encoding="utf-8"))


def no_gran_link() -> bool:
    """v0.28: GRAN and SHFT removed: nothing in ping.asm jumps to their former code."""
    ping = (SHARC / "ping.asm").read_text(encoding="utf-8")
    return f"JUMP {dsp.GRAN_SW:#x};" not in ping and "wr_gran" not in ping and "wr_s_track" not in ping


def gran_links_ok() -> bool:
    """GRAN: ping.asm's jump into wr_gran, and wr_gran's back to ping's wr_p_next."""
    import sharc_resolve_jumps as R                      # noqa: PLC0415
    ping = (SHARC / "ping.asm").read_text(encoding="utf-8")
    spec = json.loads((SHARC / "ping.json").read_text(encoding="utf-8"))
    nxt = dsp.PING_SW + spec["instruction_offsets"][R.labels(ping)["wr_p_next"]] // 2
    g = (SHARC / "gran.asm").read_text(encoding="utf-8")
    back = re.compile(r"JUMP (0x[0-9a-f]+);\s*// ping.asm's wr_p_next")
    return (f"IF EQ JUMP {dsp.GRAN_SW:#x};" in ping
            and [int(x, 16) for x in back.findall(g)] == [nxt])


def smp_spans() -> tuple[str, ...]:
    """smp.asm's spans in the image: (2.1) with the engines' lamp (dnfw.sampler.dt2lamp) STRETCH's is its unit's"""
    from dnfw.sampler import dt2lamp
    return ("smp",) if dt2lamp.on() else ("smp", "smpsr")


def decode_check(dk, image: Image, work: pathlib.Path, use_selmap: bool) -> dict:
    from dnfw.sampler import stretch
    res = {}
    for name, load_sw in (("perc", dsp.PERC_SW), ("smp", dsp.SMP_SW), *((("smpsr", stretch.code_sw()),) if "smpsr" in smp_spans() else ()),
                          ("block_count", dsp.COUNT_SW),
                          ("ping", dsp.PING_SW),                           # v0.28: GRAN removed
                          *((n, sw) for n, (_a, _s, sw) in dsp.PERC_SPANS.items())):   # 2026-11-12: perc-layout
        spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
        parcels = bytes.fromhex(spec["object_parcels_be"])
        code = sharc_object.load_bytes(parcels)
        lines = [ln for ln in (SHARC / f"{name}.asm").read_text(encoding="utf-8").splitlines()
                 if (t := ln.split("//", 1)[0].strip()) and not t.startswith(".") and not t.endswith(":")]
        offsets = spec["instruction_offsets"]
        sel = selmap_text(code, work) if use_selmap else {}
        bad = []
        for k, off in enumerate(offsets):
            end = offsets[k + 1] if k + 1 < len(offsets) else len(code)
            insn = dk.st.decode_at(image.memory, None, load_sw + off // 2)
            if insn.kind in ("unknown", "uncertain") or (insn.length_bytes or 0) != end - off:
                bad.append(f"+{off} digikit {insn.type_name}/{insn.length_bytes} vs {end - off}")
            if (why := move_disagrees(insn, lines[k])) is not None:
                bad.append(f"+{off} {why} for '{lines[k].strip()}'")
            mfc = mf.parse(lines[k])
            if mfc is not None:                  # a multifunction line: digikit's compute field is ours
                fl = insn.fields or {}
                dkc = (fl["compute[22:16]"] << 16 | fl["compute[15:0]"]) if "compute[22:16]" in fl else fl.get("compute")
                if dkc != mfc:
                    bad.append(f"+{off} digikit compute {dkc if dkc is None else hex(dkc)} vs {mfc:#x} for '{lines[k].strip()}'")
            if use_selmap:
                n, text = sel.get(off, (0, "?"))
                if n == 6:
                    text = selmap_move(int.from_bytes(parcels[off:off + 6], "big"), text)
                want = norm(lines[k])
                # (selmap reads the float multifunction categories 011000/011001 as `Fm = MRF + Fx * Fy`:
                # a known misreading, so for these lines its text, minus the MRF, must still be the source)
                got = norm(text.replace("=mrf+", "=") if mfc is not None else text)
                if "do" in want and "until" in want:
                    same = got.startswith(want.split("do")[0] + "do")
                else:
                    same = got == want
                if n != end - off or not same:
                    bad.append(f"+{off} selmap {n}B '{text}' vs source '{lines[k].strip()}'")
        # (a source committed with its branch targets unresolved decodes fine and jumps
        # to 0 -- PING's first block did, mid-way through a change: every target must be
        # filled, scripts/sharc_resolve_jumps.py)
        src = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        bad += [f"unresolved: {m.group(0)}" for m in re.finditer(r"JUMP\s+0x0;|\(PC, 0x0\);|=\s*0x0;\s*// return address", src)]
        res[name] = {"instructions": len(offsets), "bytes": len(code), "disagreements": bad,
                     "source_sha256_matches": spec["source_sha256"] == hashlib.sha256(
                         (SHARC / f"{name}.asm").read_bytes().replace(b"\r\n", b"\n")).hexdigest()}
    entry = dk.st.decode_at(image.memory, None, dsp.ENTRY_SW)
    nop = dk.st.decode_at(image.memory, None, dsp.ENTRY_SW + 3)
    nxt = dk.st.decode_at(image.memory, None, LOOP_RESUME)
    fields = entry.fields or {}
    res["entry"] = {"type": entry.type_name, "fields": {k: v for k, v in fields.items()},
                    "len": entry.length_bytes, "nop": nop.type_name, "after": nxt.type_name}
    ok = all(not res[n]["disagreements"] and res[n]["source_sha256_matches"]
             for n in ("perc", *smp_spans(), "block_count", "ping", *dsp.PERC_SPANS)) \
        and perc_links_ok() and perc_span_links_ok() and no_gran_link() and entry.type_name.startswith("8a") \
        and entry.length_bytes == 6 and nop.length_bytes == 2
    return {"ok": ok, "detail": res}


# -- WAVs ------------------------------------------------------------------------------------------

def wav(name, samples, seconds, wavs, what, normalise=False):
    n = int(seconds * RATE)
    pk = V.peak(samples)
    scale = 0.9 / pk if normalise and pk else 1.0
    looped = 0 < len(samples) < n
    data = V.loop_to([x * scale for x in samples], n) if looped else [x * scale for x in samples]
    path = OUT / name
    m1.write_wav(path, data, RATE)
    wavs.append({"file": str(path), "seconds": round(len(data) / RATE, 3),
                 "rendered_samples": len(samples), "looped": looped, "gain": round(scale, 4),
                 "peak": pk, "rms": V.rms(samples),
                 "what": what + (" -- LOOPED from %d rendered samples" % len(samples) if looped else "")})


# -- main ------------------------------------------------------------------------------------------

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--image", type=pathlib.Path,
                   default=ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip")
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC",
                                                       ROOT.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=8)
    p.add_argument("--seconds", type=float, default=2.5)
    p.add_argument("--frame", help="a 2,688-byte frame in DSP memory order (dnfw.waverider.frame)")
    p.add_argument("--frame-be", help="a frame as the ColdFire holds it at 0x80005e60 (16-bit BE)")
    p.add_argument("--frames", help="a glob of per-block frames (DSP order), sorted")
    p.add_argument("--no-selmap", action="store_true", help="skip selmap (no WSL)")
    p.add_argument("--steps", default="rift-light,rift-heavy,rift-guard,rift-fascia,rift-beside,rift-turned,rift-frame,decode,map,voice,guard,stress,chords,smpcost,garbage,wipe,smp,smplamp,link,rec,flexlevel,mainmark,mainrec,recwhole,pvmix,dacover,cueout,levels,clipinner,fdn8,xdly,jsend,sendfx,boost,inserts,insall,a2f,inspost,insbus,insstop,pitrack,mainmix,insorder,tdm,twin,stock,stockout,cuemain,trkbuf,tableready,mnm-ma,mnm-mb,mnm-drone,mnm-a2,mnm-para-a2,mnm-para-juno,mnm-plaits,drum-kick,drum-snare,drum-hats,drum-tom-clap,drum-cym,drum-retrig,drum-guard,drum-choke,ghost-z,ghost-d,ghost-h,partstale,frame,reserve,mtune,slotedge,pageslip,lockout,scenes,lateguard,park,heldnote,parains,scratch-1,scratch-2,scratch-3,scratch-4")   # v1.12: park (audit F48)   # v0.99: slotedge (every machine-page slot at its edge words)   # v0.96: mtune (the Monomachine machines follow MASTER TUNE)   # 2026-11-16: mnm in its parts (MNM_PARTS); "mnm" runs it whole   # v0.27: shft, gran removed; v0.45: ping removed   # voice: PERC
    p.add_argument("--tag", default="", help="names this run's frame WAVs and report: m5_frame_TAG_*.wav, m5_report_TAG.json")
    a = p.parse_args(argv)
    if a.seconds < 2:
        raise SystemExit("--seconds must be at least 2")
    steps = set(a.steps.split(","))
    nobody = sharc_step_names.unknown(steps, p.get_default("steps").split(","), pathlib.Path(__file__).read_text(encoding="utf-8"))
    if nobody:                                      # (2026-12-19: skipped in silence before, and the run passed)
        raise SystemExit(f"--steps: nothing runs {', '.join(nobody)}")
    default_parts = [x for x in p.get_default("steps").split(",") if x.startswith("mnm-")]
    if sorted(default_parts) != sorted(mnm_parts()) or not {x for x in steps if x.startswith("mnm-")} <= set(mnm_parts()):
        raise SystemExit(f"--steps: the mnm parts are {', '.join(mnm_parts())} (the default must list them all)")
    # (the drum parts' module read only when a drum part runs: no other part's reuse record holds it)
    default_drum = [x for x in p.get_default("steps").split(",") if x.startswith("drum-")]
    if any(x.startswith("drum-") for x in steps) and (sorted(default_drum) != sorted(drum_parts())
                                                       or not {x for x in steps if x.startswith("drum-")} <= set(drum_parts())):
        raise SystemExit(f"--steps: the drum parts are {', '.join(drum_parts())} (the default must list them all)")
    default_rift = [x for x in p.get_default("steps").split(",") if x.startswith("rift-")]
    if any(x.startswith("rift-") for x in steps) and (sorted(default_rift) != sorted(rift_parts())
                                                       or not {x for x in steps if x.startswith("rift-")} <= set(rift_parts())):
        raise SystemExit(f"--steps: the rift parts are {', '.join(rift_parts())} (the default must list them all)")
    OUT.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()
    dk = m1.Digikit(a.digikit)
    fx.bind(str(a.digikit / "tools"))
    m4.IMAGE = a.image
    stock = m1.dn2_section7(a.image)
    sound, machines = m4.init_sound(a.image)
    m5 = Image(dk, dsp.section7(stock))
    stock_img = Image(dk, stock)
    s7 = OUT / "m5_section7_waverider.bin"
    s7.write_bytes(m5.stream)
    report = {"digikit": {"path": str(a.digikit), "head": dk.head}, "section7_sha256": m5.sha,
              "section7_bytes": len(m5.stream), "section7_file": str(s7),
              "placements": dsp.placements(), "blocks": a.blocks}
    results, wavs = {}, []
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = pathlib.Path(tmp)
        snap, m2mach = snapshot_path(dk, stock, work)

        if "decode" in steps:
            print("step 1: decode")
            s1 = decode_check(dk, m5, work, not a.no_selmap)
            s1["checks"] = {
                "section 7 is dnfw.waverider.dsp.section7(stock)": m5.sha == hashlib.sha256(dsp.section7(stock)).hexdigest(),
                "every instruction reads as its source to digikit and selmap, on selas's boundaries,"
                " sources match their objects; the entry decodes as a 48-bit jump + 16-bit nop": s1["ok"],
            }
            s1["ok"] = all(s1["checks"].values())
            results["1_decode"] = s1
            show(s1)
            for n in ("perc", *smp_spans(), "block_count", "ping", *dsp.PERC_SPANS):
                for d in s1["detail"][n]["disagreements"][:20]:
                    print("     ", n, d)

        init = init_on(snap, m2mach, m5)
        # v0.17: the same with the Machinedrum's sine and tables already filled, as 0.7 s after
        # power-on, for runs whose track 0 is a PERC voice heard from its first blocks (a
        # second image: the warm tables must not reach the cold runs' memory)
        warm_init = []

        def warm():
            if not warm_init:
                warm_init.append(init_on(snap, m2mach, Image(dk, m5.stream), warm=True))
            return warm_init[0]
        if "map" in steps:
            print("\nstep 2: map")
            results["2_map"] = step_map(dk, snap, m2mach, m5, stock, init, sound, machines)
            show(results["2_map"])

        # (2.0 stage 3) from here on the insert genies as the loader leaves them LIVE (the "wishes" lamp installed,
        # dnfw.waverider.loader.preloaded): the base keeps no built-in copy of RECT, so the steps that play it run on this
        # image; decode and map above hold the shipped section 7 itself
        from dnfw.waverider import loader as LD
        stock_m5_stream = m5.stream              # (smplamp: the same image with the dt2 unit's patches left out)
        if LD.ENABLED and LD.INS_UNITS:
            m5 = Image(dk, LD.preloaded(m5.stream))
            init = init_on(snap, m2mach, m5)
            warm_init.clear()

        if "voice" in steps:
            print("\nstep 3: PERC")
            s3 = step_perc(warm(), sound, machines,
                           a.blocks, cold=init)
            results["3_perc"] = {k: v for k, v in s3.items() if k != "runs"}
            show(s3)
            runs = s3["runs"]
            for k, name in enumerate(PM.NAMES):
                r = runs[f"g{k // 8}"]
                if r["ok"]:
                    wav(f"perc_{k:02d}_{name}.wav", perc_series(r, k % 8), a.seconds, wavs,
                        f"PERC {name} (the owner's defaults, note 60, trigger on block 1): track 0's "
                        "buffer as PERC left it, bit-exact to dnfw.perc.program")
            if runs["g0"]["ok"]:
                wav("perc_amp_out.wav", runs["g0"]["amp_out"], a.seconds, wavs,
                    "TRX-BD at the amp's output, the end of the per-track chain")
            del s3, runs                        # each run holds a whole DSP memory: free them
            gc.collect()

        if "guard" in steps:
            print("\nstep 3g: the frame-time guard")
            results["3g_guard"] = step_guard(warm(), sound, machines, a.blocks)
            show(results["3g_guard"])
            gc.collect()

        if "idle" in steps:
            print("\nstep 3i: our fixed cost a block with nothing sounding (2026-12-09)")
            results["3i_idle"] = step_idle(warm(), sound, machines)
            show(results["3i_idle"])
            gc.collect()
        if "cost" in steps:
            print("\nstep 3c: each machine's cost, one voice (v0.33)")
            results["3c_cost"] = step_cost(warm(), sound, machines)
            show(results["3c_cost"])
            gc.collect()
        if "smpcost" in steps:
            print("\nstep 3s: the sample machines' cost held (v0.86 LEAN)")
            results["3s_smpcost"] = step_smpcost(warm(), sound, machines)
            show(results["3s_smpcost"])
            gc.collect()
        if "garbage" in steps:
            print("\nstep 3g: voice state and scratch full of garbage (v0.33)")
            results["3g_garbage"] = step_garbage(warm(), sound, machines)
            show(results["3g_garbage"])
            gc.collect()
        if "slotedge" in steps:
            print("\nstep 3e: every machine-page slot at its edge words, as MIDI CCs can leave them (v0.99, Q-D-17)")
            results["3e_slotedge"] = step_slotedge(warm(), sound, machines)
            show(results["3e_slotedge"])
            gc.collect()
        if "wipe" in steps:
            print("\nstep 3w: the output guard's wipe, a poisoned P-I voice (v0.34)")
            results["3w_wipe"] = step_wipe(warm(), sound, machines)
            show(results["3w_wipe"])
            gc.collect()
        if "chords" in steps:
            print("\nstep 3k: four-note chords on each Monomachine machine, the memory clock (v0.36); "
                  "and on the sample machines ONESHOT, WERP, SLICE (v0.38)")
            results["3k_chords"] = step_chords(warm(), sound, machines, cold=init)
            show(results["3k_chords"])
            gc.collect()
        if "notestart" in steps:
            print("\nstep 3n: each Monomachine machine's (PLAITS': each engine's) note-start block against its "
                  "steady blocks, the memory clock (2026-11-09)")
            results["3n_notestart"] = step_notestart(warm(), sound, machines)
            show(results["3n_notestart"])
            gc.collect()
        if "poly16" in steps:
            print("\nstep 3p: sixteen PLAITS voices at once on each engine, the memory clock (2026-11-10)")
            results["3p_poly16"] = step_poly16(warm(), sound, machines)
            show(results["3p_poly16"])
            gc.collect()
        if "rests" in steps:
            print("\nstep 3q: a Monomachine voice after its note-off and the amp's release rests (2026-11-09)")
            results["3q_rests"] = step_rests(warm(), sound, machines)
            show(results["3q_rests"])
            gc.collect()
        if "rotate" in steps:
            print("\nstep 3r: one Monomachine track's notes rotating over four voices, LEN finite and INF, "
                  "on the memory clock (2026-11-09)")
            results["3r_rotate"] = step_rotate(warm(), sound, machines)
            show(results["3r_rotate"])
            gc.collect()
        if "mainsrc" in steps:
            print("\nstep (probe): the main mix as the recorder sees it")
            results["probe_mainsrc"] = step_mainsrc(warm(), sound, machines, a.blocks)
            show(results["probe_mainsrc"])
        if "stress" in steps:
            print("\nstep 3s: the stress test (the clock made to move)")
            results["3s_stress"] = step_stress(warm(), sound, machines)
            show(results["3s_stress"])
            gc.collect()

        if "tunewords" in steps:
            print("\nstep 3t: which frame word retunes a stock note (Q-D-5)")
            results["3t_tunewords"] = step_tunewords(warm(), sound, machines)
            print(json.dumps(results["3t_tunewords"]["numbers"])[:2000])

        if "costsweep" in steps:
            print("\nstep 3w: each machine's cost over knob settings (December plan, week 1)")
            results["3w_costsweep"] = step_costsweep(warm(), sound, machines)
            show(results["3w_costsweep"])

        if "lateguard" in steps:
            print("\nstep 3d: a late block does not raise the guard's limit (audit F30)")
            results["3d_lateguard"] = step_lateguard(dk, snap, m2mach, stock, sound, machines)
            print(json.dumps(results["3d_lateguard"]["numbers"]))
            show(results["3d_lateguard"])
            gc.collect()

        if "lockout" in steps:
            print("\nstep 3l: a changed machine is not locked out by ringing samples (audit F29)")
            results["3l_lockout"] = step_lockout(dk, snap, m2mach, stock, sound, machines)
            print(json.dumps(results["3l_lockout"]["numbers"]))
            show(results["3l_lockout"])
            gc.collect()

        if "scenes" in steps:
            print("\nstep 3g: the guard's scenes: a heavy machine, a load while playing, wrapping loops (audit F31, F33, F34)")
            results["3g_scenes"] = step_scenes(dk, stock, sound, machines)
            print(json.dumps(results["3g_scenes"]["numbers"]))
            show(results["3g_scenes"])
            gc.collect()

        if "park" in steps:
            print("\nstep 3k: a silent stock voice is parked until its next trigger (audit F48, trial AB)")
            results["3k_park"] = (step_park(warm(), sound, machines) if switches.on("DN2_PARK") else
                                  {"ok": True, "checks": {"DN2_PARK is off: the image has no park.asm": "park" not in dsp._code()}, "numbers": {}})
            print(json.dumps(results["3k_park"]["numbers"]))
            show(results["3k_park"])
            gc.collect()

        if "pageslip" in steps:
            print("\nstep 4p: a skipped block flips the output page too (audit F28)")
            results["4p_pageslip"] = step_pageslip(snap, m2mach, m5, stock_img)
            show(results["4p_pageslip"])

        if "mtune" in steps:
            print("\nstep 3m: our synth machines follow MASTER TUNE (Q-D-5)")
            results["3m_mtune"] = step_mtune(warm(), sound, machines)
            show(results["3m_mtune"])

        if "persist" in steps:
            print("\nstep 3p: nothing the guard does under load outlasts it (Senpai, v0.94)")
            size = [int(x) for x in os.environ.get("DNFW_PERSIST_SIZE", "").split(",") if x]   # a short diagnostic run
            results["3p_persist"] = step_persist(warm(), sound, machines, *size)
            show(results["3p_persist"])
            gc.collect()

        if "slicestatic" in steps:
            print("\nstep 3ss: SAMP onto an empty slot at a note (dreamsaremaps, v0.42)")
            sss = step_slicestatic(warm(), sound, machines, a.blocks)
            results["3ss_slicestatic"] = {k: v for k, v in sss.items() if k != "runs"}
            show(sss)
            print("     peaks:", sss["numbers"]["peaks"])
            del sss
            gc.collect()

        if "smplamp" in steps:
            print("\nstep 3b2: the dt2 lamp in and out")
            from dnfw.sampler import dt2lamp as _dt2
            if not (LD.ENABLED and _dt2.on()):
                results["3b2_smplamp"] = {"ok": False, "checks": {"the sample engines are the dt2 lamp's in this build": False}}
            else:
                m5_out = Image(dk, LD.preloaded(stock_m5_stream, unpatched=(_dt2.UNIT,)))
                results["3b2_smplamp"] = step_smplamp(warm(), init_on(snap, m2mach, m5_out, warm=True), sound, machines, a.blocks)
                del m5_out
            show(results["3b2_smplamp"])
            gc.collect()

        if "smp" in steps:
            print("\nstep 3b: the sample machines")
            s3b = step_smp(warm(), sound, machines, a.blocks)   # v0.26: PERC beside them needs its tables whole (as 0.7 s after power-on)
            results["3b_smp"] = {k: v for k, v in s3b.items() if k != "runs"}
            show(s3b)
            mr = s3b["runs"]["mixed"]
            if mr["ok"]:
                for t, what in ((0, "SNARE reversed"), (1, "GRID on BEAT"), (4, "HAT looping")):
                    wav(f"smp_{t}.wav", smp_series(mr, t), a.seconds, wavs,
                        f"the sample machines, mixed run, track {t}: {what}")
            del s3b, mr
            gc.collect()

        if "link" in steps:
            print("\nstep 3c: the sample link")
            results["3c_link"] = {k: v for k, v in step_link(snap, m2mach, m5, stock_img, sound, machines,
                                                             a.blocks).items() if k != "runs"}
            gc.collect()
            show(results["3c_link"])

        if "rec" in steps:
            print("\nstep 3d: the recorder")
            results["3d_rec"] = step_rec(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3d_rec"])

        if "flexlevel" in steps:
            print("\nstep 3f: a FLEX take's level (v0.50)")
            results["3f_flexlevel"] = step_flexlevel(init, sound, machines)
            gc.collect()
            show(results["3f_flexlevel"])
            show_flexlevel(results["3f_flexlevel"])

        if "mainmark" in steps:
            print("\nstep 3g: FLEX takes of MAIN and IN marked and made up on playback (v0.66)")
            results["3g_mainmark"] = step_mainmark(init, sound, machines)
            gc.collect()
            show(results["3g_mainmark"])

        if "mainrec" in steps:
            print("\nstep 3m: MAIN recorded, previewed and played, in the instrument's order (v0.38)")
            results["3m_mainrec"] = step_mainrec(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3m_mainrec"])

        if "recwhole" in steps:
            print("\nstep 3r: whole takes, the ColdFire's link at work while they record (v0.39)")
            results["3r_recwhole"] = step_recwhole(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3r_recwhole"])

        if "reserve" in steps:
            print("\nstep 3q: the sample voices' reserve against PERC's time (v0.91)")
            results["3q_reserve"] = step_reserve(warm, sound, machines)
            gc.collect()
            show(results["3q_reserve"])

        if "pvmix" in steps:
            print("\nstep 3f: the recorder's preview (after the engine's mix)")
            results["3f_pvmix"] = step_pvmix(snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3f_pvmix"])

        if "dacover" in steps:
            print("\nstep 3f2: the analog outputs at and over full scale, stock and build (2026-11-20)")
            dco_step = importlib.import_module("sharc_dacover_step")
            results["3f2_dacover"] = dco_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3f2_dacover"])

        if "cueout" in steps:
            print("\nstep 3f4: the cue output: OUT = HP MIX blends the analog outputs, stock's when idle (2026-12-21)")
            cuo_step = importlib.import_module("sharc_cueout_step")
            results["3f4_cueout"] = cuo_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3f4_cueout"])

        if "levels" in steps:
            print("\nstep 3f3: the mixer meters' peaks and clip bits against the outputs (2026-11-20)")
            lv_step = importlib.import_module("sharc_levels_step")
            results["3f3_levels"] = lv_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["3f3_levels"])

        if "clipinner" in steps:
            print("\nstep 3f4: a voice's own clips and limiters to the ColdFire (2026-11-20, clip-inner)")
            ci_step = importlib.import_module("sharc_clipinner_step")
            results["3f4_clipinner"] = ci_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3f4_clipinner"])

        if "fdn8" in steps:
            print("\nstep 3g: FDN8 in the stock reverb's slot")
            fdn8_step = importlib.import_module("sharc_fdn8_step")
            results["3g_fdn8"] = fdn8_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3g_fdn8"])

        if "xdly" in steps:
            print("\nstep 3h: XDLY in the stock delay's slot")
            xdly_step = importlib.import_module("sharc_xdly_step")
            results["3h_xdly"] = xdly_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3h_xdly"])

        if "jsend" in steps:
            print("\nstep 3h2: JUNO in the stock chorus's slot (the chorus send's TYPE)")
            jsend_step = importlib.import_module("sharc_jsend_step")
            results["3h2_jsend"] = jsend_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img)
            gc.collect()
            show(results["3h2_jsend"])

        if "inserts" in steps:
            print("\nstep 3i: the per-track inserts")
            ins_step = importlib.import_module("sharc_inserts_step")
            results["3i_inserts"] = ins_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3i_inserts"])

        if "insall" in steps:
            print("\nstep 3i2: every mono insert type alone, at defaults and at an extreme")
            insall_step = importlib.import_module("sharc_insall_step")
            results["3i2_insall"] = insall_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3i2_insall"])

        if "a2f" in steps and importlib.import_module("dnfw.engines.analog2.filters.design").BUILT_MODELS:
            print("\nstep 3k: the A2 filter machines (filter types 7..11)")
            a2f_step = importlib.import_module("sharc_a2f_step")
            results["3k_a2f"] = a2f_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3k_a2f"])

        if "inspost" in steps:
            print("\nstep 3j: the stereo inserts after the pan (CHOR, WIDE)")
            post_step = importlib.import_module("sharc_inspost_step")
            results["3j_inspost"] = post_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3j_inspost"])
        if "insbus" in steps:
            print("\n-- step 3k: the bus inserts (FDN8, XDLY per track, after the routing) --")
            bus_step = importlib.import_module("sharc_insbus_step")
            results["3k_insbus"] = bus_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            show(results["3k_insbus"])
        if "insstop" in steps:                     # (2026-12-14: stock's stop-all on the bus inserts)
            print("\n-- step 3k5: a double STOP's stop-all on the bus inserts, from ins.c's packets (as stock's send FX) --")
            stop_step = importlib.import_module("sharc_insstop_step")
            results["3k5_insstop"] = stop_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3k5_insstop"])
        if "pitrack" in steps:                     # (2026-11-14: a P-I voice handed to another track)
            print("\n-- step 3p: a P-I voice handed to another track starts its delay lines from silence --")
            pit_step = importlib.import_module("sharc_pitrack_step")
            results["3p_pitrack"] = pit_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            show(results["3p_pitrack"])
        if "mainmix" in steps:
            print("\n-- step 3k3: where the main mix is made, against the tracks' bus blocks --")
            mm_step = importlib.import_module("sharc_mainmix_step")
            results["3k3_mainmix"] = mm_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            show(results["3k3_mainmix"])
        if "insorder" in steps:
            print("\n-- step 3k4: the two insert slots' order, every kind of pair (2026-11-11) --")
            io_step = importlib.import_module("sharc_insorder_step")
            results["3k4_insorder"] = io_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["3k4_insorder"])
        if "insdl" in steps:
            print("\n-- step 3k2: the insert guard's deadline on a moving clock (2026-11-11) --")
            dl_step = importlib.import_module("sharc_insdl_step")
            results["3k2_insdl"] = dl_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            show(results["3k2_insdl"])

        if "tdm" in steps:
            print("\nstep 3e: the fast link (TDM)")
            results["3e_tdm"] = step_tdm(init, sound, machines, a.blocks)
            gc.collect()
            show(results["3e_tdm"])

        if "twin" in steps:
            print("\nstep 4t: the twin table, copied by entry_mark.asm (2026-11-10)")
            results["4t_twin"] = step_twin(snap, m2mach, m5, stock_img)
            show(results["4t_twin"])

        if "stock" in steps:
            print("\nstep 4: types 0-4 unchanged")
            results["4_stock"] = step_stock(snap, m2mach, m5, stock_img, sound, machines,
                                            max(3, a.blocks // 2))
            show(results["4_stock"])
            print("\nstep 4b: stock filter types 0-5 unchanged")
            results["4b_filters"] = step_filters_stock(snap, m2mach, m5, stock_img, sound, machines,
                                                       max(3, a.blocks // 2))
            show(results["4b_filters"])

        if "stockout" in steps:
            print("\nstep 4o: stock's OUTPUT bit-identical (main, tracks, FX returns, TDM, records; 2026-11-12)")
            so_step = importlib.import_module("sharc_stockout_step")
            results["4o_stockout"] = so_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["4o_stockout"])

        for part in sorted(x for x in steps if x.split("-")[0] == "rift"):   # 2.0: RIFT's genies through the RIFT walk
            # (in the gate since 2026-12-18; since 2026-12-19 in its parts, each in a process of its own; "rift" runs it whole)
            print(f"\nstep {part}: RIFT's genies through the RIFT walk, bit for bit to their run mode; the guard")
            rf_step = importlib.import_module("sharc_rift_step")
            results[part] = rf_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines, None if part == "rift" else part)
            gc.collect()
            show(results[part])

        for part in sorted(x for x in steps if x.startswith("scratch-")):
            print(f"\nstep {part}: the render scratch holds nothing from one voice to the next (2026-12-19)")
            results[part] = importlib.import_module("sharc_scratch_step").run(sys.modules[__name__], snap, m2mach, m5, sound, machines, part)
            gc.collect()
            show(results[part])

        if "cuemain" in steps:
            print("\nstep 4c: the cue's BRIGHT words take the track off the DSP's main bus (2026-12-04)")
            cm_step = importlib.import_module("sharc_cuemain_step")
            results["4c_cuemain"] = cm_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["4c_cuemain"])

        if "trkbuf" in steps:
            print("\nstep 4k: every voice slot's buffer reaches its TRK bucket after trackbuf.asm (2026-11-15)")
            tk_step = importlib.import_module("sharc_trkbuf_step")
            results["4k_trkbuf"] = tk_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["4k_trkbuf"])

        for part in ("ghost-z", "ghost-d", "ghost-h"):   # 2026-11-20: the ghost audit (sharc_ghost_step, sharc:ghost)
            if part in steps:
                print(f"\nstep 4g ({part}): ghost delays: stale memory, a long idle after hits, the DSP write watch")
                gh_step = importlib.import_module("sharc_ghost_step")
                results[f"4g_{part}"] = gh_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines,
                                                    part=part)
                gc.collect()
                show(results[f"4g_{part}"])

        if "partstale" in steps:
            print("\nstep 4p: PLAITS PART on stale delay buffers: no wipe, bit-identical to zeroed (2026-12-08, plaitsfix)")
            ps_step = importlib.import_module("sharc_part_stale_step")
            results["4p_partstale"] = ps_step.run(sys.modules[__name__], snap, m2mach, m5, sound, machines)
            gc.collect()
            show(results["4p_partstale"])

        if "sendfx" in steps:
            print("\nstep 4s: real voices through the three send FX, stock's and ours (2026-11-14)")
            sf_step = importlib.import_module("sharc_sendfx_step")
            results["4s_sendfx"] = sf_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["4s_sendfx"])

        if "boost" in steps:
            print("\nstep 4sb: the send reverb's BOOST (H), 0 .. +12 dB on STOCK, FDN8 and LONG (2026-12-23)")
            bo_step = importlib.import_module("sharc_boost_step")
            results["4sb_boost"] = bo_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["4sb_boost"])

        if "tableready" in steps:
            print("\nstep 4t: the tables' READY with this build's checksum (cases a, b, c; 2026-11-12)")
            tr_step = importlib.import_module("sharc_table_ready")
            results["4t_tableready"] = tr_step.run(sys.modules[__name__], snap, m2mach, m5, stock_img, sound, machines)
            gc.collect()
            show(results["4t_tableready"])

        if "shft" in steps:
            print("\nstep 7: SHFT")
            results["7_shft"] = step_shft(warm(), sound, machines, a.blocks)     # (track 0 is PERC)
            show(results["7_shft"])

        if "gran" in steps:
            print("\nstep 7b: GRAN")
            results["7b_gran"] = step_gran(warm(), sound, machines)             # (track 0 is PERC)
            show(results["7b_gran"])

        if "para" in steps:
            print("\nstep 8p: PARA, ANALOG 2 and JUNO (2026-11-15)")
            results["8p_para"] = step_para(warm(), sound, machines)
            show(results["8p_para"])

        if "drum" in steps:
            print("\nstep 8d: DRUM across its range (2026-11-20, scripts/sharc_drum_step.py)")
            dr_step = importlib.import_module("sharc_drum_step")
            results["8d_drum"] = dr_step.step(sys.modules[__name__], warm(), sound, machines)
            gc.collect()
            show(results["8d_drum"])
        for part, cases in (drum_parts() if any(x.startswith("drum-") for x in steps) else {}).items():
            if part in steps:   # 2026-12-04: its parts, each in a process of its own in the gate
                print(f"\nstep 8d ({part}): DRUM, runs {', '.join(cases)}", flush=True)
                dr_step = importlib.import_module("sharc_drum_step")
                results[f"8d_{part}"] = dr_step.step(sys.modules[__name__], warm(), sound, machines, cases=frozenset(cases))
                gc.collect()
                show(results[f"8d_{part}"])

        if "heldnote" in steps:
            print("\nstep 8h: a held note turned down plays on, a finished one rests (2026-12-19, scripts/sharc_heldnote_step.py)",
                  flush=True)
            results["8h_heldnote"] = importlib.import_module("sharc_heldnote_step").step(sys.modules[__name__], warm(), sound, machines)
            gc.collect()
            show(results["8h_heldnote"])

        if "parains" in steps:
            print("\nstep 8p: a PARA chord's level into the inserts, -3 dB a doubling in and back out (2026-12-22, "
                  "scripts/sharc_parains_step.py)", flush=True)
            results["8p_parains"] = importlib.import_module("sharc_parains_step").step(sys.modules[__name__], warm(), sound, machines)
            gc.collect()
            show(results["8p_parains"])

        if "mnm" in steps:
            print("\nstep 8: the Monomachine machines (v0.26)")
            results["8_mnm"] = step_mnm(warm(), sound, machines, a.blocks)
            show(results["8_mnm"])
        for part, units in mnm_parts().items():   # 2026-11-16: its parts, each in a process of its own in the gate
            if part in steps:
                print(f"\nstep 8 ({part}): the Monomachine machines, units {', '.join(units)}", flush=True)
                results[f"8_{part}"] = step_mnm(warm(), sound, machines, a.blocks, units=frozenset(units))
                show(results[f"8_{part}"])
                gc.collect()

        frames = load_frames(a)
        if frames and "frame" in steps:
            print("\nstep 5: the caller's frame(s)")
            sep = f"_{a.tag}_" if a.tag else "_"
            s5 = step_frame(init, frames, a.blocks)
            results["5_frame"] = {k: v for k, v in s5.items() if k != "run"}
            show(s5)
            run = s5["run"]
            if run["ok"] and s5["numbers"]["type5_tracks"]:
                t = s5["numbers"]["type5_tracks"][0]
                wav(f"m5_frame{sep}perc.wav", perc_series(run, t), a.seconds, wavs,
                    f"the caller's frame: track {t}'s buffer as PERC left it")
                wav(f"m5_frame{sep}amp_out.wav", run["amp_out"], a.seconds, wavs,
                    "the caller's frame: track 0 at the amp's output")

    ok = bool(results) and all(r.get("ok") for r in results.values())
    report["steps"] = results
    report["wavs"] = wavs
    report["wall_s"] = round(time.perf_counter() - t_start)
    report["result"] = "PASS" if ok else "FAIL"
    (OUT / (f"m5_report_{a.tag}.json" if a.tag else "m5_report.json")).write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print("\nWAVs:")
    for w in wavs:
        print(f"  {w['file']}  {w['seconds']} s, peak {w['peak']:.4g} -- {w['what']}")
    print(f"\n  {report['result']}  ({report['wall_s']} s; report: out/waverider/m5_report.json)")
    return 0 if ok else 1


def show(step):
    for k, v in step.get("checks", {}).items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}")


# -- step 2 -------------------------------------------------------------------------------------------

def step_map(dk, snap, m2mach, m5: Image, stock: bytes, init, sound, machines) -> dict:
    rec0 = V.track_record(0)

    def unpack(runner, frame, hooks=None):
        r = m4.unpack_call(runner, frame)
        fx.run(r, 2_000_000, fixups(hooks), stop_at=[0x1C3044])
        return r

    got = {}
    window = None
    for t, idx, val in ((0, WAV1, 0x7812), (0, TBL1, 0x0100), (1, WAV1, 0x1234), (3, TBL1, 0x0100),
                        (15, WAV1, 0x4321)):
        f = base_frame(sound, machines, others={t: 5} if t else None,
                       overrides=None if t else {idx: val})
        if t:
            f.param(t, idx, val)
        r = unpack(init, f.to_bytes())
        got[f"track {t} param {idx} = {val:#06x} -> frame copy +{FR.slot_offset(t, idx)}"] = (
            frame_word(r.state, FR.slot_offset(t, idx)), val)
        if t == 0:
            w = [m2.word(r.state, rec0 + 4 * k) for k in range(0x9C // 4 + 1)]
            window = w if window is None else window
            got[f"track 0 param {idx} = {val:#06x}: record machine window unchanged"] = (w == window, True)
    notes = {}
    for note in (0x3C00, 0x4800, 0x3C80):
        r = unpack(init, base_frame(sound, machines, note=note).to_bytes())
        notes[hex(note)] = V.bits_f32(m2.word(r.state, NOTE_CELL) or 0)
    clamp = []
    r = unpack(init, base_frame(sound, machines).to_bytes(),
               {CLAMP_MIN: lambda rr: clamp.append((m2.word_reg(rr, "R2"), m2.word_reg(rr, "R0")))})
    type_m5 = m2.word(r.state, rec0 + V.TRACK_MACHINE)
    # field 84 + 2t is what the clamp sees: set it to 3 for track 0, and read R2 there
    f = base_frame(sound, machines)
    f.header(84, 0, 3)
    seen = []
    unpack(init, f.to_bytes(), {CLAMP_MIN: lambda rr: seen.append(m2.word_reg(rr, "R2"))})
    # control: the same frame on an image without the lookup patch
    nolook = bytearray(m5.stream)
    bootstream.write_span(nolook, dsp.dm_to_load(dsp.LOOKUP16_DM + 20), struct.pack("<I", 0))
    ctl = init_on(snap, m2mach, Image(dk, bytes(nolook)))
    type_ctl = m2.word(unpack(ctl, base_frame(sound, machines).to_bytes()).state, rec0 + V.TRACK_MACHINE)
    # our spans, as the runner's memory holds them after init
    spans = {}
    from dnfw.waverider import loader as LD
    poked = {LD.S["BOOT"]} if LD.ENABLED else set()    # (init_on's own BOOT_BAD: the loader held off, not the DSP's write)
    for what, at, payload in dsp.spans() + dsp.l2_spans():
        dm = at - dsp.LOAD_ALIAS if at >= dsp.LOAD_ALIAS else at
        words = [m2.word(init.state, dm + 4 * k) for k in range(len(payload) // 4)]
        want = [struct.unpack_from("<I", payload, 4 * k)[0] for k in range(len(payload) // 4)]
        spans[what] = sum(1 for k, (x, y) in enumerate(zip(words, want)) if x != y and dm + 4 * k not in poked)
    clamp_imm = bootstream.read_span(m5.stream, dsp.sw_to_load(0x1C294A), 4).hex()
    # (2.0, the md lamp) type 5 is the MACHINEDRUM lamp's: the image's lookup sends it to stock's MIDI machine (silent)
    # until the loader's patch of type 5's lookup word, made when MD-R is LIVE (loader.patches; the loader and link16
    # steps check that one); without the md lamp it is the built-in Machinedrum's, reaching the record as 5
    from dnfw.waverider import mdgenie as MG
    type5_want, type5_why = ((dsp.MIDI_ENGINE_SLOT, f"as {dsp.MIDI_ENGINE_SLOT} (MIDI, silent: the md lamp not loaded)")
                             if MG.ENABLED and MG.TYPE == 5 else (5, "as 5"))
    checks = {
        "WAV1 and TBL1 are in the unpack's frame copy at 0x25c48c + 220/222 + 146t, verbatim; "
        "a type-5 record's machine window does not carry them": all(v == w for v, w in got.values()),
        "the trig note lands in the note cell as float semitones (60, 72, 60.5)":
            notes == {"0x3c00": 60.0, "0x4800": 72.0, "0x3c80": 60.5},
        f"a type-5 frame reaches record +0x1b4 {type5_why}, with the stock clamp": type_m5 == type5_want,
        "the stock clamp min(R2, 4) reads frame field 84 + 2t, not the machine type (3 in -> R2 = 3)":
            bool(seen) and seen[0] == 3 and bool(clamp) and clamp[0] == (0, 4),
        "control: without the lookup patch, type 5 is squashed to 0 (FM Tone)": type_ctl == 0,
        "every span we add reads back, after init, as the image put it": all(v == 0 for v in spans.values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"fields": {k: {"got": v, "want": w} for k, (v, w) in got.items()},
                        "note_cell": notes, "clamp_R2_R0_track0_init_frame": clamp[:1],
                        "clamp_R2_with_field84_3": seen[:1], "type_with_lookup": type_m5,
                        "type_without_lookup": type_ctl, "span_word_mismatches": spans,
                        "clamp_parcel_at_0x1c294a": clamp_imm}}


# -- step 3: PERC (docs/design/machines/perc.md) -------------------------------------------------------------------

PERC_TYPE_SLOT = PM.TYPE_REC[1]         # DRIF: TYPE
RETRIG = 4                              # the retrigger run's second note
FX_ON = (0.8, 0.6, 0.5, 0.9, 0.3, 0.4, 0.7)   # AMD AMF EQF EQG FLTF FLTW FLTQ, every effect on
LEAVE = (3, 5)                          # the leave run: FM Tone in the frames of blocks 3-4 (the
                                        # record follows a block later: PERC again from block 6)
TYPE_SWITCH = 3                         # the type-switch run turns TYPE at this block, no new note


def perc_type_word(k: int) -> int:
    """the frame word that selects machine K (as dnfw.perc.live.Harness sets it)"""
    knob = (k * 128 + 127) // PM.N
    while (knob * PM.N) >> 7 != k:
        knob -= 1
    return knob << 8


def perc_words(k: int, params=None, fx=None) -> dict:
    """frame slot -> word for machine K with PARAMS (eight 0..1, default the owner's) and
    the track effects FX (seven 0..1, default all off)"""
    params = PL.defaults(PM.NAMES[k]) if params is None else params
    out = {PERC_TYPE_SLOT: perc_type_word(k)}
    for (_rid, slot, lo, top), x in zip(PM.PARAMS + PM.FX_PARAMS, list(params) + list(fx or PL.FX_OFF)):
        out[slot] = PL.word_of(x, top, lo)
    return out


def perc_series(run, t) -> list[float]:
    return [x for blk in run["perc"] if t in blk for x in blk[t]["out"]]


def perc_exact(run) -> tuple[int, int, int]:
    """(type-5 voice-blocks checked, output words differing, state words differing)"""
    n = o = st = 0
    for blk in run["perc"]:
        for v in blk.values():
            n += 1
            o += v["out_mismatches"]
            st += v["state_mismatches"]
    return n, o, st


def step_perc(init, sound, machines, blocks, cold=None) -> dict:
    def frames(k, note=0x3C00, trig=(1,), params=None, others=None, other_words=None):
        def fb(b):
            f = base_frame(sound, machines, overrides=perc_words(k, params), note=note, trigger=b in trig,
                           others=others, trigger_others=True)
            for t, words in (other_words or {}).items():
                for slot, w in words.items():
                    f.param(t, slot, w)
            return f.to_bytes()
        return fb

    # the 25 Machinedrum machines (v0.17), eight tracks at a time (track t of group g plays
    # machine 8 g + t, all triggered on block 1): four runs, up to eight PERC slots busy
    runs = {}
    groups_n = (PM.N + 7) // 8
    for g in range(groups_n):
        t0 = time.perf_counter()
        n_g = min(8, PM.N - 8 * g)
        runs[f"g{g}"] = run_blocks(init, frames(8 * g, others={t: 5 for t in range(1, n_g)},
                                               other_words={t: perc_words(8 * g + t) for t in range(1, n_g)}),
                                   blocks)
        print(f"    machines {8 * g}-{8 * g + n_g - 1}: {round(time.perf_counter() - t0)} s", flush=True)
    rs = PM.NAMES.index("TRX-RS")
    sd = PM.NAMES.index("TRX-SD")
    hh = PM.NAMES.index("EFM-HH")
    runs["note60"] = run_blocks(init, frames(rs), blocks)
    runs["single_sd"] = run_blocks(init, frames(sd), blocks)
    runs["note72"] = run_blocks(init, frames(rs, note=0x4800), blocks)
    # v0.17: the Machinedrum's sine, which the DSP fills itself 1,024 words a block
    runs["sine"] = run_blocks(cold or init, frames(0, trig=()), MDK.Z_N // MDK.Z_PER_BLOCK + 1)
    runs["retrig"] = run_blocks(init, frames(sd, trig=(1, RETRIG)), blocks)
    runs["silent"] = run_blocks(init, frames(0, trig=()), blocks)
    # TYPE turned mid-note: the voice keeps the machine its note latched
    # (only TYPE moves: the parameters stay TRX-BD's, which the voice goes on reading)
    runs["type_switch"] = run_blocks(init, lambda b: base_frame(
        sound, machines, overrides={**perc_words(0), PERC_TYPE_SLOT: perc_type_word(0 if b < TYPE_SWITCH else hh)},
        trigger=b == 1).to_bytes(), blocks)
    # every parameter at its top, and at its bottom, on an FM machine and a TRX one
    # v0.12: the track effects, every one on (AM, EQ boost, high and low pass, resonance)
    runs["fx"] = run_blocks(init, lambda b: base_frame(
        sound, machines, overrides=perc_words(sd, fx=FX_ON), trigger=b == 1).to_bytes(), blocks)
    # v0.12: the track leaves PERC while it rings and comes back with no new note: silent
    runs["leave"] = run_blocks(init, lambda b: base_frame(
        sound, machines, t0=0 if LEAVE[0] <= b < LEAVE[1] else 5, overrides=perc_words(sd),
        trigger=b == 1).to_bytes(), blocks)
    runs["tops"] = run_blocks(init, frames(PM.NAMES.index("EFM-CB"), params=[1.0] * 8), blocks)
    runs["bottoms"] = run_blocks(init, frames(PM.NAMES.index("TRX-CY"), params=[0.0] * 8), blocks)
    # v0.31: a Machinedrum voice rests once the chain's block has stayed silent
    # PP.MNM_QUIET_BLOCKS blocks (as the Monomachine's, v0.29), and its next note wakes it.
    # GND-SN with every control at its top never decays; the chain's silence is made right
    # after track 0's amp, as in step_mnm's rest run. The control: the same without it.
    # 2026-12-19 (the rest rule, docs/design/dsp-load/rest-rule.md): a silent track alone no longer rests a voice: its
    # note must be over, so the note is let go at REST_OFF with REL 0 (stock's own envelope closes). A second
    # control, the same silence with the note held: the voice must render on
    rest_at = REST_OFF + REST_CLOSE + PP.MNM_QUIET_BLOCKS + 4
    sn = PM.NAMES.index("GND-SN")
    hushed = {"on": True}

    def hush(r):
        if hushed["on"] and len(r_seen) < rest_at - 1:
            buf = m2.word(r.state, PP.BUFFERS) or 0
            for k in range(BLOCK):
                m2.poke(r.state, buf + 4 * k, 0)
    r_seen = []
    sn_frame = frames(sn, trig=(1, rest_at), params=[1.0] * 8)
    runs["rest"] = _slim(run_blocks(init, lambda b: let_go(sn_frame(b), b), rest_at + 3,
                                    extra_hooks={dsp.SMP_SW: lambda r: r_seen.append(1), AMP_RETURN: hush}))
    r_seen.clear()
    runs["rest_held"] = _slim(run_blocks(init, lambda b: let_go(sn_frame(b), b, off=False), rest_at,
                                         extra_hooks={dsp.SMP_SW: lambda r: r_seen.append(1), AMP_RETURN: hush}))
    hushed["on"] = False
    runs["rest_ctl"] = _slim(run_blocks(init, frames(sn, trig=(1,), params=[1.0] * 8), rest_at + 3))
    ok_runs = all(r["ok"] for r in runs.values())
    exact = {k: perc_exact(r) for k, r in runs.items() if r["ok"]}
    peaks = {PM.NAMES[k]: V.peak(perc_series(runs[f"g{k // 8}"], k % 8)) if runs[f"g{k // 8}"]["ok"] else None
             for k in range(PM.N)}
    m0 = runs["g0"]
    zc60 = zero_crossings(perc_series(runs["note60"], 0)) if runs["note60"]["ok"] else 0
    zc72 = zero_crossings(perc_series(runs["note72"], 0)) if runs["note72"]["ok"] else 0
    groups = [sorted({t for blk in runs[f"g{g}"]["perc"] for t in blk}) if runs[f"g{g}"]["ok"] else []
              for g in range(groups_n)]
    sine_ok = False
    if runs["sine"]["ok"]:
        st = runs["sine"]["state"].state
        L = PL.layout()
        got = [round(V.bits_f32(m2.word(st, L.md.T["sine"] + 4 * k) or 0) * 2 ** 23) for k in range(MDK.SINE_N)]
        sine_ok = got == MDK.md_sine_words()
        # and the packed tables, unpacked into their floats (unpack_fill), word for word
        from dnfw.md import bench as MDB
        want = MDB.table_mem(L.md)
        lo, hi = L.md.tables, L.md.tables + 4 * MDK.Z_N      # (v0.26: what ships is elsewhere)
        tables_ok = all((m2.word(st, a) or 0) == want.get(a, 0) for a in range(lo, hi, 4))
        # 2026-11-14: and the tables_in_l2 copies the fill's last block makes (P-I's strike table and curve)
        tables_ok = tables_ok and all((m2.word(st, a) or 0) == want.get(a, 0)
                                      for lo2, hi2 in MDK.l2_copy_spans(L.md) for a in range(lo2, hi2, 4))
        sine_ok = sine_ok and tables_ok
    runs["sine"].pop("state", None)
    sw = runs["type_switch"]
    sw_state = [blk[0]["out"] for blk in sw["perc"] if 0 in blk] if sw["ok"] else []
    base = perc_series(runs["g0"], 0)
    sw_series = perc_series(sw, 0)
    rt = perc_series(runs["retrig"], 0)
    one = perc_series(runs["single_sd"], 0)
    silent = perc_series(runs["silent"], 0)
    trig_bits = [x[0]["trig"] for x in m0["t5_inputs"] if 0 in x] if m0["ok"] else []
    fxs = perc_series(runs["fx"], 0)
    def rest_pk(name, b):
        r = runs[name]
        return V.peak(r["perc"][b][0]["out"]) if r["ok"] and b < len(r["perc"]) and 0 in r["perc"][b] else None
    rest_quiet = rest_pk("rest", rest_at - 2)
    rest_ctl = rest_pk("rest_ctl", rest_at - 2)
    rest_held = rest_pk("rest_held", rest_at - 2)
    rest_wake = max((rest_pk("rest", b) or 0.0) for b in (rest_at, rest_at + 1))
    lv = runs["leave"]
    back = [x for b, blk in enumerate(lv["perc"]) if b >= LEAVE[1] and 0 in blk for x in blk[0]["out"]] if lv["ok"] else []
    before = [x for b, blk in enumerate(lv["perc"]) if b < LEAVE[0] and 0 in blk for x in blk[0]["out"]] if lv["ok"] else []
    n = {"perc_exact_voice_blocks_out_state_mismatches": exact,
         "peaks_by_machine": peaks,
         "loop_entries_m0": m0.get("loop_entries"),
         "trig_bits_m0": trig_bits,
         "zero_crossings_TRX-RS_note60_note72": (zc60, zc72),
         "tracks_rendered_per_group": groups,
         "model_steps_per_block": {k: max((v["model_steps"] for blk in r["perc"] for v in blk.values()), default=0)
                                   for k, r in runs.items() if r["ok"]},
         "amp_out_peak_m0": V.peak(m0["amp_out"]) if m0["ok"] else None,
         "silent_peak": V.peak(silent) if silent else 0.0,
         "rest_quiet_control_wake": (rest_quiet, rest_ctl, rest_wake),
         "instructions_per_block_m0": round(m0.get("instructions", 0) / max(blocks, 1)),
         "wall_s": {k: r.get("wall_s") for k, r in runs.items()},
         "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}
    checks = {
        "every run returns every block": ok_runs,
        "PERC is entered by the image's own JUMP (the block counter's), once a block":
            m0.get("loop_entries") == blocks,
        "the trigger bit is seen on the trigger block only": trig_bits == [b == 1 for b in range(len(trig_bits))],
        "every type-5 track's buffer and state, every block of every run, are bit-exact to "
        "dnfw.perc.program run on the DSP's memory at PERC's entry":
            ok_runs and all(v[0] > 0 and v[1] == 0 and v[2] == 0 for k, v in exact.items() if k != "silent")
            and exact.get("silent", (0, 1, 1))[1:] == (0, 0),
        # (TRX-MA's shaker builds up over a second: 0.004 in its first 8 blocks, as the MD's)
        f"all {PM.N} Machinedrum machines sound at the Machinedrum's defaults (peak > 0.002 within {blocks} blocks)":
            all(v is not None and v > 0.002 for v in peaks.values()),
        "v0.17: the DSP's sine is the Machinedrum's own table, and its unpacked tables the firmware's, word for word, once filled": sine_ok,
        "nothing is non-finite or above 4.0 in any PERC buffer":
            ok_runs and all(math.isfinite(x) and abs(x) <= 4.0 for r in runs.values() for blk in r["perc"]
                            for v in blk.values() for x in v["out"]),
        "TRX-BD is heard at the amp's output (peak > 0.02)": bool(n["amp_out_peak_m0"]) and n["amp_out_peak_m0"] > 0.02,
        "v0.17: the note does not tune a Machinedrum machine (as on the Machinedrum): note 72 is note 60":
            zc72 == zc60 > 0,
        "up to eight PERC tracks at once are all rendered, in each group":
            groups == [list(range(min(8, PM.N - 8 * g))) for g in range(groups_n)],
        "TYPE turned mid-note leaves the note on its machine (track 0 identical to the untouched TRX-BD's)":
            bool(sw_series) and sw_series == base,
        "a second note restarts the voice (the retrigger run departs from the single note's at it)":
            bool(rt) and rt[:BLOCK * RETRIG] == one[:BLOCK * RETRIG] and rt[BLOCK * RETRIG:] != one[BLOCK * RETRIG:],
        "control: no trigger is silent (every PERC sample 0)": bool(silent) and all(x == 0.0 for x in silent),
        "v0.12: the track effects change the sound (every one on: the block differs from TRX-SD's own)":
            bool(fxs) and bool(one) and fxs != one and all(math.isfinite(x) for x in fxs),
        "v0.31: a Machinedrum voice whose sound has died away after the chain rests (renders nothing), "
        "its next note wakes it; the control, never hushed, still renders":
            rest_quiet == 0.0 and rest_ctl is not None and rest_ctl > 0.005 and rest_wake > 0.005,
        "2026-12-19: ... and under a held note the same silence does not rest it": rest_held is not None and rest_held > 0.005,
        "v0.12: a track that leaves PERC while it rings is silent when it comes back with no note":
            bool(before) and V.peak(before) > 0.005 and len(back) >= BLOCK * 2
            and all(x == 0.0 for x in back),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n, "runs": runs}


# -- step 3g: the frame-time guard (v0.27, dnfw.perc.guard) ---------------------------------------

def _after_emuclk(name: str) -> list[int]:
    """sw addresses of the instructions after each `R8 = EMUCLK;` in NAME.asm (its object's offsets)."""
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / f"{name}.asm").read_text().splitlines()]
    src = [c for c in src if c and not c.startswith(".") and not c.endswith(":")]
    offs = spec["instruction_offsets"]
    assert len(offs) == len(src), f"{name}: {len(offs)} offsets, {len(src)} instructions"
    base = int(spec["load_sw"], 0) if isinstance(spec["load_sw"], str) else spec["load_sw"]
    return [base + offs[k + 1] // 2 for k, c in enumerate(src) if c == "R8 = EMUCLK;"]


def voice_parts() -> tuple[str, ...]:
    """the objects of our voices whose `R8 = EMUCLK;` a moved clock must reach: perc.asm and smp.asm, and (2.0, the rift
    lamps) rift.asm, where the end mark (guard.end_mark: OURS_END) moved from smp.asm's tail (dnfw.rift.walk)"""
    from dnfw.waverider import loader as LD
    return ("perc", "smp", "rift") if LD.RIFT_UNITS else ("perc", "smp")


def _voice_clock_sites() -> set[int]:
    """the instructions after every `R8 = EMUCLK;` of our voices' code (voice_parts): the moved clock's sites"""
    return {a for name in voice_parts() for a in _after_emuclk(name)}


def _fade_ramp(last: float) -> list:
    """v0.91: perc.guard._fade's block from LAST (float32): a 32nd of it off each sample, the last 0
    (a last sample not finite or 2 or more in size: zeros)"""
    import numpy as _np
    x = _np.float32(last)
    if not _np.isfinite(x) or abs(x) >= 2.0:
        x = _np.float32(0.0)
    d = _np.float32(x * _np.float32(1.0 / 32.0))
    out = []
    for _ in range(32):
        x = _np.float32(x - d)
        out.append(float(x))
    return out


def _fade_in(block: list) -> list:
    """v0.94: perc.guard._fade_in's block (float32): sample j x (j + 1) / 32, the factor a running sum of 1/32"""
    import numpy as _np
    f, d, out = _np.float32(1.0 / 32.0), _np.float32(1.0 / 32.0), []
    for x in block:
        out.append(float(_np.float32(_np.float32(x) * f)))
        f = _np.float32(f + d)
    return out


def step_guard(init, sound, machines, blocks) -> dict:
    """Two PERC tracks (0: TRX-SD, 1: EFM-SD), both struck on block 1. The runner's EMUCLK does
    not move, so the guard plays every voice (control run: every block bit-exact, no skip). Then
    the clock is fed as if the frame were spent before track 1's voice from block FORCE on: its
    buffer is all zeros there, its voice state is what it was at PERC's entry (kept, not run),
    the skip counter counts those blocks, and track 0 is bit-exact throughout."""
    from dnfw.perc import guard as G
    from dnfw.perc import program as PPg
    FORCE = 3
    ALT, ALT_BLOCKS = {3, 5, 7}, 12             # v0.91: left out every other block: each a fade, the third a steal
    sd, efm = PM.NAMES.index("TRX-SD"), PM.NAMES.index("EFM-SD")
    at = _after_emuclk("perc")

    def fb(b):
        f = base_frame(sound, machines, overrides=perc_words(sd), trigger=b == 1, others={1: 5},
                       trigger_others=True)
        for slot, w in perc_words(efm).items():
            f.param(1, slot, w)
        return f.to_bytes()

    seen = {"entry": [], "exit": [], "block": [0]}

    def runs(force):
        seen["entry"].clear()
        seen["exit"].clear()
        blk = {"b": -1}

        def at_perc(r):
            blk["b"] += 1
            seen["entry"].append([m2.word(r.state, PERC_L.state + 128 + 4 * k) or 0 for k in range(PM.STATE_WORDS)])

        def at_smp(r):
            if len(seen["exit"]) < len(seen["entry"]):
                seen["exit"].append([m2.word(r.state, PERC_L.state + 128 + 4 * k) or 0 for k in range(PM.STATE_WORDS)])

        def feed(r):
            t = m2.word(r.state, PERC_L.C["t"]) or 0
            if force and t == 1 and (blk["b"] in force if isinstance(force, set) else blk["b"] >= FORCE):
                mark0 = m2.word(r.state, G.MARK0) or 0
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((mark0 + 0x10000000) & 0xFFFFFFFF)
        return run_blocks(init, fb, blocks if not isinstance(force, set) else ALT_BLOCKS,
                          extra_hooks={dsp.PERC_SW: at_perc, dsp.SMP_SW: at_smp, at[0]: feed})

    ctl = runs(False)
    ctl_skips = m2.word(ctl["state"].state, G.SKIPS) if ctl["ok"] else None
    ctl_exact = perc_exact(ctl) if ctl["ok"] else None
    fr = runs(True)
    skips = m2.word(fr["state"].state, G.SKIPS) if fr["ok"] else None
    t1 = [blk.get(1, {}).get("out", []) for blk in fr["perc"]] if fr["ok"] else []
    t0_bad = sum(blk[0]["out_mismatches"] + blk[0]["state_mismatches"] for blk in fr["perc"] if 0 in blk) if fr["ok"] else -1
    t1_early_bad = sum(blk[1]["out_mismatches"] + blk[1]["state_mismatches"]
                       for b, blk in enumerate(fr["perc"]) if b < FORCE and 1 in blk) if fr["ok"] else -1
    kept = fr["ok"] and all(seen["entry"][b] == seen["exit"][b] for b in range(FORCE, len(seen["exit"])))
    n = {"emuclk_reads": [hex(x) for x in at], "control_skips": ctl_skips, "control_exact": ctl_exact,
         "forced_skips": skips, "track1_peaks": [V.peak(o) if o else None for o in t1]}
    checks = {
        "the guard reads the clock twice a voice (before, after)": len(at) == 2,
        "control: with the clock still, no voice is skipped and every voice is bit-exact":
            ctl["ok"] and ctl_skips == 0 and ctl_exact[0] > 0 and ctl_exact[1:] == (0, 0),
        # v0.91: the first block left out fades from the voice's last sample to 0 (perc.guard._fade:
        # F9 = last x 1/32, then F8 -= F9 a sample, float32), every later one is silent
        "fed past the limit: track 1's first block left out fades from its last sample to 0, exactly":
            fr["ok"] and len(t1) == blocks and t1[FORCE] == _fade_ramp(t1[FORCE - 1][-1])
            and abs(t1[FORCE - 1][-1]) > 0.0,
        "... then silent (its buffer all zeros)":
            fr["ok"] and all(all(x == 0.0 for x in t1[b]) for b in range(FORCE + 1, blocks))
            and max(V.peak(t1[b]) for b in range(FORCE)) > 0.0,   # (it sounded before)
        "... its voice state kept as it was (not run)": kept,
        "... the skips counted, one a block": skips == blocks - FORCE,
        "... and track 0, and track 1 before it, bit-exact to the model": t0_bad == 0 and t1_early_bad == 0,
    }
    # v0.91: left out on blocks 3, 5 and 7, run between: each left-out block fades from the block before
    # (exactly), the third strike steals it (STEAL_STRIKES), and it stays silent from then on although
    # its steal's own block was a fade (the quiet test leaves a stolen voice resting, perc.program)
    al = runs(ALT)
    a1 = [blk.get(1, {}).get("out", []) for blk in al["perc"]] if al["ok"] else []
    a_strk = m2.word(al["state"].state, PPg.MNM_SCRATCH + PPg.STRIKES_OFF + 4) if al["ok"] else None
    a_rest = m2.word(al["state"].state, PPg.MNM_SCRATCH + PPg.RESTS_OFF + 4) if al["ok"] else None
    n.update(alt_strikes=a_strk, alt_rests=a_rest, alt_peaks=[V.peak(o) if o else None for o in a1])
    checks["v0.91: left out every other block: each left-out block a fade from the block before, exactly"] = (
        al["ok"] and len(a1) == ALT_BLOCKS and all(a1[b] == _fade_ramp(a1[b - 1][-1]) and abs(a1[b - 1][-1]) > 0.0
                                                   for b in sorted(ALT)))
    checks["v0.91: ... the voice runs between them (blocks 4 and 6 sound)"] = (
        al["ok"] and len(a1) == ALT_BLOCKS and V.peak(a1[4]) > 0.0 and V.peak(a1[6]) > 0.0)
    # v0.94 (RIFT v0.53, YT-1): back after a left-out block, its note not struck: its block fades in, exactly
    # (the model's own block x (j + 1) / 32), and its state is the model's (the fade touches only the buffer)
    am = [blk.get(1, {}).get("model_out", []) for blk in al["perc"]] if al["ok"] else []
    a_state = [blk.get(1, {}).get("state_mismatches", -1) for blk in al["perc"]] if al["ok"] else []
    checks["v0.94: ... back after each left-out block it fades in over that block, exactly"] = (
        al["ok"] and len(a1) == ALT_BLOCKS and all(a1[b] == _fade_in(am[b]) and V.peak(am[b]) > 0.0 for b in (4, 6))
        and all(a_state[b] == 0 for b in (4, 6)))
    checks["v0.94: ... while a block after one it ran is the model's own, untouched (block 2)"] = (
        al["ok"] and len(a1) == ALT_BLOCKS and a1[2] == am[2])
    checks["v0.91: ... stolen at the third strike, and silent after it (the steal's fade does not undo it)"] = (
        al["ok"] and a_strk == PPg.STEAL_STRIKES and (a_rest or 0) >= PPg.MNM_REST_AT
        and all(all(x == 0.0 for x in a1[b]) for b in range(max(ALT) + 1, ALT_BLOCKS)))
    # v0.29: the voices newest first. TRX-SD on slots 0, 1, 2, each struck in turn (blocks 1,
    # 3, 5: dynamic allocation), the clock fed so that only the first voice a block fits:
    # that one is always the newest note, the older ones skipped (before, slot 0 kept it)
    def ob(b):
        f = base_frame(sound, machines, overrides=perc_words(sd), trigger=b == 1, others={1: 5, 2: 5})
        for t in (1, 2):
            for slot, w in perc_words(sd).items():
                f.param(t, slot, w)
            if b == 1 + 2 * t:
                f.trigger(t)
        return f.to_bytes()
    ran = {"n": 0}

    def o_entry(r):
        ran["n"] = 0

    def o_feed(r):
        if ran["n"] >= 1:
            mark0 = m2.word(r.state, G.MARK0) or 0
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((mark0 + 0x10000000) & 0xFFFFFFFF)
        ran["n"] += 1
    orr = run_blocks(init, ob, 7, extra_hooks={dsp.PERC_SW: o_entry, at[0]: o_feed})

    def opk(b, t):
        return V.peak(orr["perc"][b][t]["out"]) if orr["ok"] and t in orr["perc"][b] else 0.0
    n["order_peaks"] = [[round(opk(b, t), 3) for t in range(3)] for b in range(7)]
    checks["v0.29: newest first: with time for one voice a block, the newest note plays and the older are skipped"] = (
        orr["ok"] and opk(2, 0) > 0.005 and opk(4, 1) > 0.005 and opk(4, 0) == 0.0   # (a hit is heard
        and opk(6, 2) > 0.005 and opk(6, 0) == 0.0 and opk(6, 1) == 0.0)            # from the next block)
    orr.pop("state", None)
    for r in (ctl, fr):
        r.pop("state", None)
    # v0.32: the limit from the stock's measured tail (guard.tail_limit). Each block, before
    # PERC's entry, the clock's words are set as a 666,667-cycle frame would leave them (the
    # last MARK0 a frame back) and idle_load's AFTER moved on by our time (100,000) plus a
    # tail TAIL; LIMIT is read at the sample machines' entry, after PERC's
    P = 666_667

    def limit_of(tail_d, ours=100_000):
        def at_perc(r):
            mark0 = m2.word(r.state, G.MARK0) or 0
            m2.poke(r.state, G.PREV, (mark0 - P) & 0xFFFFFFFF)
            if tail_d is not None:
                pm = m2.word(r.state, G.PREV_MARK) or 0
                m2.poke(r.state, G.OURS_END, (pm + ours) & 0xFFFFFFFF)
                pa = m2.word(r.state, G.PREV_AFTER) or 0
                m2.poke(r.state, G.AFTER, (pa + ours + tail_d) & 0xFFFFFFFF)
        got = []
        rr = run_blocks(init, fb, 3, extra_hooks={dsp.PERC_SW: at_perc,
                                                  dsp.SMP_SW: lambda r: got.append(m2.word(r.state, G.LIMIT) or 0)})
        rr.pop("state", None)
        return got

    def want(tail_pk):
        six = (P >> 1) + (P >> 4) + (P >> 5) + (P >> 7)
        lim = max(P - tail_pk - (P >> 3), P >> 2)
        return min(six, lim)
    tl = limit_of(300_000)
    tl_ctl = limit_of(None)
    tl_bad = limit_of(500_000)                 # past 0.7 P: not a reading
    pk = 300_000 - (300_000 >> 12)             # held, eased once
    n["tail_limits"] = {"tail_300k": tl, "none": tl_ctl, "tail_500k": tl_bad}
    checks["v0.32: a measured stock tail of 300,000 cycles sets LIMIT = P - tail - P/8 (below 0.6 P)"] = (
        len(tl) == 3 and tl[-1] in (want(pk), want(pk - (pk >> 12))) and tl[-1] < want(0))
    checks["v0.32: ... no reading (the idle task did not run) leaves 0.6 P, as before"] = (
        len(tl_ctl) == 3 and all(x == want(0) for x in tl_ctl))
    checks["v0.32: ... a reading past 0.7 P is not taken: 0.6 P"] = (
        len(tl_bad) == 3 and all(x == want(0) for x in tl_bad))
    return {"ok": all(checks.values()), "checks": checks, "numbers": n}


# -- step 3s: the stress test (v0.32) -----------------------------------------------------------

def step_stress(init, sound, machines) -> dict:
    """v0.32: the DSP's time under load, with the clock made to move. The runner's EMUCLK
    stands still; here every read of it in our code (the guard's, our end mark, the meter)
    gets the block's start plus K x the instructions run in the block so far, MARK0 the
    block's start and MARK our entry, a frame P apart: the guard then works as on the unit,
    K standing for what a DN2 cycle costs an instruction (memory stalls: the unit's load is
    several times its instruction count; K = 3 here, past what v0.27..v0.31 were measured
    at). Scenario A (depaffect's): sixteen PERC voices, EFM-SD, a new note on the next voice
    each block (dynamic allocation). B: four Monomachine voices (VO-6, DDRW, DENS, SID) and
    four PERC. Each block must end, our voices done by 0.8 P (the guard checks before each
    voice; one voice may run past LIMIT by its own cost), the newest note heard, voices
    left out (and counted) when time is short, nothing non-finite."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    K, P = 3, 666_667
    sites = _voice_clock_sites()
    efm = PM.NAMES.index("EFM-SD")
    td = PM.NAMES.index("TRX-BD")
    res = {}
    # v0.34 (docs/research/coldfire/timing-model.md): the clock charged by where each access lands, as the
    # unit does (cost is memory, not instructions: docs/research/others/others-dn2-research.md), instead of
    # K an instruction: cycles = instructions + MEM_SCALE x (4 x L2 + 10 x DDR), the weights
    # complex-ping's, MEM_SCALE from the silent frame (step 3c's calibration: the unit's
    # 416,000 cycles against the runner's counts). Scenario F runs C's worst case on it.
    counts, undo_counts = _count_memory()
    # (3c's calibration, 2026-10-31: the silent block is 170,461 instructions, 1,032 L2 and
    # 26,923 DDR accesses in the runner; the unit's 416,000 cycles give S = 0.898)
    MEM_SCALE = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))

    def scenario(name, blocks, frame_of, memory_clock=False):
        b_now = {"b": 0}
        ends = []

        def cycles(r):
            n = getattr(r, "steps_n", 0)
            if not memory_clock:
                return K * n
            return int(n + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))

        def clock(r):
            base = (b_now["b"] + 1) * P
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const((base + cycles(r)) & 0xFFFFFFFF)

        def at_dispatch(r):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = memory_clock

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)

        def at_end(r):
            pass
        hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
        hooks.update({s: clock for s in sites})
        got = {"limit": [], "end": [], "skips": []}

        def fb(b):
            b_now["b"] = b
            return frame_of(b)
        rr = run_blocks(init, fb, blocks, extra_hooks=hooks)
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr["ok"] else None
        end = m2.word(st.state, G.OURS_END) if rr["ok"] else None
        mark0 = m2.word(st.state, G.MARK0) if rr["ok"] else None
        limit = m2.word(st.state, G.LIMIT) if rr["ok"] else None
        rr.pop("state", None)
        return rr, skips, ((end - mark0) & 0xFFFFFFFF) if end is not None else None, limit

    def a_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(efm), trigger=False, others={t: 5 for t in range(1, 16)})
        for t in range(1, 16):
            for slot, w in perc_words(efm).items():
                f.param(t, slot, w)
        f.trigger(b % 16)
        return f.to_bytes()
    ra, sa, ea, la = scenario("A", 20, a_frame)
    names = ("VO-6", "DPRO-DDRW", "DPRO-DENS", "SID 6581")

    def b_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(td), trigger=False,
                       others={**{t: MMx.TYPES[MMx.NAMES.index(n)] for t, n in zip(range(4), names)},
                               **{t: 5 for t in range(4, 8)}})
        for t, n in zip(range(4), names):
            for slot, w in mnm_words(MMx.NAMES.index(n)).items():
                f.param(t, slot, w)
        for t in range(4, 8):
            for slot, w in perc_words(td).items():
                f.param(t, slot, w)
        if b % 2 == 0:
            f.trigger((b // 2) % 8)
        return f.to_bytes()
    rb, sb, eb, lb = scenario("B", 16, b_frame)

    # v0.33, the worst cases (the owner's list): C, sixteen P-I voices (the heaviest
    # Machinedrum family), a new note on the next voice every block with every control
    # moving (p-locks on every step); D, sixteen Monomachine voices (VO-6 and DENS in
    # turn), the same; E, one track retriggered every block (zuzsw's RTRG at 1/80 and
    # faster) beside fifteen sounding EFM voices
    import random as _rr
    rnd = _rr.Random(80)
    pi = [k for k, n in enumerate(PM.NAMES) if n.startswith("PI-")]

    def c_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(pi[0]), trigger=False, others={t: 5 for t in range(1, 16)})
        for t in range(16):
            k = pi[(t + b) % len(pi)]
            # (v0.33, Moog: a PERC track burst into noise, then all silent: the track effects
            # too, at random, the resonant filters included)
            for slot, w in perc_words(k, params=[rnd.random() for _ in range(8)],
                                      fx=[rnd.random() for _ in range(7)]).items():
                f.param(t, slot, w)
        f.trigger(b % 16)
        return f.to_bytes()
    rc, sc, ec, lc = scenario("C", 20, c_frame)
    mn = [MMx.NAMES.index("VO-6"), MMx.NAMES.index("DPRO-DENS")]

    def d_frame(b):
        f = base_frame(sound, machines, t0=MMx.TYPES[mn[0]], trigger=False,
                       others={t: MMx.TYPES[mn[t % 2]] for t in range(1, 16)})
        for t in range(16):
            for slot, w in mnm_words(mn[t % 2], [rnd.randrange(128) for _ in range(8)]).items():
                f.param(t, slot, w)
        f.trigger(b % 16)
        return f.to_bytes()
    rd, sd, ed, ld = scenario("D", 20, d_frame)

    def e_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(td), trigger=False, others={t: 5 for t in range(1, 16)})
        for t in range(1, 16):
            for slot, w in perc_words(efm).items():
                f.param(t, slot, w)
        if b == 1:
            for t in range(1, 16):
                f.trigger(t)
        f.trigger(0)                            # track 0 again, every block
        return f.to_bytes()
    re_, se, ee, le = scenario("E", 16, e_frame)
    # v0.34: C's worst case on the memory clock. 2026-11-17 (v0.56.3, P-I's delay lines moved to L1): sixteen
    # P-I voices alone no longer fill the frame on the memory clock (DDR 29,086 -> 25,006 accesses a block, no
    # voice left out, ours done at 0.502 P), so F's odd tracks play sample machines (their reader's taps read DDR,
    # as P-I's lines did) beside eight P-I, all sixteen sounding from block 1: the guard has to leave voices out
    f_smp = [SM.TYPE_OF[n] for n in ("REPITCH", "WERP", "SLICE", "GRID")]

    def f_frame(b):
        odd = {t: f_smp[(t // 2) % len(f_smp)] for t in range(1, 16, 2)}
        f = base_frame(sound, machines, overrides=perc_words(pi[0]), trigger=False,
                       others={t: odd.get(t, 5) for t in range(1, 16)})
        for t in range(16):
            if t in odd:
                for slot, w in smp_words({SM.SAMP_REC: 4}).items():
                    f.param(t, slot, w)
            else:
                for slot, w in perc_words(pi[(t + b) % len(pi)], params=[rnd.random() for _ in range(8)],
                                          fx=[rnd.random() for _ in range(7)]).items():
                    f.param(t, slot, w)
        if b == 1:                              # all sixteen sounding together, as on a full pattern
            for t in range(16):
                f.trigger(t)
        f.trigger(b % 16)
        return f.to_bytes()
    rf, sf, ef, lf = scenario("F", 20, f_frame, memory_clock=True)
    # v0.49 (NiKo, v0.47: an ONESHOT kick crunchy beside SID and PERC at ~85 %): G, twelve P-I
    # voices (all controls moving) and a SID on tracks 0..12, an ONESHOT (SAMP 4) on track 15,
    # the last our loop renders, on the memory clock; G0 the ONESHOT alone. The guard holds
    # the sample's time back from PERC's: its output equals G0's in every block
    sid = MMx.TYPES[MMx.NAMES.index("SID 6581")]
    one = SM.TYPE_OF["ONESHOT"]

    # 2026-11-17 (v0.56.3, P-I's delay lines in L1: G done at 0.315 P, nothing left out): REPITCH and WERP on
    # tracks 13 and 14 (DDR, as the ONESHOT), tracks 0..14 sounding from block 1, so the frame overflows on the
    # memory clock again
    g_more = {13: SM.TYPE_OF["REPITCH"], 14: SM.TYPE_OF["WERP"]}

    def g_frame(b, alone=False):
        others = {15: one} if alone else {**{t: 5 for t in range(1, 12)}, 12: sid,
                                          **g_more, 15: one}
        f = base_frame(sound, machines, t0=0 if alone else 5, overrides=None if alone else perc_words(pi[0]),
                       trigger=False, others=others)
        if not alone:
            for t in range(12):
                for slot, w in perc_words(pi[(t + b) % len(pi)], params=[rnd.random() for _ in range(8)]).items():
                    f.param(t, slot, w)
            for slot, w in mnm_words(MMx.NAMES.index("SID 6581")).items():
                f.param(12, slot, w)
            for t in g_more:
                for slot, w in smp_words({SM.SAMP_REC: 4}).items():
                    f.param(t, slot, w)
            if b == 1:                          # tracks 0..14 sounding together
                for t in range(15):
                    f.trigger(t)
            f.trigger(b % 15)
        for slot, w in smp_words({SM.SAMP_REC: 4}).items():
            f.param(15, slot, w)
        if b == 1:
            f.trigger(15)
        return f.to_bytes()
    rg, sg, eg, lg = scenario("G", 16, g_frame, memory_clock=True)
    rg0, _, _, _ = scenario("G0", 16, lambda b: g_frame(b, alone=True), memory_clock=True)
    # v0.69, the guardrail (dnfw.sampler.guardrail): kits just within its LIMIT must play without
    # a voice left out, and one well past it must not (so the weights mean something). H: three
    # VO-6 tracks at two voices each (6 voices, 277,260 of 320,000), every voice sounding, all
    # controls moving; H2: seven PERC tracks (P-I, the heaviest family, 315,245); H3: eleven
    # ONESHOTs (318,043); I: sixteen VO-6 voices (739,360). All on the memory clock (F's)
    from dnfw.sampler import guardrail as GR
    vo6 = MMx.NAMES.index("VO-6")

    def vo_frame(n, note=None):
        def fr(b):
            f = base_frame(sound, machines, t0=MMx.TYPES[vo6], trigger=False,
                           others={t: MMx.TYPES[vo6] for t in range(1, n)})
            for t in range(n):
                for slot, w in mnm_words(vo6, [rnd.randrange(128) for _ in range(8)]).items():
                    f.param(t, slot, w)
                if note is not None:
                    f.header(FR.NOTE, t, note)
            if b == 1:
                for t in range(n):
                    f.trigger(t)
            return f.to_bytes()
        return fr
    # v0.72.1: three VO-6 tracks, as before. Upstream's v0.72 takes the count from its guardrail's weight (4 with
    # 41,000); the guardrail is not in our build, and in ours four VO-6 tracks (float VO-6) leave a voice out on 4 of
    # 16 blocks (2026-11-25, build f7ce4746: skips 4, our end at 0.468 of the frame): the frame guard doing its job
    # on a kit no limit of ours promises
    n_vo = 3
    rh, sh, eh, _ = scenario("H", 16, vo_frame(2 * n_vo), memory_clock=True)

    def h2_frame(b):
        f = base_frame(sound, machines, overrides=perc_words(pi[0]), trigger=False,
                       others={t: 5 for t in range(1, 7)})
        for t in range(7):
            for slot, w in perc_words(pi[t % len(pi)]).items():
                f.param(t, slot, w)
        if b == 1:
            for t in range(7):
                f.trigger(t)
        return f.to_bytes()

    def h3_frame(b):
        f = base_frame(sound, machines, t0=one, trigger=False, others={t: one for t in range(1, 11)})
        for t in range(11):
            for slot, w in smp_words({SM.SAMP_REC: 4}).items():
                f.param(t, slot, w)
        if b == 1:
            for t in range(11):
                f.trigger(t)
        return f.to_bytes()
    rh2, sh2, eh2, _ = scenario("H2", 16, h2_frame, memory_clock=True)
    rh3, sh3, eh3, _ = scenario("H3", 16, h3_frame, memory_clock=True)
    # 2026-12-04 (v1.0.0's gate): I at note 127, VO-6's dearest block (~10 pulses a block: 300bba70's worst case). At
    # note 60 sixteen VO-6 voices now fit our frame (build 639fb8e9: no voice left out, ours done at 0.435 of the frame;
    # on 2026-11-25 four VO-6 tracks still left one out, above: VO-6 got cheaper since, e.g. 300bba70, which change
    # did most is not measured), so that kit no longer stands for "well past the frame"; the frame guard must still
    # leave voices out of one that is
    ri, si, ei, _ = scenario("I", 16, vo_frame(16, note=0x7F00), memory_clock=True)
    i_sounding = sum(1 for t in range(16) if ri["ok"] and any(
        t in blk and V.peak(blk[t]["out"]) > 1e-4 for blk in ri["perc"][2:]))
    gr_h = n_vo * GR.weight(MMx.TYPES[vo6])
    gr_h2 = 7 * GR.weight(5)
    gr_h3 = 11 * GR.weight(one)
    undo_counts()

    def smp_out(rr, t):
        return [blk.get(t, {}).get("out") for blk in rr.get("smp", [])] if rr["ok"] else []
    g_one, g0_one = smp_out(rg, 15), smp_out(rg0, 15)
    g_same = bool(g_one) and len(g_one) == len(g0_one) and all(a == b for a, b in zip(g_one, g0_one))
    g_heard = sum(1 for o in g0_one[2:] if o and V.peak(o) > 1e-5)

    def newest_heard(rr, every):
        if not rr["ok"]:
            return 0.0
        hits = tot = 0
        for b in range(2, len(rr["perc"])):
            t = (b - 1) % every if every == 16 else None
            if t is None:
                continue
            tot += 1
            blk = rr["perc"][b]
            if t in blk and V.peak(blk[t]["out"]) > 0.001:
                hits += 1
        return hits / max(tot, 1)
    # 9 Dec 2026, the User's ruling on the upstream v0.91 merge ("Take v0.91's guard, rewrite F and G"): v0.91 holds a
    # sounding sample voice back at max(1.5 x its last cost, SMP_FLOOR 30,000), not FLOOR 60,000, so PERC's voices in F and G
    # now fit and none is left out (main 61a6fcba -> merge: G skips 17 -> 0, our_end 0.331 -> 0.359 P; F skips 133 -> 0, our_end
    # 0.316 -> 0.482 P, both under 0.8). The old premise, bool(skips), is replaced by what must hold either way: no voice is lost
    # silently: voices left out are counted (skips > 0), or else every PERC voice started at block 1 sounds in one of blocks 2..5
    def no_voice_lost(rr, skips, tracks):
        if not rr["ok"] or len(rr["perc"]) < 3:
            return False
        if skips > 0:
            return True
        # (a P-I voice with random controls can be silent in one block: G's track 6 was 0.0 in block 2 and 0.000149 in
        # block 3, 9 Dec 2026), so a voice counts as heard when it sounds in any of blocks 2..5
        blocks = rr["perc"][2:6]
        return all(any(t in blk and V.peak(blk[t]["out"]) > 1e-5 for blk in blocks) for t in tracks)

    def block_peaks(rr, b):                       # the report keeps each PERC track's peak in block b (a diagnostic)
        if not rr["ok"] or len(rr["perc"]) <= b:
            return None
        return {t: round(V.peak(v["out"]), 6) for t, v in sorted(rr["perc"][b].items())}
    fin = all(math.isfinite(x) for rr in (ra, rb, rc, rd, re_) if rr["ok"] for blk in rr["perc"]
              for v in blk.values() for x in v["out"])
    fin_bufs = all(math.isfinite(x) for rr in (rc, rd, re_) if rr["ok"] for blk in rr["buffers"]
                   for t in range(16) for x in blk[t])
    n = {"K": K, "skips": {"A": sa, "B": sb}, "our_end_over_P": {"A": ea and round(ea / P, 3), "B": eb and round(eb / P, 3)},
         "limit": {"A": la, "B": lb}, "newest_heard_A": newest_heard(ra, 16),
         "instructions_per_block": {"A": ra.get("instructions", 0) // 20, "B": rb.get("instructions", 0) // 16}}
    n.update({"skips_worst": {"C": sc, "D": sd, "E": se, "F": sf},
              "our_end_over_P_worst": {k: v and round(v / P, 3) for k, v in (("C", ec), ("D", ed), ("E", ee), ("F", ef))},
              "memory_clock_scale": MEM_SCALE})
    n.update({"peaks_block2": {"F": block_peaks(rf, 2), "G": block_peaks(rg, 2), "G3": block_peaks(rg, 3)}})
    n.update({"G": {"skips": sg, "our_end_over_P": eg and round(eg / P, 3), "oneshot_same_as_alone": g_same,
                    "oneshot_blocks_heard": g_heard}})
    n.update({"guardrail": {"limit": GR.LIMIT, "H": {"weight": gr_h, "skips": sh, "our_end_over_P": eh and round(eh / P, 3)},
                            "H2": {"weight": gr_h2, "skips": sh2, "our_end_over_P": eh2 and round(eh2 / P, 3)},
                            "H3": {"weight": gr_h3, "skips": sh3, "our_end_over_P": eh3 and round(eh3 / P, 3)},
                            "I": {"skips": si, "our_end_over_P": ei and round(ei / P, 3), "note": 127,
                                  "voices_heard": i_sounding}}})
    fin_f = rf["ok"] and all(math.isfinite(x) for blk in rf["buffers"] for t in range(16) for x in blk[t])
    checks = {
        "every block of both returns": ra["ok"] and rb["ok"],
        "our voices done by 0.8 of the frame in both (the guard's limit holds under load)":
            ea is not None and eb is not None and ea <= 0.8 * P and eb <= 0.8 * P,
        "v0.33, the worst cases: every block of C (16 P-I, all controls and track effects moving), D (16 VO-6/DENS, "
        "all controls moving) and E (a retrigger every block beside 15 voices) returns":
            rc["ok"] and rd["ok"] and re_["ok"],
        "v0.33: in each, our voices done by 0.8 of the frame (the guard leaves voices out instead)":
            all(x is not None and x <= 0.8 * P for x in (ec, ed, ee)),
        "v0.33: in C and D, with time short, voices are left out and counted": bool(sc) and bool(sd),
        "v0.33: every track buffer finite, no NaN, in C, D and E": fin_bufs,
        "v0.34: F (eight P-I voices and eight sample machines, the memory-cost clock): every block returns, our voices done by 0.8 of the "
        "frame, no voice lost silently (left out and counted, or all heard), every buffer finite":
            rf["ok"] and ef is not None and ef <= 0.8 * P and no_voice_lost(rf, sf, range(0, 16, 2)) and fin_f,
        "v0.49: G (12 P-I voices, a SID, REPITCH and WERP beside an ONESHOT on track 15, the memory clock): every block "
        "returns, no PERC voice lost silently (left out and counted, or all heard), and the ONESHOT's output is, block for block, its output alone "
        "(G0): never left out": rg["ok"] and rg0["ok"] and no_voice_lost(rg, sg, range(12)) and g_same and g_heard >= 10,
        "v0.69 (upstream's guardrail kits, kept here as checks of the frame guard: the guardrail itself is not in "
        "our build): H (three VO-6 tracks, two voices each), H2 (seven P-I tracks) "
        "and H3 (eleven ONESHOTs) play every block with no voice left out; I (sixteen VO-6 voices at note 127, "
        "VO-6's dearest block) does leave voices out":
            rh["ok"] and rh2["ok"] and rh3["ok"] and ri["ok"] and max(gr_h, gr_h2, gr_h3) <= GR.LIMIT
            and sh == 0 and sh2 == 0 and sh3 == 0 and bool(si),
        "with time short, voices are left out and counted (A)": bool(sa),
        "A: the newest note is heard in most blocks (newest first)": n["newest_heard_A"] >= 0.8,
        "nothing non-finite": fin,
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n}


def step_poly16(init, sound, machines, blocks=20) -> dict:
    """2026-11-10 (poly16; the User: "each instrument must be able to play 16 voices"). For each
    PLAITS engine: sixteen tracks on PLAITS at that MODL, a note each (C2 .. D#3), all triggered at
    block 1 and held, on the memory-cost clock (step 3k's: cycles = instructions + S x (4 L2 + 10
    DDR), EMUCLK moved by it, so the frame guard decides as on the unit). From block 4 on every
    voice must sound in every block, the guard must skip none, our voices done by 0.8 of the
    frame, everything finite. DNFW_POLY16_ONLY=VA,FM narrows the engines; DNFW_POLY16_N the voices."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    from dnfw.engines.plaits import plaits as PLT
    P = 666_667
    N = int(os.environ.get("DNFW_POLY16_N", "16"))
    sites = _voice_clock_sites()
    counts, undo_counts = _count_memory()
    S = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    k = MMx.NAMES.index("PLAITS")
    typ = MMx.TYPES[k]
    only = [x for x in os.environ.get("DNFW_POLY16_ONLY", "").split(",") if x]
    res, nums = {}, {}
    try:
        for m in range(PLT.N_MODELS):
            name = PLT.MODELS[m]
            if not name or (only and name not in only):
                continue
            knobs = list(MMx.DEFAULTS["PLAITS"])
            knobs[PLT.MODL_K] = PLT.knob_of(m)
            words = mnm_words(k, knobs)
            b_now = {"b": 0}
            skips = {}

            def cycles(r):
                return int(getattr(r, "steps_n", 0) + S * (4 * counts["L2"] + 10 * counts["DDR"]))

            def clock(r):
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

            def at_dispatch(r):
                for x in ("L1", "L2", "DDR"):
                    counts[x] = 0
                counts["on"] = True

            costs = {}

            def at_perc(r):
                base = (b_now["b"] + 1) * P
                skips[b_now["b"]] = m2.word(r.state, G.SKIPS)
                costs[b_now["b"]] = [m2.word(r.state, G.COST_PERC + 4 * t) for t in range(N)]
                m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
            hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
            hooks.update({x: clock for x in sites})

            def fb(b):
                b_now["b"] = b
                f = base_frame(sound, machines, t0=typ, overrides=words, trigger=False,
                               others={t: typ for t in range(1, N)})
                for t in range(N):
                    for slot, w in words.items():
                        f.param(t, slot, w)
                    f.header(FR.NOTE, t, (36 + t) << 8)
                    if b == 1:
                        f.trigger(t)
                return f.to_bytes()
            rr = run_blocks(init, fb, blocks, extra_hooks=hooks)
            st = rr.get("state")
            end = mark0 = None
            if rr["ok"]:
                end, mark0 = m2.word(st.state, G.OURS_END), m2.word(st.state, G.MARK0)
            rr.pop("state", None)
            sounding = []
            for b in range(4, len(rr.get("perc", []))):
                blk = rr["perc"][b]
                sounding.append(sum(1 for t in range(N) if t in blk and V.peak(blk[t]["out"]) > 1e-6))
            fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
            over = ((end - mark0) & 0xFFFFFFFF) / P if end is not None else None
            ks = sorted(skips)
            skipped = (skips[ks[-1]] - skips[4]) if len(ks) > 4 else None
            steady = [c for b in ks[6:] for c in costs[b] if c]
            per = []
            for b in range(len(rr.get("perc", []))):
                blk = rr["perc"][b]
                per.append(sum(1 for t in range(N) if t in blk and V.peak(blk[t]["out"]) > 1e-6))
            print(f"      {name} per block: sounding {per}", flush=True)
            print(f"      {name} per block: skips {[skips[b] for b in ks]}", flush=True)
            print(f"      {name} per block: cost max {[max(costs[b]) for b in ks]}", flush=True)
            nums[name] = {"sounding_min": min(sounding) if sounding else 0,
                          "skips_from_block_4": skipped, "skips_total": skips[ks[-1]] if ks else None,
                          "cost_steady_max": max(steady) if steady else None,
                          "cost_steady_mean": round(sum(steady) / len(steady)) if steady else None,
                          "our_end_over_P": over and round(over, 3)}
            print(f"    {name}: {nums[name]}", flush=True)
            res[f"PLAITS {name}: all {N} voices sound in every block from block 4, no guard skip, done by 0.8 "
                f"of the frame, finite"] = (rr["ok"] and fin and over is not None and over <= 0.8
                                            and nums[name]["sounding_min"] >= N and skipped == 0)
    finally:
        undo_counts()
    return {"ok": all(res.values()), "checks": res, "numbers": nums}


def step_persist(init, sound, machines, heavy=24, quiet=48, probe_blocks=40) -> dict:
    """v0.96 (Senpai, v0.94: PERC and MnM glitch beside busy PERC hats and ONESHOTs, and stay
    distorted after a reload until a reboot): nothing the guard does under load may outlast it.
    Run X: HEAVY blocks of busy hats (PERC CH/OH/EFM-HH/PI-HH, every control moving, a trig every
    block), four P-I tracks, four ONESHOTs and two Monomachine voices (VO-6, SID), on the memory
    clock, so the guard leaves voices out; then QUIET blocks with no trig; then one note on each
    probe track (0: a hat that was left out, 12: VO-6, 14: a PERC never struck, 15: a VO-6 never
    struck) and PROBE_BLOCKS more. Run Y: the same kit, no trig before the probe. The probe tracks'
    buffers from the probe on must be the same in X and Y (within 1e-6), and finite."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    import random as _rr
    P = 666_667
    sites = _voice_clock_sites()
    counts, _undo = _count_memory()
    MEM_SCALE = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    hats = [PM.NAMES.index(n) for n in ("TRX-CH", "TRX-OH", "EFM-HH", "PI-HH")]
    pi = [k for k, n in enumerate(PM.NAMES) if n.startswith("PI-")]
    vo, sid = MMx.NAMES.index("VO-6"), MMx.NAMES.index("SID 6581")
    one = SM.TYPE_OF["ONESHOT"]
    types = {**{t: 5 for t in range(1, 8)}, **{t: one for t in range(8, 12)},
             12: MMx.TYPES[vo], 13: MMx.TYPES[sid], 14: 5, 15: MMx.TYPES[vo]}
    RELOAD = 8
    total = heavy + quiet + probe_blocks
    PROBE = heavy + quiet
    probes = (0, 2, 12, 8)                      # TRX-CH, EFM-HH, VO-6, a ONESHOT: each played in the load (TRX-OH,
                                                # track 1, sounds in neither run at its probe: 2026-12-11)
    if os.environ.get("DNFW_PERSIST_PROBES"):    # a diagnostic run's own probe tracks (four)
        probes = tuple(int(x) for x in os.environ["DNFW_PERSIST_PROBES"].split(","))

    def frame(b, busy):
        rnd = _rr.Random(1000 + b)
        # the reload: every track to MIDI (4) for RELOAD blocks after the load, then back to its machine, so no
        # tail rings into the probe; what is left differing after that is state a machine change does not reset
        reloading = heavy <= b < heavy + RELOAD and not os.environ.get("DNFW_PERSIST_NORELOAD")
        t0type = int(os.environ.get("DNFW_PERSIST_T0", "5"))   # Q-D-17b's control: track 0 on a stock machine
        f = base_frame(sound, machines, t0=4 if reloading else t0type,
                       overrides=None if (reloading or t0type != 5) else perc_words(hats[0]),
                       trigger=False, others={t: 4 for t in range(1, 16)} if reloading else types)
        if reloading:
            return f.to_bytes()
        if os.environ.get("DNFW_PERSIST_ONLYSTOCK") and b >= heavy:   # audit F16: after the load, no machine of
            f = base_frame(sound, machines, t0=t0type, overrides=None, trigger=False,   # ours on any track: track 0
                           others={t: 4 for t in range(1, 16)})                         # stock, the rest MIDI
            if b - PROBE in (0, 4, 8, 12):
                f.trigger(0)
            return f.to_bytes()
        for t in list(range(1, 8)) + [14]:           # the PERC tracks get track 0's machine page (base_frame gives a
            f.sound(t, {**machines.get(1, {}), TUN1: TUN1_ZERO})   # type with no page none: its amp level 0, so
                                                     # the probes on tracks 1-3 and 14 never sounded, 2026-12-11)
        for t in range(0 if t0type == 5 else 1, 4):
            k = hats[t]
            params = [rnd.random() for _ in range(8)] if (busy and b < heavy) else None
            for slot, w in perc_words(k, params=params).items():
                f.param(t, slot, w)
        for t in range(4, 8):
            for slot, w in perc_words(pi[t % len(pi)]).items():
                f.param(t, slot, w)
        for t in range(8, 12):
            for slot, w in smp_words({SM.SAMP_REC: 4}).items():
                f.param(t, slot, w)
        for t, k in ((12, vo), (13, sid), (15, vo)):
            for slot, w in mnm_words(k).items():
                f.param(t, slot, w)
        for slot, w in perc_words(hats[0]).items():
            f.param(14, slot, w)
        light = os.environ.get("DNFW_PERSIST_LIGHT")    # one note on each track at the start, no load: is
        if busy and b < heavy and (not light or b == 0):  # what differs the guard's, or any earlier note's?
            for t in range(1 if os.environ.get("DNFW_PERSIST_ONLYSTOCK") else 0, 12):   # F16: track 0 silent in
                f.trigger(t)                                                             # the load, stock after it
            if b % 2 == 0 and not light:
                f.trigger(12)
                f.trigger(13)
        if b - PROBE in (0, 4, 8, 12):                 # one probe note a few blocks apart
            f.trigger(probes[(b - PROBE) // 4])
        if busy and os.environ.get("DNFW_PERSIST_CONTROL2") and b - PROBE in (2, 6, 10, 14):
            f.trigger(probes[(b - PROBE) // 4])        # the energy check's negative control: run X's probes played twice
        return f.to_bytes()

    def run(busy):
        b_now = {"b": 0}

        def cycles(r):
            return int(getattr(r, "steps_n", 0) + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))

        def clock(r):
            r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

        skips_seen = []

        def at_dispatch(r):
            for k in ("L1", "L2", "DDR"):
                counts[k] = 0
            counts["on"] = True
            skips_seen.append(m2.word(r.state, G.SKIPS) or 0)    # the guard's count as each block starts
            if busy and b_now["b"] == heavy // 2 and os.environ.get("DNFW_PERSIST_CONTROL"):
                from dnfw.waverider import dsp as _D          # the negative control: a table word and a delay
                m2.poke(r.state, _D.MD_TABLES_DDR + 0x1000, 0x3F000000)    # line word changed by hand mid-load
            if busy and b_now["b"] == total - 1 and os.environ.get("DNFW_PERSIST_CONTROL"):
                from dnfw.waverider import dsp as _D          # (the delay line's word at the last block, after
                m2.poke(r.state, _D.MD_DELAY_DDR + 0x40, 0x7FC00000)    # any voice could write it over)

        def at_perc(r):
            base = (b_now["b"] + 1) * P
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
        hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
        hooks.update({s_: clock for s_ in sites})

        def fb(b):
            b_now["b"] = b
            return frame(b, busy)
        rr = run_blocks(init, fb, total, extra_hooks=hooks)
        rr["skips_by_block"] = [y - x for x, y in zip(skips_seen, skips_seen[1:])]
        st = rr.get("state")
        skips = m2.word(st.state, G.SKIPS) if rr.get("ok") else None
        return rr, skips
    rx, sx = run(True)
    ry, sy = run(False)
    # noise machines (the hats) and the Monomachine's free-running parts are not sample-exact after
    # a different history: compare what is heard. The voice's own output where the runner records it (PERC and
    # Monomachine in "perc", the sample machines in "smp"), before the stock track chain (whose own filter state
    # carries over a machine change, stock's as much as ours: 2026-12-11), else the track buffer. Over 4-block
    # windows of the probe's first 24 (a noise machine never repeats block for block after another history): RMS
    # within 1 dB (or both under 1e-4), the note's peak within 1 dB; nothing non-finite
    import math as _m

    def voice_out(rr, b, t):
        for kind in ("perc", "smp"):
            o = (rr[kind][b].get(t) or {}).get("out") if b < len(rr[kind]) else None
            if o:
                return o, kind
        return rr["buffers"][b][t], "buffer"
    worst, nonfinite, peaks, detail, source, energy = {}, 0, {}, {}, {}, {}
    for t in probes:
        at = PROBE + 4 * probes.index(t)
        bad = 0.0
        px = py = 0.0
        detail[t] = []
        wx, wy = [], []
        for b in range(at, min(at + 24, total)):
            xs, kx = voice_out(rx, b, t)
            ys, ky = voice_out(ry, b, t)
            source[t] = ky
            if not all(map(_m.isfinite, xs)) or not all(map(_m.isfinite, ys)):
                nonfinite += 1
                continue
            px, py = max(px, max(map(abs, xs))), max(py, max(map(abs, ys)))
            wx += xs
            wy += ys
            if (b - at) % 4 == 3:
                rxs = _m.sqrt(sum(v * v for v in wx) / len(wx))
                rys = _m.sqrt(sum(v * v for v in wy) / len(wy))
                detail[t].append([b - at - 3, round(rxs, 6), round(rys, 6)])
                wx, wy = [], []
                if rxs < 1e-4 and rys < 1e-4:
                    continue
                bad = max(bad, abs(20 * _m.log10(max(rxs, 1e-9) / max(rys, 1e-9))))
        worst[t] = round(bad, 2)
        peaks[t] = [round(px, 5), round(py, 5), round(20 * _m.log10(max(px, 1e-9) / max(py, 1e-9)), 2)]
        # the whole note's energy (24 blocks): a free-running oscillator (the Monomachine's) meets the note's attack
        # at another phase after another history, so its windows differ by a dB or two while the note does not;
        # distortion left behind would add energy to the whole note
        ex = sum(r[1] ** 2 for r in detail[t]) or 1e-18
        ey = sum(r[2] ** 2 for r in detail[t]) or 1e-18
        energy[t] = round(10 * _m.log10(ex / ey), 2)
    peak = {t: peaks[t][1] for t in probes}
    checks = {
        "the busy part made the guard leave voices out (run X skipped more than run Y)": (sx or 0) > (sy or 0),
        "every probe note after the load and a reload sounds as after silence: tracks 0 (TRX-CH), 2 (EFM-HH), 12 (VO-6), 8 (ONESHOT): "
        "the whole note's energy (24 blocks) and its peak within 1 dB at the voice's own output, nothing non-finite "
        "(each 4-block window's dB reported)":
            all(abs(v) <= 1.0 for v in energy.values()) and all(abs(peaks[t][2]) <= 1.0 for t in probes) and not nonfinite,
        "the probes sound (run Y's peak above 1e-3 on each)": all(v > 1e-3 for v in peak.values()),
    }
    # v0.97 (Q-D-17, the reload): what a reload does not reset. The shared tables both PERC and the
    # Monomachine read (and the AMD sine) must be word for word the same after the load as after silence;
    # the state a voice keeps between notes (the P-I delay lines, the Monomachine scratch, the plate's
    # header) must hold no non-finite float and no value far past full scale (|x| > 64) after the load
    scan = {}
    if rx.get("ok") and ry.get("ok"):
        stx, sty = rx["state"].state, ry["state"].state
        from dnfw.waverider import dsp as _D
        for what, at, n in (("AMD sine", _D.SHFT_TABLES_DDR, 1288), ("PERC tables", _D.PERC_TABLES_DDR, 4108),
                            ("Machinedrum/Monomachine tables", _D.MD_TABLES_DDR, 401408)):
            diff = [hex(at + 4 * k) for k in range(n // 4)
                    if m2.word(stx, at + 4 * k) != m2.word(sty, at + 4 * k)]
            scan[what] = {"words_differing": len(diff), "first": diff[:8]}
        for what, at, n in (("P-I delay lines", _D.MD_DELAY_DDR, 131072), ("Monomachine scratch", 0x200A4000, 0x4000),
                            ("plate header", _D.PLATE_DDR, 0x100)):
            bad = big = 0                         # counted where X and Y differ (a word that is an integer
            for k in range(n // 4):               # in both runs, a counter or a negative index, is no float)
                w = m2.word(stx, at + 4 * k) or 0
                if w == (m2.word(sty, at + 4 * k) or 0):
                    continue
                if (w >> 23) & 0xFF == 0xFF:
                    bad += 1
                elif abs(V.bits_f32(w)) > 64.0 and (w >> 23) & 0xFF != 0:
                    big += 1
            scan[what] = {"nonfinite": bad, "past_64": big}
        checks["the shared tables (AMD sine, PERC's, the Machinedrum's and Monomachine's) are the same after the load as after silence"] = \
            all(scan[w]["words_differing"] == 0 for w in ("AMD sine", "PERC tables", "Machinedrum/Monomachine tables"))
        checks["no non-finite float left in the P-I delay lines or the plate's header after the load"] = \
            all(scan[w]["nonfinite"] == 0 for w in ("P-I delay lines", "plate header"))
    first = {str(t): {"x0": [round(v, 6) for v in rx["buffers"][PROBE + 4 * probes.index(t)][t]],
                      "y0": [round(v, 6) for v in ry["buffers"][PROBE + 4 * probes.index(t)][t]],
                      "y1": [round(v, 6) for v in ry["buffers"][PROBE + 4 * probes.index(t) + 1][t]]} for t in probes}
    return {"ok": all(checks.values()), "checks": checks, "skips_x": sx, "skips_y": sy, "scan": scan, "first_blocks": first,
            "worst_window_db": {str(t): v for t, v in worst.items()}, "note_energy_db": {str(t): v for t, v in energy.items()}, "probe_source": {str(t): v for t, v in source.items()}, "perc_slot_peaks_y": {str(sl): round(max((max(map(abs, blk[sl]["out"])) for blk in ry.get("perc", []) if sl in blk and blk[sl]["out"]), default=0.0), 5) for sl in range(16)} if ry.get("ok") else None, "track_peaks_y": [round(max((max(map(abs, blk[t])) for blk in ry["buffers"] if blk[t]), default=0.0), 5) for t in range(16)] if ry.get("ok") else None, "peaks_x_y_db": {str(t): v for t, v in peaks.items()},
            "nonfinite": nonfinite, "per_block_rms_x_y": {str(t): v for t, v in detail.items()},
            "skips_by_block_x": rx.get("skips_by_block"), "skips_by_block_y": ry.get("skips_by_block")}


def step_tunewords(init, sound, machines, blocks=80) -> dict:
    """v0.96 (Q-D-5, master tune): which frame word, if any, retunes a stock FM Tone note. The ColdFire's
    frame builder copies UI globals into the frame at 0x40027630..0x4002767c (mirror 0x80005f36, 0x80005f38,
    0x800068b4, 0x800068b6 = 0x42431aad << 8, 0x800068b8, 0x800068da, 0x800068dc, 0x800068de). Each is set
    to a test value (at its ColdFire offset and with its 32-bit halves swapped) and track 0's pitch measured
    from its amp output's zero crossings."""
    # 2026-12-10: the emulator's frames put MASTER TUNE at frame word 2648 (0xa58), Hz x 10 (440.0 = 0x1130,
    # 439.9 = 0x112f; the other 15 words of that array 0). Measure stock FM's pitch at 440.0 and 432.0 there
    # (and at the swapped half, 0xa5a), over a long window so 1.8 % resolves.
    def freq(values, nb=blocks):
        def fb(b):
            f = base_frame(sound, machines, t0=0, trigger=(b == 1))
            for o, v in values.items():
                f.put(o, v)
            return f.to_bytes()
        rr = run_blocks(init, fb, nb)
        xs = rr["amp_out"][32 * 10:]
        ups = [i for i, (a, b2) in enumerate(zip(xs, xs[1:])) if a <= 0 < b2]
        hz = 48000 * (len(ups) - 1) / (ups[-1] - ups[0]) if len(ups) > 2 else 0.0
        return hz, max((abs(x) for x in xs), default=0.0)
    res = {}
    # where the unpack puts the word: the overlay bytes that differ between 4400 and 4320
    ov = {}
    for v in (4400, 4320):
        f = base_frame(sound, machines, t0=0, trigger=False)
        f.put(0xA58, v)
        r = m4.unpack_call(init, f.to_bytes())
        fx.run(r, 2_000_000, fixups(), stop_at=[0x1C3044])
        ov[v] = dict(getattr(r.state, "overlay", {}) or {})
    keys = sorted(k for k in set(ov[4400]) | set(ov[4320]) if ov[4400].get(k) != ov[4320].get(k))
    res["unpack_diff"] = [[hex(k), ov[4400].get(k), ov[4320].get(k)] for k in keys[:64]]
    if os.environ.get("DNFW_TUNE_UNPACK_ONLY"):
        return {"ok": True, "checks": {"measured": True}, "numbers": res}
    for label, vals in (("zero", {}), ("a58=4400", {0xA58: 4400}), ("a58=4320", {0xA58: 4320}),
                        ("a5a=4400", {0xA5A: 4400}), ("a5a=4320", {0xA5A: 4320})):
        hz, pk = freq(vals)
        res[label] = [round(hz, 3), round(pk, 4)]
    return {"ok": True, "checks": {"measured": True}, "numbers": res}


def step_pageslip(snap, m2mach, m5, stock_img) -> dict:
    """v1.06 (stability audit F28): stock's audio task loop, run with late blocks (scripts/sharc_page_slip.py).
    As stock, an odd number of skipped passes leaves every later block writing the page the DMA is playing
    (every track distorted until a power cycle); that is the control. The build's page_slip.asm flips the
    page word on a skipped pass: every scene ends right, and SLIPS counts the skips."""
    import sharc_page_slip as PS
    from dnfw.perc import guard as G
    got = {}
    for label, img in (("stock", stock_img), ("build", m5)):
        r = init_on(snap, m2mach, img)
        r._cache = {}
        got[label] = PS.verdicts(r)
    bad = []
    for name, verdict in got["stock"].items():
        want = "slipped" if name in PS.SLIPS_AS_STOCK else "right"
        if verdict != want:
            bad.append(f"stock control, {name}: {verdict}, want {want}")
    for name, verdict in got["build"].items():
        if verdict != "right":
            bad.append(f"build, {name}: {verdict}")
    r = init_on(snap, m2mach, m5)
    m2.poke(r.state, PS.PAGE, 0)
    m2.poke(r.state, G.SLIPS, 0)
    r2, left, page, ran = PS.one_pass(r, 2)
    slips = m2.word(r2.state, G.SLIPS)
    if ran or page != 1 or slips != 1:
        bad.append(f"one skipped pass: ran {ran}, page {page}, SLIPS {slips} (want False, 1, 1)")
    checks = {"stock's own loop slips where the audit found it (the control)": not any(b.startswith("stock") for b in bad),
              "the build never slips (8 scenes)": not any(b.startswith("build") for b in bad),
              "one skipped pass flips the page word and counts SLIPS": not any(b.startswith("one") for b in bad)}
    return {"ok": not bad, "checks": checks, "bad": bad, "stock": got["stock"], "build": got["build"]}


PARK_MASTER_TUNE = (2648, 4400)   # the frame's MASTER TUNE word (tenths of a hertz) and what the DN2 sends: 440.0 Hz


def _tuned(frame: bytes) -> bytes:
    """(the 2.0 + v1.12 merge) FRAME with MASTER TUNE at 440.0 Hz where it is 0: the runner's blank frames carry 0, and at 0
    stock's FM TONE and FM DRUM never sounded in step_park (measured: their next note's strike None with park.asm run and
    not run), so their "next note" check compared silence with silence"""
    at, hz = PARK_MASTER_TUNE
    if struct.unpack_from("<H", frame, at)[0]:
        return frame
    return frame[:at] + struct.pack("<H", hz) + frame[at + 2:]


def step_park(init, sound, machines, off=5, second=44, blocks=48) -> dict:
    """Audit F48, trial AB (park.asm): one stock voice, its machine's default sound with a short release: a note at block
    1, its release at OFF, the next note at SECOND; the other fifteen voices MIDI. Each run twice, park.asm run (as the
    unit runs it, after entry_mark) and not run (the image the same: stock as it was). For FM TONE, WAVETONE and FM DRUM:
    the voice is parked once its block after the chain has been under 2^-16 for PARK_BLOCKS blocks with its gate off;
    while parked its block costs what one with sixteen MIDI voices does, to 0.1 % of the voice (2026-12-25; at least 8,000 less until
    then, a figure for the machines before dnfw.stockopt made them cheaper: 11,113 / 8,768 / 8,650 then, 9,537 / 6,576 / 7,679
    since, asleep, every block MIDI's to the instruction); the next note is the unparked one's to 1e-30 and
    sounds from the same block. A held note (no release) is never parked. A trigger with no note bit (masks 38 and 40
    alone, at SECOND - 4) unparks the voice on that block (the frame keeps its machine; the record follows a block later,
    as stock's unpack does for any machine change, and as it does for the note on a parked voice too)."""
    import audit_park_trial as PT

    class Arg:
        pass
    counts, undo = _count_memory()
    nums, bad = {}, []
    try:
        def both(typ, **kw):
            a = Arg()
            a.off, a.second, a.blocks, a.release, a.lock_at = off, second, blocks, 2, -1
            for k, v in kw.items():
                setattr(a, k, v)
            got = {}
            fb = PT.frames(sound, machines, a, typ)

            def tuned(b, fb=fb):
                return _tuned(fb(b))
            for on in (False, True):
                m4.PARK = on
                got[on] = PT.run(init, tuned, blocks, counts)
            m4.PARK = True
            return got[False], got[True]
        def pk(rows, b):
            return max(abs(x) for x in rows[b]["out"])
        ring = {dsp.PARK_R12_LO, dsp.PARK_R12_LO + m4.RX_STRIDE}
        m4.PARK_WROTE.clear()
        a = Arg()
        a.off, a.second, a.blocks, a.release, a.lock_at = off, second, second, 2, -1
        fb = PT.frames(sound, machines, a, 4)
        midi = PT.run(init, lambda b: _tuned(fb(b)), a.blocks, counts)          # (block by block: from block 32 on every block costs more)
        for typ, name in enumerate(("FM TONE", "WAVETONE", "FM DRUM")):
            no, yes = both(typ)
            parked = [r["b"] for r in yes if r["mask"] & 1]
            span = [b for b in parked if parked and b > parked[0]]
            gain = (sum(no[b]["instr"] - yes[b]["instr"] for b in span) // len(span)) if span else 0
            diff = max(max(abs(x - y) for x, y in zip(no[b]["out"], yes[b]["out"])) for b in range(second, blocks))
            strike = [next((b for b in range(second, blocks) if pk(rows, b) > 1e-6), None) for rows in (no, yes)]
            over = max((yes[b]["instr"] - midi[b]["instr"] for b in span), default=0)
            nums[name] = {"parked": [parked[0], parked[-1]] if parked else None, "instructions back": gain,
                          "asleep, most over the same block of MIDI voices": over,
                          "next note's most different sample": diff, "strike": strike}
            if not parked or parked[0] > off + 6 + 3 * 16 or parked[-1] != second - 1:
                bad.append(f"{name}: parked {parked[:1]}..{parked[-1:]} (want from its quiet blocks to {second - 1})")
            if gain <= 0 or not span or over > gain // 1000:
                bad.append(f"{name}: asleep, {over} instructions over the same block of MIDI voices ({gain} back)")
            if diff > 1e-30 or strike[0] != strike[1] or strike[0] is None:
                bad.append(f"{name}: next note differs by {diff:.1e}, strikes {strike}")
        # 2.0: park.asm acts only on R12 in the SPI2 receive ring (dsp.PARK_R12_LO..HI, read from the code, not measured
        # on the DN2). The runner's double-buffer index stays 0 in these runs (measured: only page 0 was written), so the
        # ring's second page gets a run of its own, and upstream's old page (0x2c0000) one more, where nothing may park
        pages = {}
        for base in (dsp.PARK_R12_LO, dsp.PARK_R12_LO + m4.RX_STRIDE, 0x2C0000):
            if base != dsp.PARK_R12_LO:
                m4.PARK_R12_BASE = base
                m4.PARK_WROTE.clear()
                no, yes = both(0)
            pages[base] = {"parked blocks": len([r for r in yes if r["mask"] & 1]),
                           "frames changed at": sorted(hex(r) for r in m4.PARK_WROTE)}
        m4.PARK_R12_BASE = dsp.PARK_R12_LO
        nums["R12"] = {hex(k): v for k, v in pages.items()}
        for base in sorted(ring):
            if not pages[base]["parked blocks"] or pages[base]["frames changed at"] != [hex(base)]:
                bad.append(f"ring: with R12 at {base:#x} park.asm parked {pages[base]['parked blocks']} blocks, changed "
                           f"frames at {pages[base]['frames changed at']} (want parked blocks, at {base:#x} only)")
        out_ = pages[0x2C0000]
        if out_["parked blocks"] or out_["frames changed at"]:
            bad.append(f"ring: with R12 at 0x2c0000 park.asm parked {out_['parked blocks']} blocks, changed frames at "
                       f"{out_['frames changed at']} (want none)")
        no, yes = both(0, off=-1)
        held = [r["b"] for r in yes if r["mask"] & 1]
        nums["held"] = len(held)
        if held:
            bad.append(f"a held note was parked at blocks {held[:4]}")
        no, yes = both(0, lock_at=second - 4)
        k = {r["b"]: r["mask"] & 1 for r in yes}
        t = {r["b"]: r["type"] for r in yes}
        nums["trigless"] = {"parked": [k.get(second - 5), k.get(second - 4)], "record": [t.get(second - 4), t.get(second - 3)]}
        # the unpack's record follows the frame's machine one block later, as for any machine change (and as for the
        # note on a parked voice, whose sound is the same all the same): parked until the trigger's block, then MIDI no more
        if k.get(second - 5) != 1 or k.get(second - 4) != 0 or t.get(second - 3) != 0:
            bad.append(f"a trigger with no note: parked {k.get(second - 5)}, {k.get(second - 4)} (want 1, then 0), "
                       f"the record's machine a block on {t.get(second - 3)} (want 0)")
    finally:
        undo()
        m4.PARK = True
        m4.PARK_R12_BASE = dsp.PARK_R12_LO
    checks = {"FM TONE, WAVETONE, FM DRUM: parked once quiet, and then no dearer than a MIDI voice": not any(
                  not b.startswith("ring") and ("parked" in b or "instructions" in b) for b in bad),
              "their next note is the unparked one's (1e-30) and strikes on the same block": not any("next note" in b for b in bad),
              "a held note is never parked": not any("held" in b for b in bad),
              "a trigger with no note bit unparks the voice on its block": not any("trigger" in b for b in bad),
              "it parks only with R12 in the SPI2 receive ring, from both frame pages (emulator; not measured on the DN2)":
                  not any(b.startswith("ring") for b in bad)}
    return {"ok": not bad, "checks": checks, "bad": bad, "numbers": nums}


def step_lockout(dk, snap, m2mach, stock, sound, machines, change=12, blocks=36) -> dict:
    """v1.06 (stability audit F29, F27): six ONESHOT voices ringing, four PERC tracks struck every 8 blocks, their
    machine changed from TRX-BD to TRX-SD at block CHANGE (the auditor's scripts/audit_locked_out.py). With each
    machine's worst block as the floor of its expected cost (dnfw.perc.costs), every PERC track runs within 8 blocks
    of the change and on at least a quarter of the blocks after. The control: the same build with every word of the
    table at FLOOR fails that (v1.05 never ran the tracks again, as the audit found; with the pending change they
    run about one block in twenty-four)."""
    import audit_locked_out as LO
    import audit_reserve as A
    import guard_scene_checks as GS
    GS.selftest()
    from dnfw.perc import costs as PC
    A.MNM_T = ()
    perc = LO.PERC
    counts, undo = _count_memory()
    got, left, real = {}, {}, PC.table_bytes
    try:
        for label, table in (("build", real()),):
            PC.table_bytes = lambda table=table: table
            try:
                img = Image(dk, _preloaded(dsp.section7(stock)))
            finally:
                PC.table_bytes = real
            init = init_on(snap, m2mach, img, warm=True)
            init._cache = {}
            # v1.06b (audit F31): a heavy machine too (TRX-CY): v1.06 expected every block of it at its table worst
            # x 1.25 for good and never ran it beside six ringing samples
            for after_m in (("TRX-SD", "TRX-CY") if label == "build" else ()):
                rows = A.run(init, LO.frames(sound, machines, 6, change, "TRX-BD", after_m), blocks, counts, GS.LOCKOUT_EXTRA)
                ran = {t: [x["b"] for i, x in enumerate(rows)
                           if not i or x["cost"][t] != rows[i - 1]["cost"][t] - (rows[i - 1]["cost"][t] >> 2)] for t in perc}
                got[label if after_m == "TRX-SD" else "heavy"] = {t + 1: [b for b in ran[t] if b >= change] for t in perc}
                left[after_m] = rows[-1]["skips"] - rows[0]["skips"]
            del init, img
            gc.collect()
    finally:
        undo()
    # v1.06b (audit F31): the slot's own record replaced v1.05's FLOOR and v1.06's table worst as the floor of what a
    # voice is expected to cost, so the old in-step control (the table at FLOOR) no longer locks a track out. The
    # negative control is the v1.06 build (stab/tablefloor 59642e30): there the heavy change runs once, on its
    # reset block, and never again (1 block on every track, 2026-12-15, notes/WORKLOG-2026-12-15.md).
    checks = GS.lockout(got, left, change, blocks)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {**{k: {t: (len(r), r[0] if r else None) for t, r in v.items()} for k, v in got.items()},
                        "voice-blocks left out": left}}


def step_scenes(dk, stock, sound, machines, blocks=60) -> dict:
    """v1.07 (stability audit pass 11; the auditor's scripts/audit_guard_scenes.py): three scenes a kit can make.
    F31: one VO-6 track beside six ringing ONESHOT voices must play every note (v1.06 never ran it).
    F34: four TRX-CH tracks, six ringing samples and the loader's VERIFY of 20,000 words with a packet every block:
    no sample is ended (v1.05 ended five of six).
    F33: eight ONESHOT loops of one length wrapping on the same block beside four TRX-CH tracks: no loop is ended.
    F32 (v1.08, trial D): four ringing TRX-BD tracks become TRX-SD at block 12 with no note, beside six samples: no
    block of theirs is left out (the change is charged at the note). Its negative control is v1.07 STEADY.
    F36 (v1.09, trial T): the loader's real sequence for a 64 KB chunk, from block 10 over 235 blocks (the auditor's scene), beside six and
    eight ringing samples: no sample ended or left out. Its negative control is v1.08 CHANGE.
    F40 (v1.10, trial W): eight ringing sample tracks struck again at block 24 and 48 beside a TRX-BD, 72 blocks: every
    new note begins within 8 blocks (owed, not lost). Its negative control is v1.09 LINK.
    F51 (audit trial AA): a note owed on one machine is not struck on the next. Three cases of 40 blocks: tracks whose note
    was left out on block 25 become another machine at block 26 with no note (sample to TRX-BD; eight TRX-BD tracks, their
    only note on block 25, to ONESHOT, then to DPRO-DENS); each changed track that had a note owed then stays silent (its
    buffer as PERC leaves it, or its sample voice), and each case has one at least. Its negative control is v1.10 OWED.
    The cases and their loads, the verdicts of F40 and F51 and their controls' numbers: scripts/guard_scene_checks.py.
    A sample is ended when its voice's `on` word is 0 by the end (audit F36); the sample voice-blocks left out are capped too. The negative controls are the
    released v1.05 (F33, F34) and the v1.06 build (F31), run 2026-12-15 (bench notes/WORKLOG-2026-12-15.md)."""
    import tempfile as _tf
    import audit_reserve as A
    import audit_guard_scenes as S
    import guard_scene_checks as GS
    GS.selftest()
    a0 = argparse.Namespace(blocks=blocks, quiet=True)
    cases = GS.CASES
    m4.unpack_call = S.keep_smp
    img = Image(dk, _preloaded(dsp.section7(stock)))
    counts, undo = _count_memory()
    got = {}
    try:
        with _tf.TemporaryDirectory(dir=OUT) as tmp:
            snap, mach = snapshot_path(dk, stock, pathlib.Path(tmp))
            init = init_on(snap, mach, img, warm=True)
            for text in cases:
                c = S.case(text, argparse.Namespace(blocks=235, quiet=True) if "load=1" in text
                                else argparse.Namespace(blocks=40, quiet=True) if "become=" in text
                                else argparse.Namespace(blocks=72, quiet=True) if "again=" in text else a0)
                tr, ring, kinds, struck = S.scene(c)
                A.PERC_T, A.MNM_T = tr, ()
                S.SMP_COSTS.clear()
                S.SMP_ON.clear()
                S.SMP_POS.clear()                  # (audit pass 15: report()'s "notes struck again" reads it by block)
                S.BUFS.clear()                     # (audit trial AA, F51: the changed tracks' buffers as PERC leaves them)
                S.WATCH = tuple(int(x) - 1 for x in c.become.split(",") if x)
                S.VDONE.clear()
                S.VERIFY = (c.change, c.verify) if c.verify else None
                S.REC = None
                S.LINK = c.change if c.link else None
                A.RELEASE = c.release or None
                S.LOAD = c.change if c.load else None   # audit F56: the load=1 cases now run the loader (before, never set)
                S.SLIP = c.slip
                S.LINK_SEEN[:] = [0, 0]
                rows = A.run(init, S.frames(sound, machines, kinds, struck, c.scene == "loops"), c.blocks, counts, c.extra)
                res = S.report(rows, tr, ring, struck, c)
                first, last = S.SMP_ON[c.change], S.SMP_ON[-1]
                ended = [t + 1 for t in ring if first[t] and not last[t]]        # audit F36: its `on` word (an ended voice's cost word is about 1,600, never 0)
                got[text] = {"tracks": res["tracks"], "ended": ended,
                             "samples left out": res["sample voice-blocks left out"],
                             "notes struck again": res.get("notes struck again"),     # (audit pass 15: the F40 check reads it)
                             "strikes left out": res.get("sample notes left out on their strike block"),
                             "free blocks": res.get("blocks after the change with room"),
                             "changed tracks": res.get("changed tracks"),             # (audit trial AA: the F51 check reads it)
                             "packets taken": S.LINK_SEEN[0],                         # (audit F56: the loader really ran)
                             "verify answered": bool(S.VDONE) and S.VDONE[-1] != S.VDONE[min(c.change, len(S.VDONE) - 1)]}
    finally:
        undo()
        m4.unpack_call = S.real_call
        S.WATCH, A.RELEASE = (), None
    f31 = got[cases[0]]["tracks"]

    checks = {"F31: one VO-6 beside six ringing samples plays every note": all(v["notes heard"] == v["notes"] for v in f31.values()),
              "F34: the loader's VERIFY with packets ends no ringing sample, 30 sample voice-blocks left out at most (v1.05: 75)":
                  not got[cases[1]]["ended"] and got[cases[1]]["samples left out"] <= 30,
              "F33: eight loops wrapping together: none is ended, 10 sample voice-blocks left out at most (v1.05: 43)":
                  not got[cases[2]]["ended"] and got[cases[2]]["samples left out"] <= 10,
              "F36: the loader's real sequence (133 packets, 6 periods, VERIFY over 64 blocks) beside six, then eight, ringing "
              "samples and four TRX-CH tracks ends none and leaves none out (v1.07 STEADY: ends 2 and 2)":
                  all(not got[c]["ended"] and got[c]["samples left out"] == 0 for c in cases[4:6]),
              "F56: those two cases really run the loader: packets taken and VERIFY answered (before v1.13 they never did)":
                  all(got[c]["packets taken"] > 0 and got[c]["verify answered"] for c in cases[4:6]),
              "F40: eight ringing sample tracks struck again beside a TRX-BD: every new note begins within 8 blocks "
              "(v1.09: tracks 11 and 12 lost at both strikes)":
                  GS.f40(got[cases[6]]),
              "F40's case loads the guard: a note struck again was left out on its own block (else it tests nothing)":
                  GS.f40_loaded(got[cases[6]]),
              "F32: four ringing TRX-BD tracks whose machine becomes TRX-SD with no note, beside six samples, lose no block "
              "(v1.07 STEADY: 1, 2, 3, 3)": all(v["ran"] == v["of"] for v in got[cases[3]]["tracks"].values()),
              "F51: a note owed on one machine is not struck on the next: sample to TRX-BD, TRX-BD to ONESHOT, TRX-BD to "
              "DPRO-DENS (v1.10: TRX-BD hits on tracks 11 and 12; ONESHOT notes on 5 to 8; DPRO-DENS notes on 5 and 6)":
                  all(GS.f51(got[c]) for c in cases[7:10])}
    return {"ok": all(checks.values()), "checks": checks, "numbers": got}


def step_lateguard(dk, snap, m2mach, stock, sound, machines, hit=1.6, blocks=20) -> dict:
    """v1.05 (stability audit F30; the auditor's scripts/audit_late_guard.py): sixteen TRX-CY voices, the runner's
    clock with real start times, one block made HIT frames long at block 12. The guard must not raise LIMIT on the
    block after (a late frame is not a longer frame: PERIOD_MIN..PERIOD_MAX), and no frame may be lost. The control:
    the same build with the band as it was before v1.05 (300,000..3,000,000, patched into the PERC object) raises
    LIMIT after the long block, as the audit measured."""
    import pathlib as _pl
    import tempfile as _tf
    import audit_late_guard as LG
    import guard_scene_checks as GS
    GS.selftest()
    import sharc_waverider_m3 as m3
    from dnfw.image import sharc_object
    work = _pl.Path(_tf.mkdtemp(dir=OUT))

    def enc(v):
        return sharc_object.load_bytes(m3._selas_line(f"R10 = {v:#x};", work)[0])
    real = dsp.objects
    swap = {enc(600_000): enc(300_000), enc(733_000): enc(3_000_000)}
    counts, undo = _count_memory()
    got = {}
    try:
        for label in ("build", "control"):
            if label == "control":
                def patched():
                    o = dict(real())
                    for a, b in swap.items():
                        assert o["perc"].count(a) == 1, "the band's constants are not in the PERC object once each"
                        o["perc"] = o["perc"].replace(a, b)
                    return o
                dsp.objects = patched
            try:
                img = Image(dk, _preloaded(dsp.section7(stock)))
            finally:
                dsp.objects = real
            init = init_on(snap, m2mach, img, warm=True)
            init._cache = {}
            rows = LG.run(init, LG.frames(sound, machines, 16), blocks, counts, hit, False, GS.EXTRA)
            at = LG.HIT_AT
            got[label] = {"limit_at_hit": rows[at]["limit"], "limit_after": rows[at + 1]["limit"],
                          "lost": rows[-1]["lost"], "period_after": round(rows[at + 1]["period"], 3),
                          "left_out": rows[-1]["skips"] - rows[0]["skips"]}
            del init, img
            gc.collect()
    finally:
        undo()
    b, c = got["build"], got["control"]
    checks = {f"one block of {hit} frames: LIMIT not raised after it, no frame lost": b["limit_after"] <= b["limit_at_hit"] and b["lost"] == 0,
              "the control (the band before v1.05) raises LIMIT after the long block": c["limit_after"] > c["limit_at_hit"],
              "the case loads the guard: it left a voice out (else it tests nothing)": b["left_out"] > 0}
    return {"ok": all(checks.values()), "checks": checks, "numbers": got}


def step_mtune(init, sound, machines, blocks=6) -> dict:
    """v0.96 (Q-D-5): MASTER TUNE. Every Monomachine machine plays note 64 on track 0 with the frame's master
    tune word (2648) at 0 (the runner's frames), 4400 (440.0 Hz), 4320 (432.0) and 4399 (439.9). Its voice's
    pitch word must be the note at 0 and 4400, the note + 12 log2(w / 4400) at the others (within 1e-4
    semitones, 0.01 cent), and the audio at 432 must differ from the audio at 440 (at 0 equal to it). The
    model's agreement is reported, not checked: in these first blocks PERC's tables are still filling and the
    model copies the DSP. Control (2026-12-10): the pre-fix objects fail it for every machine (pitch 64.0 at
    every setting)."""
    from dnfw.mnm import machines as MMx
    from dnfw.perc import program as PPm
    note = 0x4000
    from dnfw.mnm import core as MNC
    pitch_at = PERC_L.md.state + 4 * MNC.VW["pitch"]
    res, nums = {}, {}
    for k, name in enumerate(MMx.NAMES):
        typ = MMx.TYPES[k]
        got, outs, agree = {}, {}, {}
        for w in (0, 4400, 4320, 4399):
            def fb(b, w=w):
                f = base_frame(sound, machines, t0=typ, overrides=mnm_words(k), trigger=(b == 1))
                f.header(FR.NOTE, 0, note)
                f.put(0xA58, w)
                return f.to_bytes()
            rr = run_blocks(init, fb, blocks)
            st = rr.get("state")
            got[w] = V.bits_f32(m2.word(st.state, pitch_at) or 0) if st is not None else None
            outs[w] = [x for blk in rr["buffers"][2:] for x in blk[0]] if rr["ok"] else None
            # reported only: in these first blocks PERC's tables are still filling, when the model copies the DSP
            agree[w] = [sum(1 for blk in rr["perc"] if 0 in blk and blk[0]["model_steps"]),
                        all(v["out_mismatches"] == 0 for blk in rr["perc"] for v in blk.values())] if rr["ok"] else None
            rr.pop("state", None)
        want = {w: 64.0 + PPm.master_tune_semitones(w) for w in got}
        ok = all(got[w] is not None and abs(got[w] - want[w]) < 1e-4 for w in got)
        moved = outs[4400] is not None and outs[4320] is not None and outs[4400] != outs[4320]
        same0 = outs[0] is not None and outs[0] == outs[4400]
        nums[name] = {"pitch": {w: got[w] and round(got[w], 6) for w in got}, "model_agrees": agree}
        res[f"{name}: the pitch follows MASTER TUNE (0 and 440.0 = the note, 432.0 and 439.9 offset exactly); "
            f"the audio at 432 differs, at 0 is 440's"] = ok and moved and same0
        print(f"    {name}: {nums[name]}", flush=True)
    return {"ok": all(res.values()), "checks": res, "numbers": nums}


def step_chords(init, sound, machines, need=4, cold=None) -> dict:
    """v0.36 (the owner and misterairplane: two voices at most on a Monomachine track, the
    oldest silenced). A chord: four notes of one Monomachine machine at once (four tracks,
    one note each, as dynamic allocation spreads a chord), held 24 blocks, for each machine,
    on the memory-cost clock (step 3s scenario F's: cycles = instructions + S x (4 L2 + 10
    DDR), EMUCLK moved by it, so the frame guard decides as on the unit). Counts the voices
    sounding in each block after the attack; NEED of them for every machine but DDRW
    (reported: its cost is the tables in DDR). Our voices done by 0.8 of the frame,
    everything finite.

    v0.38: then the sample machines in chords (step_smp_chords, on COLD: the cold init, as
    the standalone check that passed on v0.37 ran)."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    P = 666_667
    sites = _voice_clock_sites()
    counts, undo_counts = _count_memory()
    S = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    notes = (0x3C00, 0x4000, 0x4300, 0x4800)      # C, E, G, C
    res, nums = {}, {}
    only = [x for x in os.environ.get("DNFW_CHORDS_ONLY", "").split(",") if x]   # (a quicker look at some)
    try:
        for name in [n for n in MMx.NAMES if not only or n in only]:
            k = MMx.NAMES.index(name)
            typ = MMx.TYPES[k]
            b_now = {"b": 0}
            hist_of, last_hist = [None], [None]

            def cycles(r):
                return int(getattr(r, "steps_n", 0) + S * (4 * counts["L2"] + 10 * counts["DDR"]))

            def clock(r):
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

            def at_dispatch(r):
                for x in ("L1", "L2", "DDR"):
                    counts[x] = 0
                counts["on"] = True
                counts["hist"] = {} if b_now["b"] == 12 else None    # one sustained block's DDR pages
                if b_now["b"] == 13:
                    hist_of[0] = dict(last_hist[0] or {})
                last_hist[0] = counts["hist"] if b_now["b"] == 12 else last_hist[0]

            trace = []

            def at_perc(r):
                base = (b_now["b"] + 1) * P
                if b_now["b"] <= 8:                 # the guard's view of the attack, for the numbers
                    trace.append({"b": b_now["b"], "limit": m2.word(r.state, G.LIMIT),
                                  "cost": [m2.word(r.state, G.COST_PERC + 4 * t) for t in range(4)],
                                  "skips": m2.word(r.state, G.SKIPS)})
                m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
            hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
            hooks.update({x: clock for x in sites})

            def fb(b, typ=typ, k=k):
                b_now["b"] = b
                f = base_frame(sound, machines, t0=typ, overrides=mnm_words(k), trigger=False,
                               others={t: typ for t in range(1, 4)})
                for t in range(4):
                    for slot, w in mnm_words(k).items():
                        f.param(t, slot, w)
                    f.header(FR.NOTE, t, notes[t])
                    if b == 1:
                        f.trigger(t)
                return f.to_bytes()
            rr = run_blocks(init, fb, 24, extra_hooks=hooks)
            st = rr.get("state")
            end = mark0 = None
            if rr["ok"]:
                end, mark0 = m2.word(st.state, G.OURS_END), m2.word(st.state, G.MARK0)
            rr.pop("state", None)
            sounding = []
            for b in range(4, len(rr.get("perc", []))):
                blk = rr["perc"][b]
                sounding.append(sum(1 for t in range(4) if t in blk and V.peak(blk[t]["out"]) > 1e-4))
            fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
            over = ((end - mark0) & 0xFFFFFFFF) / P if end is not None else None
            top = sorted((hist_of[0] or {}).items(), key=lambda kv: -kv[1])[:6]
            nums[name] = {"ddr_pages_top": [(f"{pg << 12:#010x}", n) for pg, n in top],
                          "sounding_min": min(sounding) if sounding else 0,
                          "sounding_mean": round(sum(sounding) / max(len(sounding), 1), 2),
                          "our_end_over_P": over and round(over, 3)}
            print(f"    {name}: {nums[name]}", flush=True)
            want = need if name != "DPRO-DDRW" else 3      # (v0.37: DDRW skips its zero-weight level: three fit)
            flicker = any(b2 > a2 for a2, b2 in zip(sounding, sounding[1:]))    # a dropped voice back with no note
            nums[name]["flicker"] = flicker
            nums[name]["guard_attack"] = trace
            res[f"{name}: at least {want} of the chord's 4 voices sound in every block, a voice left out stays "
                f"out until its next note (no flicker), done by 0.8 of the frame, finite"] = (
                rr["ok"] and fin and over is not None and over <= 0.8 and not flicker
                and nums[name]["sounding_min"] >= want)
    finally:
        counts["hist"] = None
        undo_counts()
    # v0.38: the sample machines in chords (after the memory counters are undone: they run as
    # the standalone check did, without the cost clock)
    sres, snums = step_smp_chords(cold if cold is not None else init, sound, machines, only=only)
    res.update(sres)
    nums.update(snums)
    return {"ok": all(res.values()), "checks": res, "numbers": nums}


def step_notestart(init, sound, machines) -> dict:
    """2026-11-09 (the User: PLAITS sequenced with voice rotation silent, CPU; Optimist's
    perf(notestart), its bench scenario 18). Each Monomachine machine, and PLAITS at each MODL
    engine, on voice 1: type 0 at block 0, the machine from block 1 with a note (a voice
    changing machine, as rotation does), a second note on the same voice at block 6. On the
    memory-cost clock, each block's cost of that voice as the guard measures it (its cost
    word at the next PERC entry): the start block, the steady blocks after it, the second
    note's block. -> numbers only (ok: every run ran)."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    from dnfw.engines.plaits import plaits as PLT
    P = 666_667
    sites = _voice_clock_sites()
    counts, undo_counts = _count_memory()
    S = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    cases = [("SOPHIE", None), ("TB303", None)] + [("PLAITS", m) for m in range(PLT.N_MODELS) if PLT.MODELS[m]]
    only = [x for x in os.environ.get("DNFW_NOTESTART_ONLY", "").split(",") if x]
    nums, ok = {}, True
    try:
        for name, m in cases:
            label = name if m is None else f"PLAITS {PLT.MODELS[m]}"
            if only and label not in only and name not in only:
                continue
            k = MMx.NAMES.index(name)
            typ = MMx.TYPES[k]
            knobs = None
            if m is not None:
                knobs = list(MMx.DEFAULTS[name])
                knobs[PLT.MODL_K] = PLT.knob_of(m)
            words = mnm_words(k, knobs)
            b_now = {"b": 0}
            costs, ours = [], []

            def cycles(r):
                return int(getattr(r, "steps_n", 0) + S * (4 * counts["L2"] + 10 * counts["DDR"]))

            def clock(r):
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

            def at_dispatch(r):
                for x in ("L1", "L2", "DDR"):
                    counts[x] = 0
                counts["on"] = True

            def at_perc(r):
                base = (b_now["b"] + 1) * P
                costs.append(m2.word(r.state, G.COST_PERC + 4 * 1))
                ours.append((m2.word(r.state, G.OURS_END) - m2.word(r.state, G.MARK)) & 0xFFFFFFFF)   # the last block's
                m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
            hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
            hooks.update({x: clock for x in sites})

            def fb(b, typ=typ, words=words):
                b_now["b"] = b
                f = base_frame(sound, machines, t0=0, trigger=False, others={1: typ if b >= 1 else 0})
                for slot, w in words.items():
                    f.param(1, slot, w)
                f.header(FR.NOTE, 1, 0x3C00)
                if b in (1, 6):
                    f.trigger(1, masks=(34, 38))
                return f.to_bytes()
            rr = run_blocks(init, fb, 10, extra_hooks=hooks)
            ok = ok and rr["ok"]
            rr.pop("state", None)
            per = costs[1:]                       # per[b] = block b's cost (read at block b + 1's entry)
            our = ours[1:]                        # our[b] = our voices' time in block b (entry to end)
            nums[label] = {"start": per[1] if len(per) > 1 else None,
                           "next": per[2:5], "second_note": per[6] if len(per) > 6 else None,
                           "steady": per[7:9], "all": per, "ours": our}
            print(f"    {label:12s} cost words: start {nums[label]['start']}  next {nums[label]['next']}  "
                  f"2nd note {nums[label]['second_note']}  steady {nums[label]['steady']}", flush=True)
            print(f"    {'':12s} our time:   blocks 0..9 {our}", flush=True)
    finally:
        undo_counts()
    return {"ok": ok, "checks": {"every note-start run ran": ok}, "numbers": nums}


REST_BLOCKS, REST_RELEASE = 100, 0x0800


def step_rests(init, sound, machines, names=("PLAITS", "SOPHIE")) -> dict:
    """2026-11-09 (Plaits has no LPG here: its engine sounds on after a note-off, the DN2's amp
    ends it). One note on voice 1, note-off at block 4, the amp's release short (frame index 85
    = REST_RELEASE): the voice must stop costing (rest: dnfw.perc.program MNM_QUIET_BLOCKS after
    its amp output fell under MNM_QUIET_LEVEL) within REST_BLOCKS. On the memory-cost clock: the
    voice's cost word each block, the block its amp output went quiet, the block it rested."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    P = 666_667
    sites = _voice_clock_sites()
    counts, undo_counts = _count_memory()
    S = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    res, nums = {}, {}
    try:
        for name in names:
            k = MMx.NAMES.index(name)
            typ = MMx.TYPES[k]
            b_now = {"b": 0}
            costs = []

            def cycles(r):
                return int(getattr(r, "steps_n", 0) + S * (4 * counts["L2"] + 10 * counts["DDR"]))

            def clock(r):
                r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

            def at_dispatch(r):
                for x in ("L1", "L2", "DDR"):
                    counts[x] = 0
                counts["on"] = True

            def at_perc(r):
                base = (b_now["b"] + 1) * P
                costs.append(m2.word(r.state, G.COST_PERC + 4 * 1))
                m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
            hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
            hooks.update({x: clock for x in sites})

            def fb(b, typ=typ, k=k):
                b_now["b"] = b
                f = base_frame(sound, machines, t0=0, trigger=False, others={1: typ})
                for slot, w in mnm_words(k).items():
                    f.param(1, slot, w)
                f.param(1, 85, REST_RELEASE)
                f.header(FR.NOTE, 1, 0x3C00)
                if b == 1:
                    f.trigger(1, masks=(34, 38))
                if b == 4:
                    f.trigger(1, masks=(36, 40))
                return f.to_bytes()
            rr = run_blocks(init, fb, REST_BLOCKS, extra_hooks=hooks)
            rr.pop("state", None)
            per = costs[1:]
            amp = [max((abs(x) for x in blk[1]), default=0.0) for blk in rr.get("buffers", [])]
            quiet = next((b for b in range(5, len(amp)) if all(a < 2.0 ** -16 for a in amp[b:])), None)
            steady = max(per[2:4]) if len(per) > 4 else 0
            rested = next((b for b in range(5, len(per)) if all(c < steady / 2 for c in per[b:])), None)
            nums[name] = {"amp_quiet_from": quiet, "rested_from": rested, "costs": per}
            print(f"    {name}: amp quiet from block {quiet}, rested (cost < half its steady {steady}) from "
                  f"block {rested}; costs {per[:6]} .. {per[-4:]}", flush=True)
            res[f"{name}: after a note-off and the amp's release, the voice rests (stops costing) within "
                f"{REST_BLOCKS} blocks"] = rr["ok"] and rested is not None
    finally:
        undo_counts()
    return {"ok": all(res.values()), "checks": res, "numbers": nums}


ROTATE_VOICES, ROTATE_EVERY, ROTATE_NOTES, ROTATE_GATE = 4, 6, 8, 3


def step_rotate(init, sound, machines, names=("PLAITS", "PLAITS:PART", "SOPHIE", "TB303")) -> dict:
    """2026-11-09 (the User, build b4: PLAITS silent when sequenced with voice rotation, LEV
    showing CPU; locked to one voice it plays). One track's notes, each on the next voice
    (ROTATE_VOICES of them, a note every ROTATE_EVERY blocks, ROTATE_NOTES notes), as the
    DN2's allocation rotates a sequenced track: a voice is type 0 until its first note, the
    machine's type from then on (measured in the ColdFire's frames, dn2mk2-scratch/seq). Two
    gates: LEN finite (note-off ROTATE_GATE blocks after the note: masks 36 and 40) and LEN
    INF (no note-off). On the memory-cost clock (step 3k's), so the frame guard decides as on
    the unit. Each note must sound from its first block to the next note (no voice of a
    single track refused for time), our voices done by 0.8 of the frame, everything finite.
    -> checks, and per machine and gate the guard's view (LIMIT, each slot's cost, skips)."""
    from dnfw.perc import guard as G
    from dnfw.mnm import machines as MMx
    P = 666_667
    sites = _voice_clock_sites()
    counts, undo_counts = _count_memory()
    S = float(os.environ.get("DNFW_MEM_SCALE", "0.9"))
    only = [x for x in os.environ.get("DNFW_ROTATE_ONLY", "").split(",") if x]
    blocks = 2 + ROTATE_EVERY * ROTATE_NOTES
    res, nums = {}, {}
    try:
        for name in [n for n in names if not only or n in only]:
            base_name, _, eng = name.partition(":")
            k = MMx.NAMES.index(base_name)
            typ = MMx.TYPES[k]
            knobs = None
            if eng:                                  # PLAITS at one MODL engine
                from dnfw.engines.plaits import plaits as PLT
                knobs = list(MMx.DEFAULTS[base_name])
                knobs[PLT.MODL_K] = PLT.knob_of(PLT.MODELS.index(eng))
            words = mnm_words(k, knobs)
            # PART / STRG defer their DDR clear (dnfw.engines.plaits.plk): four / two blocks silent on a voice
            # starting the engine
            late = 1 + {"PART": 4, "STRG": 2}.get(eng, 0)
            for gate in ("finite", "inf"):
                b_now = {"b": 0}
                trace = []

                def cycles(r):
                    return int(getattr(r, "steps_n", 0) + S * (4 * counts["L2"] + 10 * counts["DDR"]))

                def clock(r):
                    r.state.uregs[fx.UREG_CODES["R8"]] = fx.Const(((b_now["b"] + 1) * P + cycles(r)) & 0xFFFFFFFF)

                def at_dispatch(r):
                    for x in ("L1", "L2", "DDR"):
                        counts[x] = 0
                    counts["on"] = True

                def at_perc(r):
                    base = (b_now["b"] + 1) * P
                    trace.append({"b": b_now["b"], "limit": m2.word(r.state, G.LIMIT),
                                  "cost": [m2.word(r.state, G.COST_PERC + 4 * t) for t in range(ROTATE_VOICES)],
                                  "skips": m2.word(r.state, G.SKIPS), "at_entry": cycles(r)})
                    m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
                    m2.poke(r.state, G.MARK, (base + cycles(r)) & 0xFFFFFFFF)
                hooks = {dsp.PERC_SW: at_perc, m3.DISPATCH: at_dispatch}
                hooks.update({x: clock for x in sites})

                def fb(b, typ=typ, words=words, gate=gate):
                    b_now["b"] = b
                    n_on = (b - 1) // ROTATE_EVERY if b >= 1 else -1      # the notes struck so far - 1
                    used = {(j % ROTATE_VOICES) for j in range(n_on + 1)}
                    # a voice is on the machine from its first note (before: the frame's default, as
                    # step 3k leaves its other tracks; a type-0 voice with no sound renders non-finite here)
                    f = base_frame(sound, machines, t0=typ, overrides=words, trigger=False,
                                   others={t: typ for t in range(1, ROTATE_VOICES) if t in used})
                    for t in range(ROTATE_VOICES):
                        if t in used:                   # a voice holds the machine's words once it is on it
                            for slot, w in words.items():
                                f.param(t, slot, w)
                        f.header(FR.NOTE, t, 0x3C00)
                    if b >= 1 and (b - 1) % ROTATE_EVERY == 0 and n_on < ROTATE_NOTES:
                        f.trigger(n_on % ROTATE_VOICES, masks=(34, 38))
                    if gate == "finite" and b >= 1 + ROTATE_GATE and (b - 1 - ROTATE_GATE) % ROTATE_EVERY == 0:
                        f.trigger(((b - 1 - ROTATE_GATE) // ROTATE_EVERY) % ROTATE_VOICES, masks=(36, 40))
                    return f.to_bytes()
                rr = run_blocks(init, fb, blocks, extra_hooks=hooks)
                st = rr.get("state")
                end = mark0 = None
                if rr["ok"]:
                    end, mark0 = m2.word(st.state, G.OURS_END), m2.word(st.state, G.MARK0)
                rr.pop("state", None)
                heard = []                          # per note: its voice sounding, each block to the next note
                for j in range(ROTATE_NOTES):
                    t = j % ROTATE_VOICES
                    b0 = 1 + j * ROTATE_EVERY
                    heard.append([int(t in rr["perc"][b] and V.peak(rr["perc"][b][t]["out"]) > 1e-4)
                                  for b in range(b0, min(b0 + ROTATE_EVERY, len(rr.get("perc", []))))])
                fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
                over = ((end - mark0) & 0xFFFFFFFF) / P if end is not None else None
                key = f"{name} {gate}"
                bad = sorted({t for blk in rr.get("buffers", []) for t in range(16)
                              if not all(math.isfinite(x) for x in blk[t])})
                nums[key] = {"heard": heard, "our_end_over_P": over and round(over, 3), "run_ok": rr["ok"],
                             "halt": rr.get("halt"), "nonfinite_tracks": bad,
                             "skips": trace[-1]["skips"] if trace else None,
                             "guard": [{**g, "limit": g["limit"]} for g in trace]}
                print(f"    {key}: heard {heard} skips {nums[key]['skips']} end/P {nums[key]['our_end_over_P']} "
                      f"run ok {rr['ok']} halt {rr.get('halt')} non-finite tracks {bad}", flush=True)
                for g in trace:
                    print(f"      b{g['b']:2d} limit {g['limit']:7d} entry {g['at_entry']:7d} costs {g['cost']} "
                          f"skips {g['skips']}", flush=True)
                # a voice's first block on a new machine is silent for every machine (its change
                # block; SOPHIE's too, which the unit plays): each note heard from its second block
                res[f"{name}, LEN {gate}: every rotated note sounds from its second block (a voice starting PART / STRG: "
                    f"after its deferred clear) to the next note (the newest note never refused; older voices may be left out "
                    f"for time, counted), done by 0.8 of the frame, finite"] = (
                    rr["ok"] and fin and over is not None and over <= 0.8
                    and all(len(h) > late and all(h[late if j < ROTATE_VOICES else 1:]) for j, h in enumerate(heard)))
    finally:
        undo_counts()
    return {"ok": all(res.values()), "checks": res, "numbers": nums}


# v0.38: SLICE at NOTE plays slice (note - 24) mod slices (from C1). The test BEAT's 16 slices
# are its 16 steps, "K.H.SHH.K.HKS.HH" (src/dnfw/sampler/live.py): slices 0, 2, 4, 8 are kick,
# hat, snare, kick, none of them a rest
SMP_CHORD_SLICES = (0, 2, 4, 8)


def step_smp_chords(init, sound, machines, blocks=12, only=()) -> tuple[dict, dict]:
    """v0.38: sample machines in chords. Four voice slots of one sample machine at once (four
    tracks, one note each, as the DN2's allocation spreads a chord), triggered together, BLOCKS
    blocks. ONESHOT and WERP on SAMP 4 at notes C E G C; SLICE (SLCE NOTE) on BEAT, slices 0,
    2, 4, 8 by notes (24 + k) << 8. For each: every voice sounds in every block after the
    attack, the DSP equals its model (smp_exact: no output or state mismatch), everything
    finite; ONESHOT's and WERP's voices pairwise distinct (their own notes); SLICE's each equal
    to its slice played alone. -> (checks, numbers)"""
    notes = (0x3C00, 0x4000, 0x4300, 0x4800)      # C, E, G, C
    slice_notes = tuple((24 + k) << 8 for k in SMP_CHORD_SLICES)
    cases = {
        "ONESHOT": (SM.TYPE_OF["ONESHOT"], smp_words({SM.SAMP_REC: 4}), notes),
        "WERP": (SM.TYPE_OF["WERP"], smp_words({SM.SAMP_REC: 4}), notes),
        "SLICE": (SM.TYPE_OF["SLICE"], smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 0}), slice_notes),
    }
    res, nums = {}, {}
    for name, (typ, words, nts) in cases.items():
        if only and name not in only:
            continue
        t0 = time.perf_counter()

        def fb(b, typ=typ, words=words, nts=nts):
            f = base_frame(sound, machines, t0=typ, overrides=words, trigger=b == 1,
                           others={t: typ for t in range(1, 4)}, trigger_others=True)
            for t in range(4):
                for slot, w in words.items():
                    f.param(t, slot, w)
                f.header(FR.NOTE, t, nts[t])
            return f.to_bytes()
        rr = run_blocks(init, fb, blocks)
        rr.pop("state", None)
        sounding = [sum(1 for t in range(4) if t in blk and V.peak(blk[t]["out"]) > 1e-4)
                    for blk in rr.get("smp", [])[3:]]
        n, om, sm = smp_exact(rr) if rr["ok"] else (0, -1, -1)
        series = [smp_series(rr, t) for t in range(4)]
        fin = rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"] for t in range(16) for x in blk[t])
        all_sound = bool(sounding) and min(sounding) == 4
        nums[f"smp {name}"] = {"sounding": sounding, "model_blocks": n, "out_mismatches": om,
                               "state_mismatches": sm}
        if name == "SLICE":                 # each voice is its slice as it plays alone (two are kicks)
            alone = []
            for t in range(4):
                def fs(b, typ=typ, words=words, t=t):
                    f = base_frame(sound, machines, t0=typ, overrides=words, trigger=b == 1)
                    f.header(FR.NOTE, 0, slice_notes[t])
                    return f.to_bytes()
                r1 = run_blocks(init, fs, blocks)
                r1.pop("state", None)
                alone.append(series[t] == smp_series(r1, 0))
            nums[f"smp {name}"]["each_as_alone"] = alone
            res[f"{name} (sample, SLCE NOTE): a chord of BEAT's slices {', '.join(map(str, SMP_CHORD_SLICES))} on "
                f"four voices: all four sound in every block after the attack, each is its slice played alone, "
                f"the DSP equals its model, finite"] = bool(rr["ok"] and fin and all_sound and om == 0 and sm == 0
                                                             and all(alone))
        else:
            same = [(i, j) for i in range(4) for j in range(i + 1, 4) if series[i] == series[j]]
            nums[f"smp {name}"]["same_pairs"] = same
            res[f"{name} (sample): a four-note chord (SAMP 4, C E G C) on four voices: all four sound in every "
                f"block after the attack, the voices differ, the DSP equals its model, finite"] = bool(
                    rr["ok"] and fin and all_sound and om == 0 and sm == 0 and not same)
        nums[f"smp {name}"]["seconds"] = round(time.perf_counter() - t0)
        print(f"    smp {name}: {nums[f'smp {name}']}", flush=True)
    return res, nums


def _count_memory():
    """wrap every module's DM read and write: -> (counts dict, undo). Counts by region:
    L1 (the core's own), L2 (0x20000000..), DDR (0x80000000..)"""
    counts = {"L1": 0, "L2": 0, "DDR": 0, "on": False}

    import sys as _s0
    conc = _s0.modules["sharc_core.memory"]._concrete_address

    def region(a):
        a = conc(a)
        if a is None:
            return None
        if a >= 0x80000000:
            h = counts.get("hist")              # v0.36: where in DDR, by 4 KB page, when asked
            if h is not None:
                h[a >> 12] = h.get(a >> 12, 0) + 1
            return "DDR"
        return "L2" if 0x20000000 <= a < 0x20200000 else "L1"
    import sys as _s
    orig_r, orig_w = fx._dm_read, fx._dm_write

    def rd(state, address, width, *a, **k):
        if counts["on"]:
            g = region(address)
            if g:
                counts[g] += 1
        return orig_r(state, address, width, *a, **k)

    def wr(state, address, width, value):
        if counts["on"]:
            g = region(address)
            if g:
                counts[g] += 1
        return orig_w(state, address, width, value)
    patched = []
    for m in list(_s.modules.values()):
        for name, new in (("_dm_read", rd), ("_dm_write", wr)):
            if getattr(m, name, None) in (orig_r, orig_w) and getattr(m, name) is (orig_r if name == "_dm_read" else orig_w):
                patched.append((m, name, getattr(m, name)))
                setattr(m, name, new)

    def undo():
        for m, name, f in patched:
            setattr(m, name, f)
    return counts, undo


def step_idle(init, sound, machines) -> dict:
    """2026-12-09 (the upstream v0.89 IDLE merge): our code's fixed cost a block with nothing sounding, in instructions
    from PERC's entry to PING's (the step cost's "(nothing)" row), per block 4..11 (blocks 0..3 hold one-off fills).
    Upstream measured 14,534 -> 11,413 for the same with a hook on every instruction of ours; this is the figure
    the tree's own two loops (the recorder's source loop, the TDM packet out) are compared by. Not a gate."""
    per, cur = [], {}

    def at_perc(r):
        cur["a"] = r.steps_n

    def at_ping(r):
        per.append(r.steps_n - cur.get("a", r.steps_n))
    rr = run_blocks(init, lambda b: base_frame(sound, machines, trigger=False).to_bytes(), 12,
                    extra_hooks={dsp.PERC_SW: at_perc, dsp.PING_SW: at_ping})
    steady = per[4:12]
    mean = sum(steady) // max(1, len(steady))
    print(f"    idle: per block {per}; blocks 4..11 mean {mean}", flush=True)
    return {"ok": bool(rr["ok"]) and len(steady) == 8, "checks": {"the idle run returned every block": bool(rr["ok"])},
            "numbers": {"per_block": per, "mean_4_11": mean}}


def step_cost(init, sound, machines, only=None) -> dict:
    """v0.33: what each machine costs the DSP, one voice sounding: instructions of our code a
    block, and its memory accesses by region (on the unit an L2 access costs several times an
    instruction, a DDR one about ten: complex-ping's measurements). Six blocks after the note,
    less a run with nothing sounding. Written to the report; docs/design/dsp-load/dsp-cost.md reads it."""
    from dnfw.mnm import machines as MMx
    counts, undo = _count_memory()
    rows = {}

    def measure(name, fb):
        ins = {}

        def at_perc(r):
            ins["a"] = r.steps_n
            counts["on"] = True

        def at_ping(r):
            ins.setdefault("sum", 0)
            ins["sum"] += r.steps_n - ins.get("a", r.steps_n)
            counts["on"] = False
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        rr = run_blocks(init, fb, 8, extra_hooks={dsp.PERC_SW: at_perc, dsp.PING_SW: at_ping})
        n = 8
        rows[name] = {"ok": rr["ok"], "instructions": ins.get("sum", 0) // n,
                      **{k: counts[k] // n for k in ("L1", "L2", "DDR")}}

    # v0.34 (docs/research/coldfire/timing-model.md): the whole block too, nothing sounding -- the stock's
    # unpack, its machines' standing work, the mix -- to calibrate the cost clock against
    # the unit: its silent frame takes about 416,000 cycles (reply word 0, docs/research/sharc/sharc-load.md),
    # 62 % of the 666,667. cycles = instructions + S x (4 L2 + 10 DDR) solved for S
    whole = {}

    def whole_block(name, fb):
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        counts["on"] = True
        rr = run_blocks(init, fb, 4)
        counts["on"] = False
        whole[name] = {"instructions": rr.get("instructions", 0) // 4, **{k: counts[k] // 4 for k in ("L1", "L2", "DDR")}}
    try:
        whole_block("silent", lambda b: base_frame(sound, machines, trigger=False).to_bytes())
        whole_block("fm_tone_note", lambda b: base_frame(sound, machines, t0=0, trigger=b == 1).to_bytes())
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        measure("(nothing)", lambda b: base_frame(sound, machines, trigger=False).to_bytes())
        # v0.43: DNFW_COST_ONLY=mnm measures the Monomachine machines alone (the whole run is 2 h);
        # 2026-11-12: =smp the sample machines alone
        # v0.86: only="smp" the same, for step smpcost (the gate's)
        only = only or os.environ.get("DNFW_COST_ONLY", "")
        for k, name in enumerate(PM.NAMES if only not in ("mnm", "smp") else ()):
            measure(name, (lambda k: lambda b: base_frame(sound, machines, overrides=perc_words(k), trigger=b == 1).to_bytes())(k))
        for k, name in enumerate(MMx.NAMES if only != "smp" else ()):
            def fb(b, k=k):
                f = base_frame(sound, machines, t0=MMx.TYPES[k], trigger=b == 1)
                for slot, w in mnm_words(k).items():
                    f.param(0, slot, w)
                return f.to_bytes()
            measure(name, fb)
        for name in (("ONESHOT", "WERP", "STRETCH", "REPITCH", "GRID", "SLICE") if only != "mnm" else ()):
            measure(name, (lambda ty: lambda b: base_frame(sound, machines, t0=ty, trigger=b == 1,
                                                          overrides=smp_words({SM.SAMP_REC: 4})).to_bytes())(SM.TYPE_OF[name]))
    finally:
        undo()
    base = rows["(nothing)"]
    table = {k: {"instructions": v["instructions"] - base["instructions"], "L1": v["L1"] - base["L1"],
                 "L2": v["L2"] - base["L2"], "DDR": v["DDR"] - base["DDR"],
                 "estimate": (v["instructions"] - base["instructions"]) + 4 * (v["L2"] - base["L2"])
                 + 10 * (v["DDR"] - base["DDR"]), "ok": v["ok"]} for k, v in rows.items() if k != "(nothing)"}
    ok = all(v["ok"] for v in rows.values())
    sil = whole.get("silent", {})
    mem = 4 * sil.get("L2", 0) + 10 * sil.get("DDR", 0)
    scale = round((416_000 - sil.get("instructions", 0)) / mem, 3) if mem else None
    return {"ok": ok, "checks": {"every machine measured (every block returned)": ok},
            "numbers": {"per_voice_block": table, "nothing": base, "whole_block": whole,
                        "unit_silent_cycles": 416_000, "memory_weight_scale": scale}}


def step_costsweep(init, sound, machines) -> dict:
    """December plan, week 1 (2026-12-10): each PERC and Monomachine machine's cost, one voice, over a set of
    knob settings instead of the defaults alone: defaults, every knob at 0, every knob at the top, the
    defaults with every track effect on (PERC), and three seeded random settings. step_cost's measure (8 blocks
    after the note, less a run with nothing sounding). Reported: each machine's worst estimate and the setting
    that made it. A measurement for the budget's floor table, not a pass/fail check."""
    import random
    from dnfw.mnm import machines as MMx
    counts, undo = _count_memory()
    rows = {}
    only = [x for x in os.environ.get("DNFW_SWEEP_ONLY", "").split(",") if x]

    def measure(fb):
        ins = {"blocks": []}

        def at_perc(r):
            ins["a"] = r.steps_n
            ins["l2"], ins["ddr"] = counts["L2"], counts["DDR"]
            counts["on"] = True

        def at_ping(r):
            ins.setdefault("sum", 0)
            d = r.steps_n - ins.get("a", r.steps_n)
            ins["sum"] += d
            counts["on"] = False
            # the audit's F2 (2026-12-11): each block's own estimate, so the worst block is seen, not only the mean
            ins["blocks"].append(d + 4 * (counts["L2"] - ins.get("l2", counts["L2"]))
                                 + 10 * (counts["DDR"] - ins.get("ddr", counts["DDR"])))
        for k in ("L1", "L2", "DDR"):
            counts[k] = 0
        rr = run_blocks(init, fb, 8, extra_hooks={dsp.PERC_SW: at_perc, dsp.PING_SW: at_ping})
        n = 8
        i, l2, ddr = ins.get("sum", 0) // n, counts["L2"] // n, counts["DDR"] // n
        return {"ok": rr["ok"], "instructions": i, "L2": l2, "DDR": ddr, "blocks": ins["blocks"]}

    def est(v, base):
        return (v["instructions"] - base["instructions"]) + 4 * (v["L2"] - base["L2"]) + 10 * (v["DDR"] - base["DDR"])

    def est_worst(v, base):
        """the worst single block less the silent run's mean block (the budget's number, F2)"""
        b0 = base["instructions"] + 4 * base["L2"] + 10 * base["DDR"]
        return max(v["blocks"]) - b0 if v["blocks"] else None
    try:
        base = measure(lambda b: base_frame(sound, machines, trigger=False).to_bytes())
        rng = random.Random(20261210)
        for k, name in enumerate(PM.NAMES):
            if only and name not in only:
                continue
            d = list(PL.defaults(name))
            sets = {"defaults": (d, None), "all 0": ([0.0] * 8, None), "all top": ([1.0] * 8, None),
                    "defaults, effects on": (d, [1.0] * len(PL.FX_OFF))}
            for j in range(3):
                sets[f"random {j}"] = ([rng.random() for _ in range(8)], [rng.random() for _ in range(len(PL.FX_OFF))])
            res, resw = {}, {}
            for label, (pp, fxv) in sets.items():
                v = measure((lambda pp=pp, fxv=fxv: lambda b: base_frame(
                    sound, machines, overrides=perc_words(k, pp, fxv), trigger=b == 1).to_bytes())())
                res[label] = est(v, base) if v["ok"] else None
                resw[label] = est_worst(v, base) if v["ok"] else None
            worst = max((x for x in res.values() if x is not None), default=None)
            rows[name] = {"estimates": res, "worst": worst, "worst_block": max((x for x in resw.values() if x is not None), default=None),
                          "block_estimates": resw,
                          "worst_setting": next((l for l, x in res.items() if x == worst), None)}
            print(f"    {name}: worst {worst} ({rows[name]['worst_setting']}), {res}", flush=True)
        for k, name in enumerate(MMx.NAMES):
            if only and name not in only:
                continue
            d = list(MMx.DEFAULTS[name])
            sets = {"defaults": d, "all 0": [0] * 8, "all top": [127] * 8}
            for j in range(3):
                sets[f"random {j}"] = [rng.randrange(128) for _ in range(8)]
            res, resw = {}, {}
            for label, kn in sets.items():
                def fb(b, kn=kn):
                    f = base_frame(sound, machines, t0=MMx.TYPES[k], trigger=b == 1)
                    for slot, w in mnm_words(k, kn).items():
                        f.param(0, slot, w)
                    return f.to_bytes()
                v = measure(fb)
                res[label] = est(v, base) if v["ok"] else None
                resw[label] = est_worst(v, base) if v["ok"] else None
            worst = max((x for x in res.values() if x is not None), default=None)
            rows[name] = {"estimates": res, "worst": worst, "worst_block": max((x for x in resw.values() if x is not None), default=None),
                          "block_estimates": resw,
                          "worst_setting": next((l for l, x in res.items() if x == worst), None)}
            print(f"    {name}: worst {worst} ({rows[name]['worst_setting']}), {res}", flush=True)
    finally:
        undo()
    ok = all(r["worst"] is not None for r in rows.values())
    return {"ok": ok, "checks": {"every machine measured at every setting": ok}, "numbers": rows}


# v0.86 LEAN (upstream's step, adapted 2026-12-06): the sample voices' cost per voice and block, held. Upstream
# moved the polyphase tables from DDR to L2 (1,253 -> 131 DDR accesses a block); we did that on 2026-11-12, with the
# decimator's four in L1 too, so the bounds are ours, set on this tree (2026-12-06, one voice a block): estimates 9,957 (GRID)
# .. 10,360 (WERP), DDR -24..-23 against the empty run (STRETCH, ours alone: 5,304 and 158); a return of the tables to DDR
# costs about 1,200 DDR accesses a block
SMPCOST_NAMES = ("ONESHOT", "WERP", "STRETCH", "REPITCH", "GRID", "SLICE")
SMPCOST_DDR_MAX = 300
SMPCOST_EST_MAX = 12_000


def step_smpcost(init, sound, machines) -> dict:
    """v0.86: the sample machines' cost, one voice (step_cost's measure, those machines alone),
    each under SMPCOST_DDR_MAX DDR accesses and SMPCOST_EST_MAX estimated cycles a block; fails a return of
    the tables (or anything like them) to DDR"""
    r = step_cost(init, sound, machines, only="smp")
    t = r["numbers"]["per_voice_block"]
    checks = dict(r["checks"])
    checks[f"each sample machine under {SMPCOST_DDR_MAX} DDR accesses a block (v0.85: 1,253)"] = all(
        n in t and t[n]["DDR"] <= SMPCOST_DDR_MAX for n in SMPCOST_NAMES)
    checks[f"each sample machine under {SMPCOST_EST_MAX} estimated cycles a block (v0.85: ~16,600)"] = all(
        n in t and t[n]["estimate"] <= SMPCOST_EST_MAX for n in SMPCOST_NAMES)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {n: t.get(n) for n in SMPCOST_NAMES}}


def step_garbage(init, sound, machines) -> dict:
    """v0.33 (the freeze and silence reports; complex-ping: power-on memory holds garbage, NaN
    common, and one NaN in a feedback state silences the unit): every Machinedrum and
    Monomachine machine started on voice state that is not what a previous note left -- the
    sixteen 1 KB voice slots in L2 and the Monomachine's shared scratch (keys, costs, the
    voice order) filled with 0xFFFFFFFF (NaN) or random words before the first block. Each
    run must return every block (no halt, no stray jump), the machine's track must be
    finite from the note's block on, and PERC's bit-exact to its model (which reads the same
    memory at entry).
    2.1 (2026-12-27): the voice chain's lane table (dnfw.voicechain.live LANES, on since 2026-12-25) lies at the end of
    the Monomachine scratch's span. It is no state: the image loads it (pointers to each lane's stage states) and no code
    writes it (the 2.1.0 clearing's memory maps, 51 SHARC parts: the voice chain reads its words, nothing writes one).
    Filled, every lane pointed at 0xFFFFFFFF, where no note-on clears a filter's state: a NaN that the frame guard's NaN
    fade gain (perc.fresh FADE_G) put in block 0 stayed in every track from then on. It is left as the image put it (its
    words still drawn, so the random fill is word for word what it was); everything else is filled."""
    import random as _r
    from dnfw.mnm import machines as MMx
    from dnfw.voicechain import live as VC
    fills = {"nan": lambda k: 0xFFFFFFFF, "random": (lambda g: lambda k: g.getrandbits(32))(_r.Random(33))}
    spans = [(dsp.MD_STATE_DM, 16 * 1024), (dsp.MNM_SCRATCH_L2, dsp.MNM_SCRATCH_BYTES),
             (dsp.MNM_RENDER_DM, dsp.MNM_RENDER_BYTES)]          # v0.43: the render scratch in L1
    keep = (VC.LANES, VC.LANES + len(VC.lanes_bytes())) if VC.chain_on() else (0, 0)   # (the image's, left as it is)
    res, bad = {}, []

    def filled(fill):
        done = {"n": 0}

        def poke(r):
            if done["n"]:
                return
            done["n"] = 1
            for a, n in spans:
                for k in range(0, n, 4):
                    w = fill(k)                 # (drawn for a kept word too: the random runs' words stay as before)
                    if not keep[0] <= a + k < keep[1]:
                        m2.poke(r.state, a + k, w)
        return {dsp.PERC_SW: poke}

    def finite_from(rr, t, b0=1):
        return rr["ok"] and all(math.isfinite(x) for blk in rr["buffers"][b0:] for x in blk[t])
    for fname, fill in fills.items():
        for g in range((PM.N + 7) // 8):         # the Machinedrum machines, eight tracks a run
            n_g = min(8, PM.N - 8 * g)

            def fb(b, g=g, n_g=n_g):
                f = base_frame(sound, machines, overrides=perc_words(8 * g), trigger=b == 1,
                               others={t: 5 for t in range(1, n_g)}, trigger_others=True)
                for t in range(1, n_g):
                    for slot, w in perc_words(8 * g + t).items():
                        f.param(t, slot, w)
                return f.to_bytes()
            rr = run_blocks(init, fb, 6, extra_hooks=filled(fill))
            ok = rr["ok"] and all(finite_from(rr, t) for t in range(n_g)) and perc_exact(rr)[1:] == (0, 0)
            res[f"{fname}_md{g}"] = {"ok": ok, "halt": rr.get("halt")}
            if not ok:
                bad.append(f"{fname}_md{g}")
        for k, name in enumerate(MMx.NAMES):    # each Monomachine machine, beside a PERC voice
            def fb(b, k=k):
                f = base_frame(sound, machines, t0=MMx.TYPES[k], trigger=b == 1, others={1: 5}, trigger_others=True)
                for slot, w in mnm_words(k).items():
                    f.param(0, slot, w)
                for slot, w in perc_words(0).items():
                    f.param(1, slot, w)
                return f.to_bytes()
            rr = run_blocks(init, fb, 6, extra_hooks=filled(fill))
            ok = rr["ok"] and finite_from(rr, 0) and finite_from(rr, 1)
            res[f"{fname}_{name}"] = {"ok": ok, "halt": rr.get("halt")}
            if not ok:
                bad.append(f"{fname}_{name}")
        print(f"    garbage {fname}: {len([k for k in res if k.startswith(fname)])} runs", flush=True)
    checks = {"every Machinedrum and Monomachine machine, started on NaN or random voice state and "
              "scratch: every block returns, its track finite, PERC bit-exact": not bad}
    return {"ok": not bad, "checks": checks, "numbers": {"failing": bad, "runs": res}}


def para_row_halves(live: bool) -> list[int]:
    """2026-12-14: the 12 row halfwords pv_out (csrc/para/one.c) writes into a PARA engine voice's frame words
    para.ROW_SLOT.. every frame: a held one-note chord (the voice's own note 60, place 0 sounding, seq 1) when LIVE,
    else twelve zeros (no chord, no place ever used). pv_out runs after the LFOs, the routes and the slides
    (csrc/modulation/hooks.S mod_eval; gate step pararow), so a CC, a lock, an LFO or a route never reaches them"""
    from dnfw.engines.analog2 import para as PA
    hw = [0] * (2 * PA.row_words())
    if live:
        hw[0] = 0x8000 | (1 << 8) | 60
        hw[1] = 0x100 | PA.P_SOUND | PA.P_USED | (1 << 12)
    return hw


def step_slotedge(init, sound, machines) -> dict:
    """v0.99 (Q-D-17's MIDI lead, 2026-12-12: distortion that survives a reboot and only comes with heavy CC
    traffic). Our machines read WaveTone's records in the machine page's slots 25..64; a CC or NRPN reaching any
    of them writes it with no UI in the way, and the value is saved with the project. Every slot of the page is
    set to each edge word a 16-bit slot can hold (0, 0x7F00, 0x7FFF, 0x8000, 0xFFFF) for every Machinedrum and
    Monomachine machine, a note on block 1: every block must return, the track stay finite and under 8.0 (no
    blown voice); then, from block 5, the machine's own defaults and a new note on block 6: finite and under
    8.0 again (nothing the edge values left behind).
    2026-12-14 (the up099 merge): on ANALOG 2 and JUNO (para.ENGINES) the words 50..61 are the PARA row, which
    csrc/para/one.c pv_out writes every frame after the LFOs, the routes and the slides (gate step pararow): no CC,
    lock, LFO or route reaches them there, so they carry pv_out's row (para_row_halves: the held note's chord while
    PARA is on) and every other slot 25..64 its edge word. Measured on the merge's DSP: with the row held, 0xFFFF in
    every other slot plays bit-identically to 0x7F00 on both engines; 0xFFFF in the row words alone was the whole
    difference (a live chord, every place used)."""
    from dnfw.engines.analog2 import para as PA
    from dnfw.mnm import machines as MMx
    EDGES = tuple(int(x, 16) for x in os.environ.get("DNFW_SLOTEDGE_EDGES", "0000,7f00,8000,ffff").split(","))
    LIMIT = 8.0
    res, bad = {}, []

    def peak(rr, t, b0, b1):
        xs = [x for blk in rr["buffers"][b0:b1] for x in blk[t]]
        if not all(math.isfinite(x) for x in xs):
            return float("inf")
        return max((abs(x) for x in xs), default=0.0)

    digest = {}

    def judge(key, rr, tracks):
        import hashlib
        digest[key] = hashlib.sha256(repr([[blk[t] for t in tracks] for blk in rr["buffers"][:5]]).encode()).hexdigest()
        p_edge = max(peak(rr, t, 1, 5) for t in tracks)
        p_after = max(peak(rr, t, 6, 10) for t in tracks)
        ok = bool(rr["ok"]) and p_edge < LIMIT and p_after < LIMIT
        res[key] = {"ok": ok, "halt": rr.get("halt"), "peak_edge": round(p_edge, 3), "peak_after": round(p_after, 3)}
        if not ok:
            bad.append(key)

    for e in EDGES:
        for g in range((PM.N + 7) // 8):        # the Machinedrum machines, eight tracks a run
            n_g = min(8, PM.N - 8 * g)

            def fb(b, g=g, n_g=n_g, e=e):
                edge = b < 5
                f = base_frame(sound, machines, overrides=perc_words(8 * g), trigger=b in (1, 6),
                               others={t: 5 for t in range(1, n_g)}, trigger_others=True)
                for t in range(n_g):
                    words = perc_words(8 * g + t)
                    for slot in range(25, 65):
                        if edge and slot != PERC_TYPE_SLOT:
                            f.param(t, slot, e)
                        elif slot in words:
                            f.param(t, slot, words[slot])
                return f.to_bytes()
            judge(f"{e:04x}_md{g}", run_blocks(init, fb, 10), range(n_g))
        for k, name in enumerate(MMx.NAMES):     # each Monomachine machine on track 0
            def fb(b, k=k, e=e, name=name):
                edge = b < 5
                f = base_frame(sound, machines, t0=MMx.TYPES[k], trigger=b in (1, 6))
                words = mnm_words(k)
                for slot in range(25, 65):
                    if edge:
                        f.param(0, slot, e)
                    elif slot in words:
                        f.param(0, slot, words[slot])
                if name in PA.ENGINES:            # 2026-12-14: the row words are pv_out's, never a CC's
                    para_on = (e if edge else words.get(A2_PARA_SLOT, 0)) >> 8 != 0
                    for i, h in enumerate(para_row_halves(para_on and b >= 1)):
                        f.param(0, PA.ROW_SLOT + i, h)
                return f.to_bytes()
            judge(f"{e:04x}_{name}", run_blocks(init, fb, 10), (0,))
        print(f"    slotedge {e:04x}: {len([k for k in res if k.startswith(f'{e:04x}')])} runs, "
              f"{len([k for k in bad if k.startswith(f'{e:04x}')])} failing", flush=True)
    # past the top of a slot's range is the top: every word over 0x7F00 must play exactly as 0x7F00 (the
    # parameters' clamp; a missing clamp, the step's negative control, plays them differently)
    clamp_bad = []
    for key, d in digest.items():
        e, rest = key.split("_", 1)
        if e in ("7fff", "8000", "ffff") and f"7f00_{rest}" in digest and d != digest[f"7f00_{rest}"]:
            clamp_bad.append(key)
    checks = {"every slot of the machine page at each edge word (as a CC can leave it), every Machinedrum and "
              "Monomachine machine: every block returns, finite and under 8.0, and clean after its defaults": not bad,
              "a word past a slot's top plays exactly as its top (0x8000 and 0xFFFF as 0x7F00)": not clamp_bad}
    return {"ok": not bad and not clamp_bad, "checks": checks,
            "numbers": {"failing": bad, "unclamped": clamp_bad, "runs": res}}


def step_wipe(init, sound, machines) -> dict:
    """v0.34 (the owner's O13: P-I machines silent on the same voices every time; the cause:
    v0.33's output guard stored its loop counter instead of zeros when it wiped a voice, so
    a voice that once went non-finite never reset). For PI-BD and PI-RS on track 0: a note on
    block 1; from block 4 the voice's P-I delay lines are all NaN (as poisoned memory on the
    unit); the guard must wipe the voice once (BLOWN_COUNT 1, its slot and type recorded,
    WHERE naming the delay lines), the tainted block must be silent, the voice's state must
    be all zeros after that block, and a new note on block 8 must sound, finite, with no
    second wipe. PERC bit-exact to its model throughout (the model, like the core, carries a
    NaN input through every float operation)."""
    from dnfw.perc import guard as G
    from dnfw.md import core as MDK
    res, bad = {}, []
    for name in ("PI-BD", "PI-RS"):
        k = PM.NAMES.index(name)
        done = {"poked": 0, "state_after": None}

        def at_dispatch(r, done=done):
            # block 4's dispatch, before PERC's entry (where run_blocks runs the model on the
            # DSP's memory, so the model sees the poison too): the delay lines all NaN
            done["blocks"] = done.get("blocks", 0) + 1
            if done["blocks"] == 5 and not done["poked"]:
                done["poked"] = 1
                base = dsp.MD_DELAY_L1                   # (2026-11-16: slot 0's lines in L1 block 2)
                for j in range(dsp.MD_DELAY_STRIDE // 4):
                    m2.poke(r.state, base + 4 * j, 0xFFC00000)

        def at_perc(r, done=done):
            # block 5's entry: the state the wipe left, and the record
            if done.get("blocks") == 6:
                done["state_after"] = [m2.word(r.state, dsp.PERC_STATE_DM + 4 * j) for j in range(32)]
                done["count_after"] = m2.word(r.state, G.BLOWN_COUNT)
                done["info"] = m2.word(r.state, G.BLOWN_INFO)
                done["where"] = m2.word(r.state, G.BLOWN_WHERE)
                done["word"] = m2.word(r.state, G.BLOWN_WORD)

        def fb(b, k=k):
            return base_frame(sound, machines, overrides=perc_words(k), trigger=b in (1, 8)).to_bytes()
        rr = run_blocks(init, fb, 12, extra_hooks={m3.DISPATCH: at_dispatch, dsp.PERC_SW: at_perc})
        st = rr.get("state")
        count_end = m2.word(st.state, G.BLOWN_COUNT) if rr["ok"] else None
        mask = m2.word(st.state, G.BLOWN_MASK) if rr["ok"] else None
        rr.pop("state", None)
        # PERC's own output for track 0 (what the guard left), not the buffer after the stock chain
        outs = [blk[0]["out"] if 0 in blk else [] for blk in rr["perc"]] if rr["ok"] else []
        peak = lambda b0, b1: max((abs(x) for blk in outs[b0:b1] for x in blk), default=0.0)   # noqa: E731
        tainted_silent = rr["ok"] and len(outs[4]) == 32 and all(x == 0.0 for x in outs[4])
        after = rr["ok"] and all(math.isfinite(x) for blk in outs[5:] for x in blk)
        checks = {
            "the note sounds before the poison (blocks 1..3)": rr["ok"] and peak(1, 4) > 0.01,
            "the poisoned block is silent (block 4)": tainted_silent,
            "the guard wiped the voice once, at that block": done.get("count_after") == 1 and count_end == 1,
            # (BLOWN_MASK is sent and cleared by the link's idle packet every block: the
            # ColdFire's copy is checked in test_perc_live and the link's unit test)
            "the record: slot 0, this machine, the delay lines, the NaN": done.get("info") == k << 8
                and done.get("where") == G.WHERE_DELAY and done.get("word") == 0xFFC00000,
            "the voice's state is all zeros after the wipe": done.get("state_after") is not None
                and all(w == 0 for w in done["state_after"]),
            "the new note sounds (blocks 8..11), finite": rr["ok"] and peak(8, 12) > 0.01 and after,
            "PERC bit-exact to its model": rr["ok"] and perc_exact(rr)[1:] == (0, 0),
        }
        res[name] = {"ok": all(checks.values()), "checks": checks, "halt": rr.get("halt"),
                     "debug": {"done": {k: v for k, v in done.items() if k != "state_after"}, "state_after": done.get("state_after"),
                               "count_end": count_end, "mask": mask, "peaks": [peak(b, b + 1) for b in range(12)],
                               "perc": perc_exact(rr) if rr["ok"] else None,
                               "mism": [(b, {t: (v["out_mismatches"], v["state_mismatches"]) for t, v in blk.items()}) for b, blk in enumerate(rr.get("perc", []))]}}
        if not res[name]["ok"]:
            bad.append(name)
        print(f"    wipe {name}: {'ok' if res[name]['ok'] else 'FAIL'}", flush=True)
    checks = {f"{name}: {c}": v for name, r in res.items() for c, v in r["checks"].items()}
    return {"ok": not bad, "checks": checks, "numbers": {"failing": bad, "runs": res}}


# -- step 3b: the sample machines (v0.13, docs/design/sampling/sampler.md) ----------------------------------------

def smp_words(values: dict | None = None) -> dict:
    """frame slot -> word for a sample machine: SL.Harness.defaults() plus VALUES
    {record: knob value 0..top}"""
    v = {SM.TUNE_REC: 60, SM.PLAY_REC: 127, SM.SAMP_REC: 1, SM.LEV_REC: SM.LEV_UNITY,
         SM.STRT_REC: 0, SM.LEN_REC: 127, SM.LOOP_REC: 0, SM.SLEN_REC: 0, **(values or {})}
    out = {}
    for rec, x in v.items():
        slot, lo, top = SM.RECORDS[rec]
        out[slot] = (min(top, max(0, x)) + lo) << 8
    return out


def smp_series(run, t) -> list[float]:
    return [x for blk in run["smp"] if t in blk for x in blk[t]["out"]]


def smp_exact(run) -> tuple[int, int, int]:
    n = o = st = 0
    for blk in run["smp"]:
        for v in blk.values():
            n += 1
            o += v["out_mismatches"]
            st += v["state_mismatches"]
    return n, o, st


def step_slicestatic(init, sound, machines, blocks) -> dict:
    """dreamsaremaps (v0.42): a SLICE track playing; SAMP scrolled onto an EMPTY slot at the
    moment a trig plays -> a blast of static. Track 0 SLICE on SAMP 4 (BEAT, loaded), a note on
    block 1; at block K another note, with SAMP an empty slot (90) from block K - 1, K or K + 1.
    Also the same on ONESHOT. Every block's output must stay finite and no louder than the
    sample itself; the blocks after the empty slot's note silent."""
    SLC, ONE = SM.TYPE_OF["SLICE"], SM.TYPE_OF["ONESHOT"]
    K = 5

    def frames(t0, at, slot=90, extra=None):
        def fb(b):
            w = smp_words({SM.SAMP_REC: slot if b >= at else 4, SM.SLICE_REC: 6, **(extra or {})})
            return base_frame(sound, machines, t0=t0, overrides=w, trigger=b in (1, K)).to_bytes()
        return fb
    runs = {}
    for t0, nm in ((SLC, "slice"), (ONE, "one")):
        for at in (K - 1, K, K + 1):
            runs[f"{nm}_at{at - K:+d}"] = run_blocks(init, frames(t0, at), blocks)
        runs[f"{nm}_ref"] = run_blocks(init, frames(t0, 10 ** 6), blocks)   # never empty
    peaks = {k: [round(max((abs(x) for x in blk[0]["out"]), default=0.0), 3) if 0 in blk else None
                 for blk in r["smp"]] for k, r in runs.items() if r["ok"]}
    ref = {nm: max(peaks[f"{nm}_ref"][:K]) for nm in ("slice", "one")}
    checks = {
        "every run ran": all(r["ok"] for r in runs.values()),
        "nothing non-finite anywhere": all(math.isfinite(x) for r in runs.values() for blk in r["smp"]
                                           for v in blk.values() for x in v["out"]),
        "with SAMP on an empty slot a block before or at the note: the old note fades over the note's "
        "block, no louder than the sample itself, then silence; a block after it: the note keeps the "
        "sample it latched (as the reference run)":
            all(max(peaks[k][K - 1:K + 1]) <= ref[nm] * 1.001 and max(peaks[k][K + 1:]) == 0.0
                for nm in ("slice", "one") for k in (f"{nm}_at-1", f"{nm}_at+0"))
            and all(peaks[f"{nm}_at+1"] == peaks[f"{nm}_ref"] for nm in ("slice", "one")),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": {"peaks": peaks, "ref": ref}, "runs": runs}


def step_smp(init, sound, machines, blocks) -> dict:
    def rb(*args, **kw):                # a run without its final DSP memory: 12 runs, held at once
        r = run_blocks(*args, **kw)
        r.pop("state", None)
        return r

    ONE, GRID, WERP = SM.TYPE_OF["ONESHOT"], SM.TYPE_OF["GRID"], SM.TYPE_OF["WERP"]

    def frames(t0, words, others=None, other_words=None, trig=(1,), note=0x3C00):
        def fb(b):
            f = base_frame(sound, machines, t0=t0, overrides=words, note=note, trigger=b in trig,
                           others=others, trigger_others=True)
            for t, ws in (other_words or {}).items():
                for slot, w in ws.items():
                    f.param(t, slot, w)
            return f.to_bytes()
        return fb

    runs = {}
    t0 = time.perf_counter()
    runs["kick"] = rb(init, frames(ONE, smp_words()), blocks)
    runs["kick_up"] = rb(init, frames(ONE, smp_words({SM.TUNE_REC: 72})), blocks)
    # v0.51 (impbox: TUNE played whole semitones, -0.01 a semitone down, 0.5 as 0): TUNE's word with
    # a fraction, +0.50 (0x4080) and -0.01 (0x3ffd): the rate is 2^(word's semitones / 12)
    tslot = SM.RECORDS[SM.TUNE_REC][0]
    runs["kick_half"] = rb(init, frames(ONE, {**smp_words(), tslot: 0x4080}), blocks)
    runs["kick_hair"] = rb(init, frames(ONE, {**smp_words(), tslot: 0x3FFD}), blocks)
    # four sample voices, PERC and a machine with no renderer side by side: track 0 the
    # snare reversed, 1 GRID slicing BEAT, 2 PERC TRX-SD, 3 WERP (silent), 4 the hat
    # looping forward, 5 FM Tone
    sd = PM.NAMES.index("TRX-SD")
    runs["mixed"] = rb(init, frames(
        ONE, smp_words({SM.SAMP_REC: 2, SM.PLAY_REC: 0}),
        others={1: GRID, 2: 5, 3: WERP, 4: ONE, 5: 0},      # (3: WERP, on its defaults)
        other_words={1: smp_words({SM.SAMP_REC: 4, SM.GRID_REC: 48, SM.SLICE_REC: 40}),
                     2: perc_words(sd), 3: smp_words(),
                     4: smp_words({SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 20})}), blocks)
    # v0.15, the time machines at 140 BPM: track 0 WERP on BEAT (1/8 bar, 64 segments,
    # FWD LOOP segments), 1 STRETCH on KICK (1/8 bar), 2 REPITCH on SNARE (1/4 bar)
    STR, REP = SM.TYPE_OF["STRETCH"], SM.TYPE_OF["REPITCH"]

    def timed(b):
        f = base_frame(sound, machines, t0=WERP, trigger=b == 1, others={1: STR, 2: REP},
                       trigger_others=True,
                       overrides=smp_words({SM.SAMP_REC: 4, SM.BARS_REC: 0, SM.SEG_REC: 20,
                                            SM.MODE_REC: 80}))
        for t, ws in ((1, smp_words({SM.SAMP_REC: 1, SM.BARS_REC: 0})),
                      (2, smp_words({SM.SAMP_REC: 2, SM.BARS_REC: 13}))):
            for slot, w in ws.items():
                f.param(t, slot, w)
        f.put(SP.TEMPO_OFFSET, 140 * 120)
        return f.to_bytes()
    runs["timed"] = rb(init, timed, blocks)
    # v0.14: CFAD, a short forward loop on the hat, with and without the crossfade
    loopw = {SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 5, SM.LEN_REC: 10}
    runs["cfad"] = rb(init, frames(ONE, smp_words(loopw | {SM.CFAD_REC: 100})), blocks)
    runs["nocfad"] = rb(init, frames(ONE, smp_words(loopw)), blocks)
    runs["off"] = rb(init, frames(ONE, smp_words({SM.SAMP_REC: 0})), blocks)
    runs["empty_slot"] = rb(init, frames(ONE, smp_words({SM.SAMP_REC: 90})), blocks)
    runs["silent"] = rb(init, frames(ONE, smp_words(), trig=()), blocks)

    # v0.33: an entry that does not lie in the pool (half-written, stale, garbage) plays as
    # an empty slot: the hat's (SAMP 3) entry overwritten each block at PERC's entry, before
    # the sample machines (and their model) read it
    def bad_entry(base, frames_, fmt):
        def poke(r):
            ent = dsp.SMP_POOL_DDR + 8 + 16 * 2
            for k, w in enumerate((base, frames_, 48000, fmt)):
                m2.poke(r.state, ent + 4 * k, w & 0xFFFFFFFF)
        return {dsp.PERC_SW: poke}              # (before the machines' model reads it at SMP_SW)
    hat = smp_words({SM.SAMP_REC: 3})
    for name, args in (("bad_below", (0x80000000, 48000, 1)), ("bad_above", (dsp.SMP_POOL_DDR + SM.POOL_BYTES, 4800, 1)),
                       ("bad_long", (dsp.SMP_POOL_DDR + 0x1000, 0x7FFFFFFF, 1)),
                       ("bad_end", (dsp.SMP_POOL_DDR + SM.POOL_BYTES - 0x100, 4800, 1)),
                       ("bad_fmt", (dsp.SMP_POOL_DDR + 0x1000, 4800, 7)), ("bad_zero", (dsp.SMP_POOL_DDR + 0x1000, 0, 1))):
        runs[name] = rb(init, frames(ONE, hat), blocks, extra_hooks=bad_entry(*args))
    # (and on a SLICE track, with the bad entry claiming slices: none is read; the review's case)
    runs["bad_slices"] = rb(init, frames(SM.TYPE_OF["SLICE"], smp_words({SM.SAMP_REC: 3, SM.SLICE_REC: 6})), blocks,
                            extra_hooks=bad_entry(0x80000000, 48000, 1 | 8 << 8))
    runs["retrig"] = rb(init, frames(ONE, smp_words(), trig=(1, RETRIG)), blocks)
    runs["tops"] = rb(init, frames(GRID, smp_words({r: 127 for r in SM.RECORDS})), blocks)
    # v0.19, SLICE on BEAT's own sixteen slices: slice 3 and the next; NOTE, C1 + 5 (the sixth)
    SLC = SM.TYPE_OF["SLICE"]
    runs["slice"] = rb(init, frames(SLC, smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 6, SM.SLEN_REC: 2})), blocks)
    runs["slice_note"] = rb(init, frames(SLC, smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 0}),
                                         note=(24 + 5) << 8), blocks)
    # 2026-12-25, OCT: the first slice on C5, the note's slice the same sixth; GRID's on C10 with note 0; a word without
    # the knob's mark is no octave
    oct_slot = SM.RECORDS[SM.OCT_REC][0]
    note_words = smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 0})
    runs["slice_oct"] = rb(init, frames(SLC, {**note_words, oct_slot: SM.oct_word(5)}, note=(60 + 5) << 8), blocks)
    runs["slice_left"] = rb(init, frames(SLC, {**note_words, oct_slot: 0x3C00}, note=(24 + 5) << 8), blocks)
    runs["grid_oct"] = rb(init, frames(GRID, {**note_words, oct_slot: SM.oct_word(10)}, note=0), blocks)
    runs["bottoms"] = rb(init, frames(ONE, smp_words({r: 0 for r in SM.RECORDS} | {SM.SAMP_REC: 1,
                                                                                       SM.LEV_REC: 100})), blocks)
    print(f"    sample machines: {round(time.perf_counter() - t0)} s", flush=True)
    ok_runs = all(r["ok"] for r in runs.values())
    exact = {k: smp_exact(r) for k, r in runs.items() if r["ok"]}
    mx = runs["mixed"]
    kick = smp_series(runs["kick"], 0)
    up = smp_series(runs["kick_up"], 0)
    # v0.18: the kick as the DSP played it against the DT2's own reader (2026-11-15: our model
    # of it, dnfw.dt2.reader, with the tables from the owner's DT2 image; it replaces a model
    # outside the repository that only upstream's host had), times LEV's make-up gain;
    # 0.25 frames a 96 kHz sample
    from dnfw.dt2 import reader as DR
    pcm = [max(-32768, min(32767, round(x * 32768))) for x in SL.test_samples()[0]]
    g = struct.unpack("<f", SP.tables_bytes()[-4:])[0]
    blocks_kick = len(kick) // BLOCK - 1
    exp = [g * x for x in DR.read(DR.Voice(pcm, 0, DR.ONE // 4), BLOCK * blocks_kick)]
    kick_err = max((abs(a - b) for a, b in zip(kick[BLOCK:], exp)), default=1.0) if blocks_kick > 0 else 1.0
    werp_buf = [x for blk in mx["buffers"][1:] for x in blk[3]] if mx["ok"] else []
    rev = smp_series(mx, 0) if mx["ok"] else []
    rev_grows = len(rev) >= 4 * BLOCK and V.rms(rev[-2 * BLOCK:]) > V.rms(rev[BLOCK:3 * BLOCK])
    off = smp_series(runs["off"], 0)
    empty = smp_series(runs["empty_slot"], 0)
    silent = smp_series(runs["silent"], 0)
    rt, one = smp_series(runs["retrig"], 0), kick
    n = {"smp_exact_voice_blocks_out_state_mismatches": exact,
         "peaks_mixed": {t: V.peak(smp_series(mx, t)) for t in (0, 1, 4)} if mx["ok"] else None,
         "kick_vs_sample_max_err": kick_err,
         "zero_crossings_kick_kick_up": (zero_crossings(kick), zero_crossings(up)),
         "smp_entries_kick": runs["kick"].get("smp_entries"),
         "perc_in_mixed": perc_exact(mx) if mx["ok"] else None,
         "werp_peak": V.peak(werp_buf) if werp_buf else None,
         "timed_peaks": [V.peak(smp_series(runs["timed"], t)) for t in (0, 1, 2)] if runs["timed"]["ok"] else None,
         "model_steps_per_block": {k: max((v["model_steps"] for blk in r["smp"] for v in blk.values()), default=0)
                                   for k, r in runs.items() if r["ok"]},
         "instructions_per_block_mixed": round(mx.get("instructions", 0) / max(blocks, 1)),
         "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}
    def rate_of(run, ref):
        """the rate a render plays its sample at, against the same sample at rate 1 (ref): the r
        whose resampling of ref best matches it, 0.9..1.1 in steps of 1/20000"""
        a, b = smp_series(run, 0), smp_series(ref, 0)
        sa = next((i for i, v in enumerate(a) if v != 0.0), None)     # each from its note's start
        sb = next((i for i, v in enumerate(b) if v != 0.0), None)
        if sa is None or sb is None:
            return None
        n = min(len(a) - sa, len(b) - sb) * 9 // 10
        if n < 128:                             # (8 blocks: about 200 samples from the note)
            return None
        best = (None, float("inf"))
        for k in range(-2000, 2001):
            r = 1.0 + k / 20000.0
            e = 0.0
            for i in range(4, n, 3):
                x = sb + i * r
                m = int(x)
                if m + 1 >= len(b):
                    e = float("inf")
                    break
                d = a[sa + i] - (b[m] + (b[m + 1] - b[m]) * (x - m))
                e += d * d
            if e < best[1]:
                best = (r, e)
        return best[0]
    fine_rates = [(rate_of(runs["kick_half"], runs["kick"]), 2 ** (0.5 / 12)),
                  (rate_of(runs["kick_hair"], runs["kick"]), 2 ** (-3 / 256 / 12))] \
        if runs["kick"]["ok"] and runs["kick_half"]["ok"] and runs["kick_hair"]["ok"] else [(None, 1.0)]
    n["fine_rates"] = [[r, w] for r, w in fine_rates]
    checks = {
        "every run returns every block": ok_runs,
        "the sample machines are entered from PERC's tail, once a block": runs["kick"].get("smp_entries") == blocks,
        "every rendered sample track's buffer and state, every block of every run, are bit-exact to "
        "dnfw.sampler.program run on the DSP's memory at its entry":
            ok_runs and all(v[0] > 0 and v[1] == 0 and v[2] == 0 for v in exact.values()),
        "v0.18: ONESHOT plays KICK from the pool as the DT2's reader does (max error < 2^-13)": kick_err < 2.0 ** -13,
        "TUNE +12 is higher (more zero crossings)": zero_crossings(up) > zero_crossings(kick) > 0,
        "v0.51: TUNE's fraction reaches the rate: +0.50 plays at 2^(0.5/12), -0.01 at 2^(-3/256/12) "
        "(each within 0.1 %; v0.50 played 1 and 2^(-1/12))":
            all(r is not None and abs(r - w) < 0.001 * w for r, w in fine_rates),
        "in the mixed run, GRID's slice and the looping hat sound (peak > 0.05); the reversed "
        "snare, which starts at its quiet end, sounds (> 0.01) and grows":
            bool(n["peaks_mixed"]) and n["peaks_mixed"][1] > 0.05 and n["peaks_mixed"][4] > 0.05
            and n["peaks_mixed"][0] > 0.01 and rev_grows,
        "PERC beside them is bit-exact to its model and sounds":
            mx["ok"] and perc_exact(mx)[0] > 0 and perc_exact(mx)[1:] == (0, 0)
            and V.peak(perc_series(mx, 2)) > 0.05,
        "v0.15: WERP, STRETCH and REPITCH at 140 BPM sound (peak > 0.05), bit-exact (above)":
            runs["timed"]["ok"] and all(V.peak(smp_series(runs["timed"], t)) > 0.05 for t in (0, 1, 2)),
        "v0.18: CFAD is gone (the DT2's ONESHOT has no such control): its record changes nothing; the loop sounds":
            runs["cfad"]["ok"] and runs["nocfad"]["ok"]
            and V.peak(smp_series(runs["cfad"], 0)) > 0.01
            and smp_series(runs["cfad"], 0) == smp_series(runs["nocfad"], 0),
        "v0.19: SLICE plays BEAT's own slices, by SLCE and by the note (peak > 0.05; bit-exact above)":
            all(runs[k]["ok"] and V.peak(smp_series(runs[k], 0)) > 0.05 for k in ("slice", "slice_note")),
        "2026-12-25: OCT moves the note of the first slice (C5 + 5 plays what C2 + 5 does), a word without its mark does "
        "not; GRID from C10 sounds with note 0 (bit-exact above)":
            all(runs[k]["ok"] for k in ("slice_oct", "slice_left", "grid_oct"))
            and smp_series(runs["slice_oct"], 0) == smp_series(runs["slice_note"], 0) == smp_series(runs["slice_left"], 0)
            and V.peak(smp_series(runs["grid_oct"], 0)) > 0.05,
        "v0.33: an entry outside the pool (below, above, too long, past its end, an unknown format, no "
        "frames) plays as an empty slot: silent, finite, bit-exact (above)":
            all(runs[k]["ok"] and all(x == 0.0 for x in smp_series(runs[k], 0))
                for k in ("bad_below", "bad_above", "bad_long", "bad_end", "bad_fmt", "bad_zero", "bad_slices")),
        "SAMP 0 (OFF), an empty slot and no trigger are silent":
            all(s and all(x == 0.0 for x in s) for s in (off, empty, silent)),
        "a second note restarts the sample": bool(rt) and rt[:BLOCK * RETRIG] == one[:BLOCK * RETRIG]
            and rt[BLOCK * RETRIG:] != one[BLOCK * RETRIG:],
        "nothing non-finite or above 4.0 in any sample buffer":
            ok_runs and all(math.isfinite(x) and abs(x) <= 4.0 for r in runs.values() for blk in r["smp"]
                            for v in blk.values() for x in v["out"]),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n, "runs": runs}


# -- step 3b2: the dt2 lamp in and out (2.1, docs/design/dsp-load/engines-lamp.md 9) ------------------------------

def smplamp_runs(init, sound, machines, blocks, hooks=None) -> dict:
    """the runs of step smplamp, on INIT's image: every sample type on a track, PERC beside them (track 2: TRX-SD) and a
    stock machine (track 5: FM Tone), triggered at block 1"""
    def rb(*args, **kw):
        r = run_blocks(*args, extra_hooks=hooks, **kw)
        r.pop("state", None)
        return r

    T = SM.TYPE_OF
    sd = PM.NAMES.index("TRX-SD")

    def frames(t0, words, others, other_words, tempo=None):
        def fb(b):
            f = base_frame(sound, machines, t0=t0, overrides=words, trigger=b == 1, others=others, trigger_others=True)
            for t, ws in other_words.items():
                for slot, w in ws.items():
                    f.param(t, slot, w)
            if tempo:
                f.put(SP.TEMPO_OFFSET, tempo * 120)
            return f.to_bytes()
        return fb

    runs = {"mixed": rb(init, frames(T["ONESHOT"], smp_words({SM.SAMP_REC: 2, SM.PLAY_REC: 0}),
                                     {1: T["GRID"], 2: 5, 3: T["SLICE"], 4: T["ONESHOT"], 5: 0},
                                     {1: smp_words({SM.SAMP_REC: 4, SM.GRID_REC: 48, SM.SLICE_REC: 40}), 2: perc_words(sd),
                                      3: smp_words({SM.SAMP_REC: 4, SM.SLICE_REC: 6, SM.SLEN_REC: 2}),
                                      4: smp_words({SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 20})}), blocks),
            "timed": rb(init, frames(T["WERP"], smp_words({SM.SAMP_REC: 4, SM.BARS_REC: 0, SM.SEG_REC: 20, SM.MODE_REC: 80}),
                                     {1: T["STRETCH"], 2: 5, 3: T["REPITCH"], 4: T["FLEX"], 5: 0},
                                     {1: smp_words({SM.SAMP_REC: 1, SM.BARS_REC: 0}), 2: perc_words(sd),
                                      3: smp_words({SM.SAMP_REC: 2, SM.BARS_REC: 13}), 4: smp_words()}, tempo=140), blocks)}
    return runs


SMPLAMP_SMP = {"mixed": (0, 1, 3, 4), "timed": (0, 1, 3, 4)}      # the sample tracks of each smplamp run
SMPLAMP_OTHER = (2, 5)                                             # PERC's and FM Tone's


def step_smplamp(init, init_absent, sound, machines, blocks) -> dict:
    """(2.1) the dt2 lamp, on the same image placed alike: IN (its unit LIVE, its site patched: dnfw.waverider.loader
    preloaded) every sample type renders bit exact to dnfw.sampler.program (the base's model, as on main: the same calls of
    the same Prog) and sounds; OUT (the unit placed, its patches not applied: dnfw.waverider.loader preloaded's unpatched,
    as with no lamp) the stub runs for every sample track every block, every sample track's buffer is silent (exact zeros,
    +0.0 or -0.0) every block, and every other track (PERC, FM Tone) is bit identical to the IN run's"""
    present = smplamp_runs(init, sound, machines, blocks)
    from dnfw.waverider import imports as _IM
    from dnfw.sampler import dt2lamp as _DT
    none_sw = [sw for lab, sw in _IM._labels("smp").items() if re.fullmatch(rf"{_DT.NONE}(_\d+)?", lab)]
    stub_hits: list[int] = []
    absent = smplamp_runs(init_absent, sound, machines, blocks,
                          hooks={none_sw[0]: lambda r: stub_hits.append(1)} if len(none_sw) == 1 else None)
    ok = all(r["ok"] for r in (*present.values(), *absent.values()))
    exact = {k: smp_exact(r) for k, r in present.items() if r["ok"]}
    typed = {k: sorted({v["type"] for blk in r["smp"] for v in blk.values()}) for k, r in present.items() if r["ok"]}
    peaks = {k: {t: V.peak(smp_series(r, t)) for t in SMPLAMP_SMP[k]} for k, r in present.items() if r["ok"]}

    def bits(r, t):
        return [blk[t] for blk in r["buffer_bits"]]
    zeros = {k: all(w & 0x7FFFFFFF == 0 for t in SMPLAMP_SMP[k] for blk in bits(r, t) for w in blk)
             for k, r in absent.items() if r["ok"]}       # (+0.0 or -0.0: the track chain after the voice turns a
    #                                                     silent block's 0.0 into -0.0 in these runs' first two blocks, the lamp in or out)
    same = {k: all(bits(present[k], t) == bits(r, t) for t in SMPLAMP_OTHER)
            for k, r in absent.items() if r["ok"] and present[k]["ok"]}
    perc_sounds = {k: V.peak([x for blk in r["buffers"] for x in blk[2]]) for k, r in absent.items() if r["ok"]}
    stub_want = sum(len(SMPLAMP_SMP[k]) * len(r["buffer_bits"]) for k, r in absent.items() if r["ok"])
    n = {"exact_in": exact, "types_in": typed, "peaks_in": peaks, "zeros_out": zeros, "others_same": same,
         "perc_peak_out": perc_sounds, "stub_sw": [hex(x) for x in none_sw], "stub_hits_out": sum(stub_hits),
         "stub_hits_want": stub_want,
         "halts": {f"{w}:{k}": r.get("halt") for w, rs in (("in", present), ("out", absent)) for k, r in rs.items()
                   if not r["ok"]}}
    checks = {
        "every run returns every block, the lamp in and out": ok,
        "in: every sample type (ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, FLEX) runs on the unit":
            sorted({t for ts in typed.values() for t in ts}) == sorted(SM.TYPES),
        "in: every sample track's buffer and state, every block, bit exact to dnfw.sampler.program":
            bool(exact) and all(o == 0 and st == 0 and nb > 0 for nb, o, st in exact.values()),
        "in: the mixed run's sample tracks and the timed run's WERP, STRETCH and REPITCH sound (peak > 0.01)":
            bool(peaks) and all(peaks["mixed"][t] > 0.01 for t in (0, 1, 4)) and all(peaks["timed"][t] > 0.01 for t in (0, 1, 3)),
        "out: the stub runs for every sample track, every block": len(none_sw) == 1 and sum(stub_hits) == stub_want > 0,
        "out: every sample track's buffer is silent (exact zeros, +0.0 or -0.0) every block": bool(zeros) and all(zeros.values()),
        "out: PERC's and FM Tone's tracks are bit identical to the lamp-in runs', and PERC sounds":
            bool(same) and all(same.values()) and all(v > 0.01 for v in perc_sounds.values()),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": n}


# -- step 3c: the sample link and the stock voices (v0.20, docs/design/sampling/sampler.md) ---------------------

def step_link(snap, m2mach, m5, stock, sound, machines, blocks) -> dict:
    """v0.20: the sample link's traffic leaves the stock voices alone. v0.14..v0.19 put
    packets in the frame's words 2650..2681, the DSP's per-track routing: WaveTone and FM
    buzzed after a sample track was used (the owner's report on v0.19). Now everything,
    commands too, comes over the TDM link (slots 8..15). Two runs on our image, track 0 a
    ONESHOT and WaveTone, FM Tone, FM Drum, Swarmer on tracks 1..4, all triggered: one with
    a packet every block (pool words, then MONITOR, VERIFY, ARM, STOP commands, each sent
    as the ColdFire sends them, several blocks running), one with stock's zeros in those
    slots; and the same tracks on the stock image. Tracks 1..15 must be bit-identical in
    all three; the frame's routing words are stock's in every frame (the runner's frame
    builder writes them as stock's does: nothing of ours touches them)."""
    import random
    rnd = random.Random(20)
    n = max(blocks, 16)
    ONE = SM.TYPE_OF["ONESHOT"]
    others = {1: 1, 2: 0, 3: 2, 4: 3}
    base_w = (SM.DATA_OFFSET + 0x30000) // 4
    cmds = {4: (1, SM.CMD_MONITOR, 0, 0, 1000, 0), 8: (2, SM.CMD_VERIFY, base_w, 124 * 3, 0, 0),
            11: (3, SM.CMD_ARM, 1, 0, 32000, (2 << 24) | 2000), 14: (4, SM.CMD_STOP, 1, 0, 0, 0)}

    def traffic(r, b):
        pg = (m2.word(r.state, SM.TDM_PAGE) or 0) & 1
        rx = SM.TDM_RX + (pg << 11) + 32
        live = [c for k, c in cmds.items() if k <= b < k + 3]
        if live:
            u = SL.rx_units(SM.CMD_OFFSET // 4, list(live[0]), b)
        else:
            u = SL.rx_units(base_w + 124 * (b % 3), [rnd.randrange(1 << 32) for _ in range(124)], b)
        for o, w in SL.rx_page(u, high=b % 2 == 0).items():
            m2.poke(r.state, rx + o, w)

    def frames(t0):
        return lambda b: base_frame(sound, machines, t0=t0, others=others, trigger=(b == 1),
                                    trigger_others=True,
                                    overrides=smp_words({SM.SAMP_REC: 1}) if t0 == ONE else None).to_bytes()
    state = {"b": 0}

    def at_dispatch(r):
        traffic(r, state["b"])
        state["b"] += 1
    runs = {"traffic": run_blocks(init_on(snap, m2mach, m5), frames(ONE), n,
                                  extra_hooks={m3.DISPATCH: at_dispatch}),
            "quiet": run_blocks(init_on(snap, m2mach, m5), frames(ONE), n),
            "stock": run_blocks(init_on(snap, m2mach, stock), frames(4), n)}
    ok_runs = all(r["ok"] for r in runs.values())

    def tail(r):
        return [blk[1:] for blk in r["buffer_bits"]]
    sounding = [t for t in (1, 2, 3, 4) if ok_runs and any(any(blk[t]) for blk in runs["stock"]["buffer_bits"])]
    stat = []
    if ok_runs:
        st = runs["traffic"]["state"].state
        for k in range(8):
            w = m2.word(st, SM.REPLY_PAGES[0] + SM.REPLY_TAIL + 4 * k) or 0
            stat += [w & 0xFFFF, w >> 16]
    for r in runs.values():
        r.pop("state", None)
    checks = {
        "the three runs return every block": ok_runs,
        "WaveTone, FM Tone, FM Drum and Swarmer sound in the stock run (tracks 1..4)":
            sorted(sounding) == [1, 2, 3, 4],
        f"with a link packet every block ({n} blocks: pool words and four commands), tracks "
        "1..15 bit-identical to the run without, and to the stock image's":
            ok_runs and tail(runs["traffic"]) == tail(runs["quiet"]) == tail(runs["stock"]),
        "the commands arrived by the TDM link: the status echoes the last (STOP, sequence 4)":
            ok_runs and stat[1] == 4 and stat[15] == (SM.LINK_SEED + sum(stat[:15])) & 0xFFFF,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"status": stat, "sounding": sounding,
                        "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}}


# -- step 3d: the recorder (docs/design/sampling/sampler.md) ------------------------------------------------------

def step_rec(init, sound, machines, blocks) -> dict:
    """The recorder (v0.15), driven as the ColdFire drives it: commands written into the
    pool's command block (dnfw.sampler.machines.CMD_OFFSET). Run 1: RECORD NOW from IN
    (the engine's input block, poked in at the dispatch, as the per-block driver would
    have converted it) into SAMP 124, STOP, then SAMP 124 plays it back. Run 2: RECORD NOW
    from TRK6, MONO L, into SAMP 125: track 6's panned block (poked into its slot of the
    buffer 0x1c244d fills, its routing half set to 5). Both: the recorded int16 frames
    are the model's, the status in both reply pages checks out, every sample track is
    bit-exact."""
    import math as _m
    n = max(blocks, 12)
    sig = [0.6 * _m.sin(2 * _m.pi * 330 * k / 48000) for k in range(32 * n)]
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def command(r, seq, cmd, src=0, chan=0, dest=0, frames=SM.REC_FRAMES, place=0, thres=0):
        # v0.22: DEST the slot, PLACE where in the recordings' area (512-byte units)
        for k, w in enumerate((seq, cmd, src, chan | place << 8, thres, (SM.REC_FIRST + dest) << 24 | frames)):
            m2.poke(r.state, cmd_at + 4 * k, w)

    def status(st):
        out = []
        for page in SM.REPLY_PAGES:
            h = []
            for k in range(8):
                w = m2.word(st, page + SM.REPLY_TAIL + 4 * k) or 0
                h += [w & 0xFFFF, w >> 16]
            out.append(h)
        return out

    def ok_status(h):
        return h[15] == (SM.LINK_SEED + sum(h[:15])) & 0xFFFF and h[0] & 0xFF00 == SM.STATUS_MAGIC

    def recorded(st, slot):
        ent = dsp.SMP_POOL_DDR + 8 + 16 * (SM.REC_FIRST + slot)
        words = [m2.word(st, ent + 4 * k) or 0 for k in range(4)]
        got = []
        for k in range(words[1] // 2):
            w = m2.word(st, words[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got.append((h - 65536 if h >= 32768 else h) / 32768.0)
        return words, got

    play = 4

    # run 1: IN
    def frames_1(b):
        w = smp_words({SM.SAMP_REC: 1}) if b < n else smp_words({SM.SAMP_REC: SM.REC_FIRST + 1})
        return base_frame(sound, machines, t0=ONE, trigger=(b == n), overrides=w).to_bytes()
    state = {"b": 0}

    def at_dispatch_1(r):
        b = state["b"]
        if b == 0:
            command(r, 1, SM.CMD_NOW, src=0, dest=0)
        if b == n:
            command(r, 2, SM.CMD_STOP)
        if b == n + 2:                       # v0.25: PREVIEW frames [11, 101) of it: [10, 101)
            command(r, 3, SM.CMD_PREVIEW, src=SM.REC_FIRST, chan=11, thres=101)
        for k in range(32):
            x = bits(sig[32 * b + k] if b < n else 0.0)
            m2.poke(r.state, SM.IN_BUF + 4 * k, x)
            m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, x)
        state["b"] += 1
    rec = run_blocks(init, frames_1, n + play, extra_hooks={m3.DISPATCH: at_dispatch_1})
    ok1 = rec["ok"]
    st = rec["state"].state if ok1 else None
    words, got = recorded(st, 0) if ok1 else ([0] * 4, [])
    want = [max(-32768, min(32767, int(x * 32768.0))) / 32768.0 for x in sig[:words[1]]]
    stat1 = status(st) if ok1 else []
    back = smp_series(rec, 0)[-play * BLOCK:] if ok1 else []
    exact1 = smp_exact(rec) if ok1 else (0, 1, 1)
    C = SL.layout().C
    pv1 = (m2.word(st, C["pva"]), m2.word(st, C["pvn"])) if ok1 else None
    rec.pop("state", None)

    # v0.33: +DRIVE's preview, at an offset into the pool (PREVIEW_AT): 4,800 frames at 64 KB
    # in; then one past the pool's end and too long, held to its last ten seconds' room
    pv_at = {}
    for name, (off, fr) in (("at", (0x10000, 4800)), ("clamped", (0x7FFFFFF0, 0x7FFFFFFF))):
        def at_dispatch_p(r, off=off, fr=fr, seen={"b": 0}):
            if seen["b"] == 1:
                command(r, 9, SM.CMD_PREVIEW, src=SP.PREVIEW_AT, chan=off, thres=fr)
            seen["b"] += 1

        def frames_p(b):
            return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
        rp = run_blocks(init, frames_p, 3, extra_hooks={m3.DISPATCH: at_dispatch_p})
        sp = rp["state"].state if rp["ok"] else None
        pv_at[name] = (m2.word(sp, C["pva"]), m2.word(sp, C["pvn"]), m2.word(sp, C["pvl0"])) if rp["ok"] else None
        rp.pop("state", None)

    # run 2: TRK6, MONO L
    g = SM.TRK_GAIN
    left = [0.3 * _m.sin(2 * _m.pi * 500 * k / 48000) for k in range(32 * n)]
    right = [-0.7] * (32 * n)
    state2 = {"b": 0}

    def at_dispatch_2(r):
        b = state2["b"]
        if b == 0:
            command(r, 7, SM.CMD_NOW, src=2 + 5, chan=1, dest=1, place=0x4000)
        # v0.22: track 6 is bucket 5 whatever the voices' routing says (here every voice
        # in reach plays track 10): the recorder reads the track's bucket, not route[t]'s
        route = SM.TRK_ROUTE + 2 * 4                     # voices 4, 5: halves of one word
        m2.poke(r.state, route, 9 | 9 << 16)
        for k in range(32):
            m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 5 + 4 * k, bits(left[32 * b + k] * g))
            m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * 5 + 0x80 + 4 * k, bits(right[32 * b + k] * g))
        state2["b"] += 1

    def frames_2(b):
        return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
    rec2 = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_2})
    ok2 = rec2["ok"]
    st2 = rec2["state"].state if ok2 else None
    words2, got2 = recorded(st2, 1) if ok2 else ([0] * 4, [])
    want2 = []
    for k in range(words2[1]):
        x = min(0.999969, max(-1.0, (left[k] * g + left[k] * g) * 0.5 * (1.0 / g)))
        want2.append(max(-32768, min(32767, int(x * 32768.0))) / 32768.0)
    stat2 = status(st2) if ok2 else []
    exact2 = smp_exact(rec2) if ok2 else (0, 1, 1)
    rec2.pop("state", None)
    close2 = bool(got2) and max(abs(a - b) for a, b in zip(got2, want2)) <= 2 / 32768

    # run 3, v0.37: MAIN, L+R (the owner: resampling MAIN recorded an empty sample; MIX_BUF is
    # empty while our code runs, so MAIN reads the tap pvmix fills at the master mix call,
    # SM.MAIN_TAP: poked here as pvmix would leave it, and MIX_BUF itself left empty)
    mainL = [0.4 * _m.sin(2 * _m.pi * 220 * k / 48000) for k in range(32 * n)]
    mainR = [0.2] * (32 * n)
    state3 = {"b": 0}

    def at_dispatch_3(r):
        b = state3["b"]
        if b == 0:
            command(r, 11, SM.CMD_NOW, src=1, chan=0, dest=2, place=0x8000)
        for k in range(32):
            m2.poke(r.state, SM.MAIN_TAP + 4 * k, bits(mainL[32 * b + k]))
            m2.poke(r.state, SM.MAIN_TAP + 0x80 + 4 * k, bits(mainR[32 * b + k]))
            m2.poke(r.state, SM.MIX_BUF + 4 * k, 0)
            m2.poke(r.state, SM.MIX_BUF + 0x80 + 4 * k, 0)
        state3["b"] += 1
    rec3 = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_3})
    ok3 = rec3["ok"]
    st3 = rec3["state"].state if ok3 else None
    words3, got3 = recorded(st3, 2) if ok3 else ([0] * 4, [])
    want3 = [max(-32768, min(32767, int(min(0.999969, max(-1.0, (a + b) * 0.5)) * 32768.0))) / 32768.0
             for a, b in zip(mainL, mainR)][:words3[1]]
    rec3.pop("state", None)
    close3 = bool(got3) and max(abs(a - b) for a, b in zip(got3, want3)) <= 2 / 32768

    # run 4, v0.38: ARM (blskk on v0.37: THRES 0 "catches everything"). IN carries a noise
    # floor at about -50 dB (a hiss with a DC offset: over v0.30's fixed -60 dB floor, as an
    # input with something plugged in can be) for the first `quiet` blocks, then a tone at
    # -14 dB. THRES 0 (the ColdFire's word, 33): armed through the noise, it starts on the
    # tone's first block. A set threshold (THRES 60, the word 16383, the DT2's plain
    # threshold): the same input, a -14 dB tone stays under it, so it waits; then a -4 dB
    # one starts it, on its first block
    quiet = n // 2

    def noise(k):
        return 0.0015 + 0.0012 * (((k * 2654435761) >> 7 & 0xFFFF) / 32768.0 - 1.0)

    def arm_run(thres, tone_at, tone, seq, dest, place, n=n):
        st4 = {"b": 0}
        sig4 = [noise(k) + (tone * _m.sin(2 * _m.pi * 440 * k / 48000) if k >= 32 * tone_at else 0.0)
                for k in range(32 * n)]

        def at_dispatch_4(r):
            b = st4["b"]
            if b == 0:
                command(r, seq, SM.CMD_ARM, src=0, chan=0, dest=dest, place=place, thres=thres)
            for k in range(32):
                x = bits(sig4[32 * b + k])
                m2.poke(r.state, SM.IN_BUF + 4 * k, x)
                m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, x)
            st4["b"] += 1
        r4 = run_blocks(init, frames_2, n, extra_hooks={m3.DISPATCH: at_dispatch_4})
        if not r4["ok"]:
            return None
        w4, g4 = recorded(r4["state"].state, dest)
        r4.pop("state", None)
        want4 = [max(-32768, min(32767, int(min(0.999969, max(-1.0, x)) * 32768.0))) / 32768.0
                 for x in sig4[32 * tone_at:]][:w4[1]]
        return w4[1], bool(g4) and g4 == want4
    # (v0.39: THRES 0 learns the floor over its first REC_AUTO_LEARN blocks; the tone after them)
    quiet_a = getattr(SP, "REC_AUTO_LEARN", 0) + 2
    auto = arm_run(33, quiet_a, 0.2, 13, 3, 0xC000, n=quiet_a + 6)
    plain_low = arm_run(16383, quiet, 0.2, 14, 3, 0xC000)
    plain = arm_run(16383, quiet, 0.63, 15, 3, 0xC000)

    # run 5, v0.44 BOUNCE: RECORD NOW from IN into a buffer half (dest BUF_SLOT0: the buffer
    # directory's entry 0, SAMP 129), 4 steps, STOP after n blocks; then track 0 BOUNCE on
    # SAMP 129 at 120 BPM plays it back (STRETCH, fitted to its steps). The directory entry
    # is address, frames, steps (no rate, no format: int16 at 1.0), the playback bit-exact
    BNC = SM.TYPE_OF["BOUNCE"]
    steps5 = 4
    state5 = {"b": 0}

    def at_dispatch_5(r):
        b = state5["b"]
        if b == 0:
            command(r, 17, SM.CMD_NOW, src=0, dest=SM.BUF_SLOT0 - SM.REC_FIRST, place=0x5000, thres=steps5 << 16)
        if b == n:
            command(r, 18, SM.CMD_STOP)
        for k in range(32):
            x = bits(sig[32 * b + k] if b < n else 0.0)
            m2.poke(r.state, SM.IN_BUF + 4 * k, x)
            m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, x)
        state5["b"] += 1

    def frames_5(b):
        if b < n:
            f = base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1}))
        else:
            f = base_frame(sound, machines, t0=BNC, trigger=(b == n), overrides=smp_words({SM.SAMP_REC: SM.BUF_SAMP0}))
        f.put(SP.TEMPO_OFFSET, 120 * 120)
        return f.to_bytes()
    rec5 = run_blocks(init, frames_5, n + play, extra_hooks={m3.DISPATCH: at_dispatch_5})
    ok5 = rec5["ok"]
    st5 = rec5["state"].state if ok5 else None
    bent = dsp.SMP_POOL_DDR + SM.BUF_DIR
    words5 = [m2.word(st5, bent + 4 * k) or 0 for k in range(3)] if ok5 else [0, 0, 0]
    got5 = []
    if ok5:
        for k in range(words5[1] // 2):
            w = m2.word(st5, words5[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got5.append((h - 65536 if h >= 32768 else h) / 32768.0)
    back5 = smp_series(rec5, 0)[-play * BLOCK:] if ok5 else []
    exact5 = smp_exact(rec5) if ok5 else (0, 1, 1)
    rec5.pop("state", None)

    # v0.22: the RAM check (CMD_PROBE) on the image's own code. Block 0 takes the command
    # and fills the low area's first 256 words; then the last chunk of phase 3 and of
    # phase 4 are set up (both areas' last 256 words as the fills would leave them; the
    # phases between are the same loop) and each runs in a block: the verdict is 1, and
    # 2 when one word of the high area is wrong
    pn = SM.PROBE_BYTES // 4
    lo, hi = dsp.SMP_POOL_DDR + SM.PROBE_LO, dsp.SMP_POOL_DDR + SM.PROBE_HI
    C = SMP_L.C

    def probe_run(bad):
        seen = {}

        def at_dispatch_p(r):
            b = seen.setdefault("b", 0)
            seen["b"] = b + 1
            if b == 0:
                command(r, 9, SM.CMD_PROBE)
            elif b == 1:
                seen["first"] = [m2.word(r.state, lo + 4 * k) for k in range(258)]
                seen["after0"] = (m2.word(r.state, C["pph"]), m2.word(r.state, C["pix"]))
                m2.poke(r.state, C["pph"], 3)
                m2.poke(r.state, C["pix"], pn - SM.PROBE_STEP)
                for k in range(pn - SM.PROBE_STEP, pn):
                    m2.poke(r.state, lo + 4 * k, SM.PROBE_PAT[0] + k)
            elif b == 2:
                seen["after1"] = (m2.word(r.state, C["pph"]), m2.word(r.state, C["pix"]))
                m2.poke(r.state, C["pix"], pn - SM.PROBE_STEP)
                for k in range(pn - SM.PROBE_STEP, pn):
                    m2.poke(r.state, hi + 4 * k, SM.PROBE_PAT[1] + k + (1 if bad and k == pn - 7 else 0))

        def frames_p(b):
            return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
        rp = run_blocks(init, frames_p, 4, extra_hooks={m3.DISPATCH: at_dispatch_p})
        stp = status(rp["state"].state) if rp["ok"] else []
        pph = m2.word(rp["state"].state, C["pph"]) if rp["ok"] else None
        rp.pop("state", None)
        return rp["ok"], seen, stp, pph
    okp, seenp, statp, pphp = probe_run(False)
    okq, _seenq, statq, _ = probe_run(True)
    first_ok = okp and seenp.get("first", [None])[:256] == [SM.PROBE_PAT[0] + k for k in range(256)] \
        and all(not x for x in seenp["first"][256:]) and seenp.get("after0") == (1, SM.PROBE_STEP)
    checks = {
        "both runs return every block": ok1 and ok2,
        f"RECORD NOW records every block from the command ({n * 32} frames into slot 124's "
        "entry, int16 at 8 MB into the pool)": ok1 and words[1] == 32 * n
            and words[0] == dsp.SMP_POOL_DDR + SM.REC_OFFSET and words[3] == SM.FMT_I16,
        "the recorded frames are the input's, as the model converts them": ok1 and got == want,
        "STOP keeps the slot; the status says done (3), and (v0.25) a preview playing (+16), in both reply "
        "pages, checked":
            ok1 and all(ok_status(h) and h[0] == SM.STATUS_MAGIC | 3 | 16 and h[2] == (32 * n) >> 6 for h in stat1),
        "v0.25: PREVIEW of frames [11, 101): from frame 10 (on a word), 45 words, for pvmix":
            ok1 and pv1 == (words[0] + 20, 45),
        "v0.33: PREVIEW at an offset (+DRIVE's): 4,800 frames at 64 KB in, 2,400 words; past the "
        "pool's end and too long: held to the last ten seconds' room, ten seconds":
            pv_at.get("at") == (dsp.SMP_POOL_DDR + 0x10000, 2400, dsp.SMP_POOL_DDR + 0x10000)
            and pv_at.get("clamped") == (dsp.SMP_POOL_DDR + SM.POOL_BYTES - SP.PREVIEW_BYTES,
                                         SP.PREVIEW_BYTES // 4, dsp.SMP_POOL_DDR + SM.POOL_BYTES - SP.PREVIEW_BYTES),
        "SAMP 124 plays the recording back": ok1 and len(back) == play * BLOCK and V.peak(back) > 0.3,
        "TRK6, MONO L: track 6's bucket's left (the voices' routing elsewhere), back to its level, "
        "into SAMP 125 at 8 MB into the recordings' area (within 2 LSB)":
            ok2 and words2[1] == 32 * n and close2 and words2[0] == dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x4000 * 512,
        "v0.37: MAIN, L+R: the main mix as the master mix call takes it (the tap), into SAMP 126, "
        "not silence (within 2 LSB)":
            ok3 and words3[1] == 32 * n and close3 and max(abs(x) for x in got3) > 0.2,
        "the status while recording: state 2, the command's sequence, frames / 64, the peak":
            ok2 and all(ok_status(h) and h[0] == SM.STATUS_MAGIC | 2 and h[1] == 7 and h[2] == (32 * n) >> 6
                        and abs(h[3] / 32767 - max(abs(x) for x in left[-32:])) < 0.01 for h in stat2),
        "v0.38: ARM at THRES 0 waits through a -50 dB noise floor (over v0.30's -60 dB) and "
        "starts on the tone's first block, its frames the input's":
            auto is not None and auto[0] == 32 * 6 and auto[1],
        "v0.38: ARM at a set threshold (THRES 60) stays armed under it (a -14 dB tone), and "
        "starts on the first block that exceeds it (-4 dB)":
            plain_low is not None and plain_low[0] == 0
            and plain is not None and plain[0] == 32 * (n - quiet) and plain[1],
        "every sample track bit-exact to the model, every block of both runs":
            ok1 and ok2 and exact1[1] == exact1[2] == exact2[1] == exact2[2] == 0,
        "v0.44: RECORD NOW into a buffer half (dest 128): the buffer directory's entry 0 holds its "
        "address (PLACE), the input's frames and its 4 steps, the frames the model's":
            ok5 and words5 == [dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x5000 * 512, 32 * n, steps5] and got5 == want[:len(got5)]
            and len(got5) == 32 * n,
        "v0.44: a BOUNCE track on SAMP 129 plays the half back (STRETCH on its steps), bit-exact":
            ok5 and len(back5) == play * BLOCK and V.peak(back5) > 0.1 and exact5[1] == exact5[2] == 0,
        "v0.22: the RAM check takes its command and fills 256 words a block of the low area, "
        "no more": first_ok,
        "v0.22: the RAM check's last chunks: phase 3 on to 4, then the verdict 1 (status half 4, "
        "both pages), the check idle again; one wrong word: 2":
            okp and okq and seenp.get("after1") == (4, 0) and pphp == 0
            and all(ok_status(h) and h[4] == 1 for h in statp) and all(ok_status(h) and h[4] == 2 for h in statq),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"entry": [hex(w) for w in words], "entry2": [hex(w) for w in words2],
                        "status1": stat1, "status2": stat2, "exact": (exact1, exact2, exact5),
                        "entry5": [hex(w) for w in words5], "back5": V.peak(back5) if back5 else None,
                        "probe": (seenp.get("after0"), seenp.get("after1"), [h[4] for h in statp],
                                  [h[4] for h in statq], pphp),
                        "halt": (rec.get("halt"), rec2.get("halt"))}}


# -- step 3f: a FLEX take's level (v0.50) ----------------------------------------------------------

# 2026-11-15: the runner (with G17) puts a GAIN 0 take of step 3f's source 16.0 dB under it at the old TRK_UNITY,
# the unit 17.86; with TRK_UNITY from the unit the runner reads the difference. Its cause is NOT measured (the unit's
# main-out RMS of a pulsing tom over seconds against the runner's amp out over 8 ms, or something after the amp)
RUNNER_TO_UNIT_DB = 17.86 - 16.0
# v0.65 (upstream, NiKo on v0.63 through Ableton, every level at 127): a track's take matched its source at
# TRK_HW_DB 12; v0.68 (upstream's owner) raised TRK_HW_DB to 24, so that sound's take is 12 dB over its source
LOUD_UNITY_HW_DB = 12.0


def step_flexlevel(init, sound, machines) -> dict:
    """v0.50 (impbox, Error Kit, AnnKorr on v0.49: a FLEX take of a track "very quiet .. max
    everything to hear it"). Track 0 ONESHOT on SAMP 3 looping (PLAY 80, LOOP 20) at its
    defaults; RECORD NOW from TRK1 (the engine's own bucket, 0x1c244d's: the runner's all-zero
    routing sums every track there, and only track 0 sounds) into a slot, with the channel word's
    GAIN index as FLEX sends it (25: 0 dB); STOP; then track 0 plays the take, same defaults. The
    take's playback at the amp's output against the source's there, RMS over the same stretch (the
    take a block late: the bucket is the last block's): within 0.5 dB. Negative control: the same
    with index 0 (the RECORDER's command, v0.49's scaling): 6 dB under, and
    must fail the 0.5 dB test; and GAIN -6 (index 19) plays 6 dB under, within 0.5 dB (+6 would
    clip this loud a source: the meter's CLIP).
    Measured 2026-11-12 (v0.50's first take on it): v0.49's scaling 0.4991 of the source; a
    x 12.44 first guess clipped (+9.4 dB); x 2.0 (the output's ratio) came out -1.8 dB (the
    chain compresses a little); TRK_UNITY is the render's ratio, 2.339.
    2026-11-15 (the unit, v0.53.11: a GAIN 0 take of the init sound 17.86 dB under its source): that 2.339 was
    measured on the runner's own fault (G17, sharc_dn2_fixups: the output stage's clear of the per-track buffers
    left their odd words, so TRK1 summed every block, and the take recorded that sum). With G17 the take carries
    its track's chain once more, as on the unit: in the amp envelope's sustain (the init SUS 96, 0.756) the old
    2.339 puts it -16.0 dB under its source on the runner, -17.86 on the unit. TRK_UNITY now comes from the unit
    (machines.py), and the source here has amp DEC 0, so the window sits in the sustain as the unit's did; the
    runner then reads RUNNER_TO_UNIT_DB (+1.86, the 1.9 dB the runner does not explain) within 1 dB."""
    import math as _m
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    n, gap, w = 24, 3, 12                           # recording blocks; then STOP, the playback's trigger; the window
    # the windows sit past the amp envelope's attack and decay (DEC 0: in the sustain from block 10) in both: the
    # source's blocks n - w .. n, and the same stretch of the take as it plays (its frame k is the source's block
    # k / 32 - 1: the bucket is the last block's), n + gap + (n - w) + 1 on
    loop = {SM.SAMP_REC: 3, SM.PLAY_REC: 80, SM.LOOP_REC: 20}
    amp = {83: 0}                                   # amp DEC 0: the init sustain (SUS 96) at once

    def command(r, seq, cmd, src=0, chan=0, dest=0, frames=SM.REC_FRAMES, place=0, thres=0):
        for k, word in enumerate((seq, cmd, src, chan | place << 8, thres, (SM.REC_FIRST + dest) << 24 | frames)):
            m2.poke(r.state, cmd_at + 4 * k, word)

    def rms(x):
        return _m.sqrt(sum(v * v for v in x) / max(1, len(x)))

    hot = {90: 0x7F00, 84: 0x7F00}                  # v0.54.3's hot source: VOL 127, AMP SUS 127 (and LEV, LEVEL 127)

    TRK_ROUTED, TRK_RAW = 0x258F68, 0x259F68           # track 0's stereo block after the routing; its raw bucket (TRK1)

    def run(gidx, loud=False, saved=False, play=ONE, level=None):
        """level: track 0's LEVEL (0..127) in the source's frames (FR.LEVEL) and, as rectrig.c's rt_lvl_bits sends
        it (upstream v0.75), in the command's source word (bits 8..14, bit 15 set); None: the frame's own, no bits"""
        src_word = 2 if level is None else 2 | 0x8000 | level << 8
        state = {"b": 0, "routed": [], "raw": []}
        snd = {**amp, **(hot if loud else {})}
        lp = {**loop, **({SM.LEV_REC: 127} if loud else {})}

        def at_dispatch(r):
            b = state["b"]
            if n - w < b <= n:                          # the source's window: its last block's track buffers
                state["routed"] += m2.floats(r.state, TRK_ROUTED, 64) or []
                state["raw"] += m2.floats(r.state, TRK_RAW, 64) or []
            if b == 0:
                command(r, 1, SM.CMD_NOW, src=src_word, chan=gidx << 24, dest=0)
            if b == n:
                command(r, 2, SM.CMD_STOP)
            if saved and b == n + gap - 1:          # the entry as a save writes it: int16, no mark
                m2.poke(r.state, dsp.SMP_POOL_DDR + 8 + 16 * SM.REC_FIRST + 12, SM.FMT_I16)
            state["b"] += 1

        def fb(b):
            if b < n + gap:
                f = base_frame(sound, machines, t0=ONE, trigger=b == 1, overrides={**snd, **smp_words(lp)})
            else:
                take = {**lp, SM.SAMP_REC: SM.REC_FIRST + 1}
                f = base_frame(sound, machines, t0=play, trigger=b == n + gap, overrides={**snd, **smp_words(take)})
            if loud:
                f.header(FR.LEVEL, 0, 0x7F00)
            if level is not None and b < n + gap:
                f.header(FR.LEVEL, 0, level << 8)
            for t in range(16):                         # each track to its own slot of 0x1c244d's buffer
                f.put(0xA5A + 2 * t, t)                 # (docs/research/sharc/link-research.md; all zero sums every
            return f.to_bytes()                         # track, unset buffers too, into TRK1: NaN)
        r = run_blocks(init, fb, n + gap + n + 2, extra_hooks={m3.DISPATCH: at_dispatch})
        if not r["ok"]:
            return None
        flat, per = r["amp_out"], BLOCK                   # track 0 at the amp's output, BLOCK a block
        ren = smp_series(r, 0)                            # track 0's voice, before the stock chain
        p0 = n + gap + (n - w) + 1
        st = r["state"].state
        ent = [m2.word(st, dsp.SMP_POOL_DDR + 8 + 16 * SM.REC_FIRST + 4 * k) or 0 for k in range(4)]
        take = []
        for k in range(ent[1] // 2):
            word = m2.word(st, ent[0] + 4 * k) or 0
            take += [((h ^ 0x8000) - 0x8000) / 32768.0 for h in (word & 0xFFFF, word >> 16)]
        r.pop("state", None)

        def db(x, y):
            return 20 * _m.log10((rms(y) or 1e-30) / (rms(x) or 1e-30))
        src, back = slice(per * (n - w), per * n), slice(per * p0, per * (p0 + w))
        return {"out_db": db(flat[src], flat[back]), "render_db": db(ren[src], ren[back]),
                "source_render_rms": rms(ren[src]), "take_render_rms": rms(ren[back]),
                "source_out_rms": rms(flat[src]), "take_out_rms": rms(flat[back]),
                "take_rms": rms(take[per * (n - w): per * n]), "take_frames": ent[1],
                "take_peak": max((abs(v) for v in take), default=0.0),
                "routed_rms": rms(state["routed"]), "raw_rms": rms(state["raw"]),
                "take_clipped": sum(1 for v in take if abs(v) >= 0.9999), "take": take}
    unity, recorder, minus6 = run(SM.GAIN_ZERO), run(0), run(SM.GAIN_ZERO - 6)
    loud, saved = run(SM.GAIN_ZERO, loud=True), run(SM.GAIN_ZERO, saved=True)
    quiet = run(SM.GAIN_ZERO - 18, loud=True)
    # v0.56.1 (FLEXPOOL: every sample machine plays the FLEX buffers): the same take played on a STRETCH track
    STR = SM.TYPE_OF["STRETCH"]
    st_unity, st_saved = run(SM.GAIN_ZERO, play=STR), run(SM.GAIN_ZERO, saved=True, play=STR)
    # v0.75.1 (upstream v0.75, NiKo: "FLEX is recording pre-level of the track"; measured here 2026-11-26 before
    # the port: LEVEL 20, 64, 100 and 127 gave the same take, 0.42175 RMS, while the track's routed block went
    # x 0.040 / 0.410 / 1 / 1.613, stock's (LEVEL / 100)^2): the source track's LEVEL, as the ColdFire sends it
    l100, l20, l127 = (run(SM.GAIN_ZERO, level=lv) for lv in (100, 20, 127))
    rec20 = run(0, level=20)                        # the RECORDER's command (no GAIN) with LEVEL 20's bits

    def ratio_ok(a, b, k):
        """b's unclipped frames are a's x k within 1 %, and two int16 steps (a's and b's own rounding to 1 / 32768),
        over a's frames at 0.01 or more (at least 200). (Upstream asks b's at 0.01 too; our takes are stored lower,
        LEVEL 20's peak at 0.0075, and that left no frame to compare: 2026-11-26)"""
        if a is None or b is None:
            return False
        pairs = [(x, y) for x, y in zip(a["take"], b["take"]) if abs(y) < 0.99 and abs(x) >= 0.01]
        return len(pairs) >= 200 and all(abs(y - k * x) <= 0.01 * k * abs(x) + 2.0 / 32768 for x, y in pairs)

    def routed_k(a, b):                             # the track's own routed block's power ratio, stock's LEVEL law
        return (b["routed_rms"] / a["routed_rms"]) if a and b and a["routed_rms"] else 0.0
    head_db = 20 * _m.log10(8.0)                    # v0.54.3's requirement: stored x 1/8, played x 8 (SM.TAKE_HEAD)
    checks = {
        # v0.65.1 (the User: upstream's level, SM.TRK_HW_DB; v0.68.1: 24 dB): the init sound's take sits
        # SM.TRK_INIT_UNIT_DB (v0.68.1: +6.14) against its source on the unit, so RUNNER_TO_UNIT_DB + that on the runner
        f"v0.65.1/v0.68.1: a FLEX take of a track (GAIN 0), the init sound: the take's render against the source's at "
        f"{RUNNER_TO_UNIT_DB + SM.TRK_INIT_UNIT_DB:+.2f} dB (upstream's level; the runner's offset to the unit "
        f"{RUNNER_TO_UNIT_DB:+.2f}), within 1 dB":
            unity is not None and abs(unity["render_db"] - RUNNER_TO_UNIT_DB - SM.TRK_INIT_UNIT_DB) <= 1.0,
        f".. and out of the amp at {RUNNER_TO_UNIT_DB + SM.TRK_INIT_UNIT_DB:+.2f} dB within 1 dB":
            unity is not None and abs(unity["out_db"] - RUNNER_TO_UNIT_DB - SM.TRK_INIT_UNIT_DB) <= 1.0,
        f"v0.65.1/v0.68.1: every level at 127 (upstream's v0.65 calibration, NiKo: its source's level at TRK_HW_DB "
        f"{LOUD_UNITY_HW_DB:g}): the take out of the amp {SM.TRK_HW_DB - LOUD_UNITY_HW_DB:+g} dB over its source as "
        f"the unit measures it ({RUNNER_TO_UNIT_DB + SM.TRK_HW_DB - LOUD_UNITY_HW_DB:+.2f} dB on the runner), within 1.5 dB":
            loud is not None and abs(loud["out_db"] - RUNNER_TO_UNIT_DB - (SM.TRK_HW_DB - LOUD_UNITY_HW_DB)) <= 1.5,
        "v0.50 negative control: the RECORDER's command (no GAIN: v0.49's scaling) renders the same take "
        "over 4 dB under its source":
            recorder is not None and recorder["render_db"] < -4.0,
        "v0.50: GAIN -6 records the take 6 dB under GAIN 0's (its frames' RMS, within 0.1 dB), unclipped":
            unity is not None and minus6 is not None and unity["take_peak"] < 1.0
            and abs(20 * _m.log10((minus6["take_rms"] or 1e-30) / (unity["take_rms"] or 1e-30)) + 6.0) <= 0.1,
        "v0.54.3: a hot source (VOL, LEVEL, SUS, LEV 127) records unclipped at GAIN 0 (no frame at the clamp)":
            loud is not None and loud["take_clipped"] == 0,
        # (not at its source's level: a track's own VOL, SUS, LEVEL and LEV count once more on the take, so GAIN 0
        # is the source's level at the init sound, the owner's calibration point; a hot track's take is louder)
        ".. and plays linearly: 18.0 dB over the same take at GAIN -18 (within 0.1 dB, out of the amp)":
            loud is not None and quiet is not None and abs(loud["out_db"] - quiet["out_db"] - 18.0) <= 0.1,
        f"v0.54.3: the take with its entry as a save writes it (int16, no mark) plays {head_db:.2f} dB under the "
        f"marked take (within 0.1 dB): a saved take is played as stored":
            unity is not None and saved is not None and abs(saved["out_db"] - unity["out_db"] + head_db) <= 0.1,
        # (STRETCH plays this take 1.92 dB under ONESHOT with or without the mark, its unmarked copy too: measured
        # 2026-11-16, STRETCH's own level, not the mark's; so the mark's part is compared, each machine against itself)
        "v0.56.1 (FLEXPOOL): the GAIN 0 take on a STRETCH track against ONESHOT, out of the amp, as their unmarked "
        "(saved) copies are (within 0.1 dB): STRETCH's renderer applies the take's mark as ONESHOT's does":
            None not in (unity, saved, st_unity, st_saved)
            and abs((st_unity["out_db"] - unity["out_db"]) - (st_saved["out_db"] - saved["out_db"])) <= 0.1,
        f".. and on STRETCH the saved take (no mark) plays {head_db:.2f} dB under the marked one (within 0.1 dB)":
            st_unity is not None and st_saved is not None
            and abs(st_saved["out_db"] - st_unity["out_db"] + head_db) <= 0.1,
        "v0.75.1 (upstream v0.75): the source track at LEVEL 100 records the take as before, frame for frame "
        "(within 1 %)":
            ratio_ok(unity, l100, 1.0),
        "v0.75.1: at LEVEL 20, x (20/100)^2 = 0.04 frame for frame; at 127, x (127/100)^2 = 1.613 (within 1 %)":
            ratio_ok(l100, l20, 0.04) and ratio_ok(l100, l127, (127 / 100) ** 2),
        "v0.75.1: .. as much as the track's own routed block moves with its LEVEL (stock's law, within 1 %)":
            None not in (l100, l20, l127) and abs(routed_k(l100, l20) / 0.04 - 1) <= 0.01
            and abs(routed_k(l100, l127) / (127 / 100) ** 2 - 1) <= 0.01,
        "v0.75.1: the RECORDER's command (no GAIN) ignores the LEVEL bits: the same take as without them":
            rec20 is not None and recorder is not None and rec20["take"] == recorder["take"],
        "v0.75.1 negative control: LEVEL 20's take is not LEVEL 100's":
            not ratio_ok(l100, l20, 1.0),
    }
    for r in (unity, recorder, minus6, loud, quiet, saved, st_unity, st_saved, l100, l20, l127, rec20):
        if r:
            r.pop("take", None)
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"unity": unity, "recorder": recorder, "minus6": minus6, "loud": loud, "quiet": quiet,
                        "saved": saved, "stretch": st_unity, "stretch_saved": st_saved,
                        "level100": l100, "level20": l20, "level127": l127, "rec_level20": rec20}}


def show_flexlevel(step) -> None:
    """step 3f's measured levels: RMS over the same window, the source and its take, at the chain (track 0's voice,
    before the stock chain) and at the amp's output, and the take's own frames"""
    for name, r in (step.get("numbers") or {}).items():
        if not r:
            print(f"  {name:8s} did not run")
            continue
        print(f"  {name:8s} chain: source RMS {r['source_render_rms']:.5f}, take {r['take_render_rms']:.5f}"
              f" ({r['render_db']:+.2f} dB) | amp out: source {r['source_out_rms']:.5f},"
              f" take {r['take_out_rms']:.5f} ({r['out_db']:+.2f} dB) | take frames RMS {r['take_rms']:.5f},"
              f" peak {r['take_peak']:.4f} | track 0 routed {r.get('routed_rms', 0):.5f}, raw {r.get('raw_rms', 0):.5f}")


def step_mainmark(init, sound, machines) -> dict:
    """v0.66 (owner and Error Kit, 2026-11-20: a FLEX take of MAIN or IN far too quiet, and GAIN
    raised to make up for it clipped). Such a take is recorded as it is and marked (bit 15 of its
    buffer entry's steps word, MAIN_MARK); a voice playing a marked take adds MAIN_PLAY_DB. Each
    run: RECORD NOW into buffer 0's half 0 (dest BUF_SLOT0), 16 steps, from a known 0.5 sine poked
    where the recorder reads its source at every block's dispatch (MAIN_TAP for MAIN, IN_BUF for IN:
    the runner never runs the master mix); STOP; then track 0 plays SAMP BUF_SAMP0 twice, the take
    as recorded and the same take with the mark cleared, on ONESHOT (render) and STRETCH
    (render_stretch). Checks: MAIN and IN FLEX takes are marked and their frames are the source's
    (peak 0.5, not boosted: nothing reaches the int16 clamp); a marked take renders x 10^(12/20)
    of its unmarked self within 0.1 % (RMS) on both readers; the steps still read 16 (the mark never
    reaches the step maths). Negative controls: a TRK take (FLEX) and a plain recording of MAIN
    (GAIN index 0, the RECORDER's) are not marked and render as their unmarked selves."""
    import math as _m
    ONE, STR = SM.TYPE_OF["ONESHOT"], SM.TYPE_OF["STRETCH"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    bent = dsp.SMP_POOL_DDR + SM.BUF_DIR
    n, play, steps, amp = 16, 10, 16, 0.5
    sig = [amp * _m.sin(2 * _m.pi * 440 * k / 48000) for k in range(32 * (n + 2))]
    want = 10.0 ** (SM.MAIN_PLAY_DB / 20.0)

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def command(r, seq, cmd, src=0, chan=0, dest=0, frames=SM.REC_FRAMES, place=0, thres=0):
        for k, w in enumerate((seq, cmd, src, chan | place << 8, thres, (SM.REC_FIRST + dest) << 24 | frames)):
            m2.poke(r.state, cmd_at + 4 * k, w)

    def rms(x):
        return _m.sqrt(sum(v * v for v in x) / max(1, len(x)))

    def record(src, gidx):
        cur = {"b": 0}

        def at_dispatch(r):
            b = cur["b"]
            if b == 0:
                command(r, 31, SM.CMD_NOW, src=src, chan=gidx << 24, dest=SM.BUF_SLOT0 - SM.REC_FIRST,
                        place=0x5000, thres=steps << 16)
            if b == n:
                command(r, 32, SM.CMD_STOP)
            for k in range(32):
                x = bits(sig[32 * b + k] if b < n else 0.0)
                # 2026-11-21 (v0.66.1 merge): and track 0's bucket, the TRK control's source (src 2): without it that
                # take was silence (peak 0, no ratio) and the control failed whatever the firmware did
                for at in (SM.IN_BUF, SM.MAIN_TAP, SM.TRK_BUF):
                    m2.poke(r.state, at + 4 * k, x)
                    m2.poke(r.state, at + 0x80 + 4 * k, x)
            cur["b"] += 1

        def fb(b):
            f = base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1}))
            for t in range(16):
                f.put(0xA5A + 2 * t, t)
            return f.to_bytes()
        r = run_blocks(init, fb, n + 2, extra_hooks={m3.DISPATCH: at_dispatch})
        if not r["ok"]:
            return None, None
        st = r["state"]
        ent = [m2.word(st.state, bent + 4 * k) or 0 for k in range(3)]
        take = []
        for k in range(ent[1] // 2):
            w = m2.word(st.state, ent[0] + 4 * k) or 0
            take += [((h ^ 0x8000) - 0x8000) / 32768.0 for h in (w & 0xFFFF, w >> 16)]
        return st, {"entry": ent, "take_peak": max((abs(v) for v in take), default=0.0), "frames": ent[1]}

    def playback(state, ty, clear):
        if clear:
            w = m2.word(state.state, bent + 8) or 0
            m2.poke(state.state, bent + 8, w & ~SM.MAIN_MARK & 0xFFFFFFFF)   # (ours: a TRK take's TAKE_HEAD_BIT stays)

        def fb(b):
            f = base_frame(sound, machines, t0=ty, trigger=(b == 0), overrides=smp_words({SM.SAMP_REC: SM.BUF_SAMP0}))
            f.put(SP.TEMPO_OFFSET, 120 * 120)
            return f.to_bytes()
        r = run_blocks(state, fb, play)
        if not r["ok"]:
            return None
        return smp_series(r, 0)[2 * BLOCK: (play - 1) * BLOCK]

    out, nums = {}, {}
    for name, src, gidx in (("MAIN", 1, SM.GAIN_ZERO), ("IN", 0, SM.GAIN_ZERO), ("TRK", 2, SM.GAIN_ZERO),
                            ("MAIN plain", 1, 0)):
        st, info = record(src, gidx)               # (a run takes its state: the same take is
        res = {"info": info}                       # recorded again for each playback; it is
        if st is not None:                         # deterministic, its entry checked below)
            for ty, tn in ((ONE, "ONESHOT"), (STR, "STRETCH")):
                a_ = playback(st, ty, False)
                st, again = record(src, gidx)
                b_ = playback(st, ty, True) if st is not None and again == info else None
                res[tn] = (rms(a_) / rms(b_)) if a_ and b_ and rms(b_) > 0 else None
                res[tn + "_peak"] = max((abs(x) for x in a_ or []), default=0.0)
                st, again = record(src, gidx)
                if st is None or again != info:
                    break
        out[name] = res
        nums[name] = {k: (round(v, 5) if isinstance(v, float) else v) for k, v in res.items() if k != "info"}
        nums[name]["entry_steps_word"] = hex(info["entry"][2]) if info else None
        nums[name]["take_peak"] = round(info["take_peak"], 4) if info else None

    def marked(nm):
        i = out[nm]["info"]
        return bool(i) and bool(i["entry"][2] & SM.MAIN_MARK) and (i["entry"][2] & 0x7FFF) == steps

    def unmarked(nm):
        i = out[nm]["info"]
        return bool(i) and not (i["entry"][2] & SM.MAIN_MARK) and (i["entry"][2] & 0x7FFF) == steps

    def ratio(nm, k):
        r = out[nm].get(k)
        return r is not None and abs(r - want) <= 0.001 * want

    def same(nm, k):
        r = out[nm].get(k)
        return r is not None and abs(r - 1.0) <= 0.001

    def as_source(nm):
        i = out[nm]["info"]
        return bool(i) and abs(i["take_peak"] - amp) <= 0.01 * amp
    checks = {
        "v0.66: a FLEX take of MAIN is marked (MAIN_MARK) and its steps still read 16": marked("MAIN"),
        "v0.66: .. its frames are the source's (peak 0.5 within 1 %: recorded as it is, never boosted before the clamp)":
            as_source("MAIN"),
        f"v0.66: .. and it plays {SM.MAIN_PLAY_DB} dB over the same take unmarked, within 0.1 %, on ONESHOT (render)":
            ratio("MAIN", "ONESHOT"),
        f"v0.66: .. and on STRETCH (render_stretch)": ratio("MAIN", "STRETCH"),
        "v0.66: .. and its playback is not silence": out["MAIN"].get("ONESHOT_peak", 0) > 0.01,
        "v0.66: a FLEX take of IN is marked, as it is, and plays the same make-up":
            marked("IN") and as_source("IN") and ratio("IN", "ONESHOT") and ratio("IN", "STRETCH"),
        "v0.66 negative control: a FLEX take of a track is not marked and plays as itself":
            unmarked("TRK") and same("TRK", "ONESHOT") and same("TRK", "STRETCH"),
        "v0.66 negative control: a plain recording of MAIN (GAIN index 0, the RECORDER's) is not marked":
            unmarked("MAIN plain") and same("MAIN plain", "ONESHOT"),
    }
    return {"ok": all(checks.values()), "checks": checks, "numbers": nums}


# -- step 3e: the fast link (v0.16, docs/design/sampling/sampler.md) -------------------------------------------------

def step_reserve(warm, sound, machines) -> dict:
    """v0.91 (a tester: PERC muted while a ONESHOT track played chords): PERC on track 0, ONESHOT on tracks
    1..12; at PERC's entry each block, N of the ONESHOT voices sounding (their ON word) at a measured cost
    of 20,000 cycles, no new notes. The real perc_limit's RESERVE and LIMIT_PERC, read after the block:
    each ringing voice holds its last cost x 1.25 (25,000), not FLOOR's 60,000; the cap still 3/4 of
    LIMIT. Then one voice struck this block: max(x 1.5, SMP_FLOOR)."""
    from dnfw.perc import guard as G           # noqa: PLC0415
    from dnfw.sampler import machines as SMm   # noqa: PLC0415
    from dnfw.sampler.program import V as SV   # noqa: PLC0415
    one = SMm.TYPE_OF["ONESHOT"]
    rows, checks = {}, {}

    def case(n, cost, struck=False):
        def at_perc(r):
            for t in range(1, 13):
                on = 1 if t <= n else 0
                m2.poke(r.state, dsp.SMP_STATE_DM + dsp.SMP_STATE_STRIDE * t + SV["on"], on)
                m2.poke(r.state, G.COST_SMP + 4 * t, cost)
        fr = lambda b: base_frame(sound, machines, t0=5, others={t: one for t in range(1, 13)},  # noqa: E731
                                  trigger=struck, trigger_others=struck).to_bytes()
        rr = run_blocks(warm(), fr, 3, extra_hooks={dsp.PERC_SW: at_perc})
        st = rr["state"].state if rr.get("state") is not None else None
        res, lim, lp = ((m2.word(st, G.RESERVE), m2.word(st, G.LIMIT), m2.word(st, G.LIMIT_PERC))
                        if st is not None else (None, None, None))
        return {"ok": bool(rr["ok"]), "reserve": res, "limit": lim, "limit_perc": lp}
    for n in (4, 8, 12):
        r = case(n, 20_000)
        cap = (r["limit"] or 0) // 2 + (r["limit"] or 0) // 4
        want = min(n * max(20_000 + 20_000 // 4, G.SMP_IDLE_FLOOR), cap)
        rows[f"{n} ringing"] = {**r, "want": want}
        checks[f"{n} ONESHOT voices ringing at 20,000: RESERVE {want:,} (x 1.25 each, capped), LIMIT_PERC = LIMIT - it"] = (
            r["ok"] and r["reserve"] == want and r["limit_perc"] == r["limit"] - want)
        print(f"    reserve {n}: {rows[f'{n} ringing']}", flush=True)
    r = case(4, 5_000)
    want = 4 * G.SMP_IDLE_FLOOR
    rows["4 ringing, cheap"] = {**r, "want": want}
    checks["4 cheap voices ringing: each at SMP_IDLE_FLOOR"] = r["ok"] and r["reserve"] == want
    print(f"    reserve cheap: {rows['4 ringing, cheap']}", flush=True)
    return {"ok": all(checks.values()), "checks": checks, "numbers": rows}




def step_pvmix(snap, m2mach, m5: Image, stock: Image) -> dict:
    """v0.25: the driver's call of 0x1c9d3f, run from its site (sw 0x1c9fd2) until it is
    back in the driver after the call (sw 0x1c9fdb), on the stock image and on the build: with no preview the two are identical in
    every register and every word written; with one, the build is exactly stock run on the
    block the model mixes (dnfw.sampler.program.pvmix: each of the 32 frames added on L
    and R), every register and every word, but the preview's own words; it ends after the
    words it has."""
    L = SL.layout()
    C = L.C
    REC_AT = dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x4000
    pairs = [((k * 1237) & 0xFFFF) | (((k * 7919 + 3) & 0xFFFF) << 16) for k in range(40)]
    regs = {f"R{k}": 0x01010101 * (k + 1) for k in range(16)}
    regs.update({"I1": 0x2DF000, "R2": 0x00C0FFEE})

    mix_in = [struct.unpack("<I", struct.pack("<f", 0.01 * k - 0.3))[0] for k in range(64)]
    # Overbridge's main L / R: TX slots 0 / 1 of the page DM(TDM_PAGE) picks (page 1 here), as
    # stock's 0x1c244d left them; the extremes test the saturating add both ways
    TX_PG = 1
    tx_base = SM.TDM_TX + (TX_PG << 11)
    tx_in = {}
    for f in range(32):
        for s in (0, 1):
            v = (f * 0x0123457 * (s + 3)) & 0x3FFFFFFF
            v = v - 0x20000000
            if f == 3:
                v = 0x7FFFFFF0 if s == 0 else -0x7FFFFFF0
            if f == 4:
                v = -0x7FFFFFF0 if s == 0 else 0x7FFFFFF0
            tx_in[tx_base + 64 * f + 4 * s] = v & 0xFFFFFFFF
    tx_other = {SM.TDM_TX + 64 * f + 4 * s: 0x11110000 + 16 * f + s for f in range(32) for s in (0, 1, 2)}
    tx_other.update({tx_base + 64 * f + 8: 0x22220000 + f for f in range(32)})   # slot 2: a track's

    # v0.59 MON: the input block, and (mon, rsrc, rst) as the recorder leaves them
    in_blk = [struct.unpack("<I", struct.pack("<f", 0.003 * k - 0.07))[0] for k in range(64)]

    def poke_mon(put, mon):
        if mon is None:
            return
        on, src, st = mon
        put(SM.REC_MON, on)
        put(C["rsrc"], src)
        put(C["rst"], st)
        for k in range(64):
            put(SM.IN_BUF + 4 * k, in_blk[k])

    def run(image, words_left, mix0=mix_in, loop=False, tx0=None, mon=None):
        r = init_on(snap, m2mach, image).fresh_call(dsp.PVMIX_SITE_SW, regs=regs)
        poke_mon(lambda a, v: m2.poke(r.state, a, v), mon)
        for k in range(64):
            m2.poke(r.state, SM.MIX_BUF + 4 * k, mix0[k])
        m2.poke(r.state, SM.TDM_PAGE, TX_PG)
        for a, v in {**tx_other, **(tx0 if tx0 is not None else tx_in)}.items():
            m2.poke(r.state, a, v)
        for k, w in enumerate(pairs):
            m2.poke(r.state, REC_AT + 4 * k, w)
        m2.poke(r.state, C["pva"], REC_AT)
        m2.poke(r.state, C["pvn"], words_left)
        if loop:                                # v0.30: a looping preview (the slice editor's D)
            m2.poke(r.state, C["pvl0"], REC_AT)
            m2.poke(r.state, C["pvln"], words_left | SP.PV_LOOP)
        before = dict(r.state.overlay)
        # the call made, back in the driver. The emulator notes a CJUMP's return as the
        # instruction after its delay slots and checks the callee's return against it; the
        # callee returns through the C stack's word (the second push: 0x1c9fda, + 1), which
        # is stock's in both. From wr_pvmix the note is our tail's address, so at the call's
        # target it is set to the one stock's call notes, and the return itself is checked.
        fxs = fx.Fixups()
        how = fx.run(r, 200000, fxs, stop_at=[0x1C9D3F])
        if how[0] == "stop":
            if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                r.state.call_stack[-1] = 0x1C9FDB
            how = fx.run(r, 200000, fxs, stop_at=[0x1C9FDB])
        return r, how, before

    def mix(r):
        return [m2.word(r.state, SM.MIX_BUF + 4 * k) or 0 for k in range(64)]

    def model(words_left, mix0, loop=False, mon=None):
        from dnfw.perc.dsl import Mem
        mem = Mem(lambda a: 0)
        poke_mon(mem.put, mon)
        for k in range(64):
            mem.put(SM.MIX_BUF + 4 * k, mix0[k])
        mem.put(SM.TDM_PAGE, TX_PG)
        for a, v in {**tx_other, **tx_in}.items():
            mem.put(a, v)
        for k, w in enumerate(pairs):
            mem.put(REC_AT + 4 * k, w)
        mem.put(C["pva"], REC_AT)
        mem.put(C["pvn"], words_left)
        if loop:
            mem.put(C["pvl0"], REC_AT)
            mem.put(C["pvln"], words_left | SP.PV_LOOP)
        SP.pvmix_run(L, mem)
        model.tx = {a: mem.get(a) for a in list(tx_in) + list(tx_other)}
        return [mem.get(SM.MIX_BUF + 4 * k) for k in range(64)], mem.get(C["pva"]), mem.get(C["pvn"])

    def s32(w):
        w &= 0xFFFFFFFF
        return w - (1 << 32) if w >= 1 << 31 else w

    def f32(x):
        return struct.unpack("<f", struct.pack("<f", x))[0]

    def tx_formula(left):
        """independent of the DSL: TX = sat(TX + TRUNC(f32(f32(h / 2^34) x f32(OB_SCALE))))
        for the preview's first 2 min(left, 16) frames, on slots 0 and 1"""
        want = dict(tx_in)
        K = f32(SP.OB_SCALE)
        for f in range(min(left, 16) * 2):
            w = pairs[f // 2]
            h = (w & 0xFFFF) if f % 2 == 0 else (w >> 16)
            h = h - 65536 if h >= 32768 else h
            q = int(math.trunc(f32(f32(h * 2.0 ** -18) * K)))   # int16 / 262144, as pvmix's F2 / F3
            for s in (0, 1):
                a = tx_base + 64 * f + 4 * s
                v = max(-(1 << 31), min((1 << 31) - 1, s32(tx_in[a]) + q))
                want[a] = v & 0xFFFFFFFF
        return want

    own = {C[w] for w in ("pva", "pvn", "pvk", "pvs0", "pvs1", "pvs2", "pvs3", "pvs12", "pvs13", "pvsi", "pvsa",
                          "pvl0", "pvln")}
    own |= {SM.MAIN_TAP + 4 * k for k in range(64)}     # v0.37: the MAIN tap is the preview's too
    own |= {SP.LK[w] for w in ("dpkl", "dpkr", "pvs4", "pvs5", "dobl", "dobr")}   # 2026-11-20: the DAC guard's peaks, R4 / R5 saved, Overbridge main's peaks (ob_peaks)
    own |= set(tx_in)                                    # Overbridge's main L / R: the preview's too
    out, checks = {}, {}
    # v0.59 MON: on, IN, armed (1) / recording (2): the input added; off, MAIN (1), a track (2),
    # idle (0) or done (3): nothing (each its own case, so a MON that ignored any of them fails)
    MON_CASES = (("mon armed", 0, False, (1, 0, 1)), ("mon recording", 5, False, (1, 0, 2)),
                 ("mon off", 0, False, (0, 0, 2)), ("mon MAIN", 0, False, (1, 1, 2)),
                 ("mon TRK1", 0, False, (1, 2, 2)), ("mon idle", 0, False, (1, 0, 0)),
                 ("mon done", 0, False, (1, 0, 3)))
    from dnfw.perc.dsl import f32
    added = [struct.unpack("<I", struct.pack("<f", f32(struct.unpack("<f", struct.pack("<I", a))[0]
                                                            + struct.unpack("<f", struct.pack("<I", b))[0])))[0]
             for a, b in zip(mix_in, in_blk)]
    for name, left, loop, *mon in (("none", 0, False), ("full", 40, False), ("tail", 5, False), ("loop", 5, True),
                                   *MON_CASES):
        mon = mon[0] if mon else None
        want, pva, pvn = model(left, mix_in, loop, mon)
        if mon is not None and left == 0:
            hears = mon[0] == 1 and mon[1] == 0 and mon[2] in (1, 2)
            checks[f"{name}: the model's mix {'is the mix + the input' if hears else 'untouched'}"] = (
                want == (added if hears else mix_in))
        # stock, given the mix and the Overbridge main slots the preview makes (v0.59: MON's words too)
        rs, hs, _ = run(stock, 0, want, tx0={a: model.tx[a] for a in tx_in}, mon=mon)
        rm, hm, _ = run(m5, left, loop=loop, mon=mon)
        ok = hs[0] == "stop" and hm[0] == "stop"
        # ASTATX: wr_pvmix saves ASTAT on entry and restores it on exit (every bit, on the
        # instrument). The emulator keeps a partially known ASTATX as a PartialConst, saves it
        # to memory as Unknown and so cannot restore it; after the Overbridge add's float
        # multiplies the multiplier's four flag bits (MN MV MU MI) read back as unknown, the
        # values agreeing. So ASTATX is compared on the bits both runs know; every other
        # register exactly.
        ax = fx.UREG_CODES["ASTATX"]

        def _known_equal(a, b):
            if a == b:
                return True
            ma, mb = getattr(a, "mask", None), getattr(b, "mask", None)
            if ma is None or mb is None:
                return False
            m = ma & mb
            return (a.bits & m) == (b.bits & m)
        same_regs = ok and set(rm.state.uregs) == set(rs.state.uregs) and all(
            rm.state.uregs[k] == rs.state.uregs[k] if k != ax else _known_equal(rm.state.uregs[k], rs.state.uregs[k])
            for k in rs.state.uregs)
        diff = sorted(a for a in set(rm.state.overlay) | set(rs.state.overlay)
                      if rm.state.overlay.get(a) != rs.state.overlay.get(a))
        mixr = range(SM.MIX_BUF, SM.MIX_BUF + 256)
        # the overlay holds load (byte) addresses: DM + 0x28000000
        # the twin table B is loaded as zeros by the build and copied by the hook (step 4t proves it
        # ends as stock's), so its span differs from stock's image by design
        twin = range(dsp.TWIN_B, dsp.TWIN_B + dsp.TWIN_BYTES)
        # 2026-11-12: likewise the stock delay's control words and chorus's state, which the build keeps in L2 (init_on copies it there, as
        # the build's init leaves it; the stockout step compares what the chorus makes of it)
        chorus = range(dsp.FX_DM, dsp.FX_DM + dsp.FX_BYTES)
        twin = [*twin, *chorus]
        stray = [a for a in diff if a not in twin and a - dsp.LOAD_ALIAS not in twin
                 and not any(o <= a - dsp.LOAD_ALIAS < o + 4 or o <= a < o + 4 for o in own)]
        got = mix(rm)
        checks[f"{name}: both make the call and come back after it"] = ok
        checks[f"{name}: every register as stock's"] = same_regs
        checks[f"{name}: every word written as stock's (given the mixed block), but the preview's own"] = ok and not stray
        if stray:
            print(f"    {name}: stray words {[hex(a) for a in stray[:12]]} ({len(stray)})", flush=True)
        checks[f"{name}: the mix as the model's ({min(left, 16)} words added)"] = ok and got == want
        tap = [m2.word(rm.state, SM.MAIN_TAP + 4 * k) or 0 for k in range(64)]
        checks[f"{name}: v0.37: the MAIN tap holds the mix as it came, before the preview"] = ok and tap == mix_in
        txg = {a: (m2.word(rm.state, a) or 0) & 0xFFFFFFFF for a in list(tx_in) + list(tx_other)}
        tx_want = tx_formula(left) if not loop else None
        checks[f"{name}: Overbridge main (TX slots 0/1) as the model's"] = ok and txg == {
            a: v & 0xFFFFFFFF for a, v in model.tx.items()}
        if tx_want is not None:
            checks[f"{name}: Overbridge main = stock's + TRUNC(preview x 1.4286 x 2^31), saturating"] = ok and all(
                txg[a] == tx_want[a] for a in tx_in)
        checks[f"{name}: the other TX slots and the other page untouched"] = ok and all(
            txg[a] == v for a, v in tx_other.items())
        if left == 0:                           # (v0.59: MON's cases too: MON adds to the mix only)
            checks[f"{name}: Overbridge main untouched"] = ok and all(txg[a] == v for a, v in tx_in.items())
        out.setdefault("tx_changed", {})[name] = sum(1 for a in tx_in if txg[a] != tx_in[a])
        if left == 0 and mon is None:
            checks["none: the mix untouched"] = ok and got == mix_in
        if loop:                                # v0.30: at its end it starts again
            checks["loop: at its end the preview starts again (pva back at its start, pvn its length)"] = (
                (pva, pvn) == (REC_AT, left))
        checks[f"{name}: pva, pvn moved on as the model's"] = ok and (
            m2.word(rm.state, C["pva"]), m2.word(rm.state, C["pvn"])) == (pva, pvn)
        rd = {k: (rs.state.uregs.get(k), rm.state.uregs.get(k)) for k in set(rs.state.uregs) | set(rm.state.uregs)
              if rs.state.uregs.get(k) != rm.state.uregs.get(k)}
        out[name] = {"how": [str(x) for x in hm], "stray": [hex(a) for a in stray[:8]],
                     "regs_differing": {str(k): [str(a), str(b)] for k, (a, b) in list(rd.items())[:12]}}
        if os.environ.get("PVMIX_DEBUG"):
            print(name, out[name])
    return {"ok": all(checks.values()), "checks": checks, "numbers": out}


def step_mainrec(init, sound, machines, blocks) -> dict:
    """v0.38 (the testers: "the recorder with SRC MAIN gets no signal", "FUNC + YES in TRIM
    never plays", "what I record does not play"): the recorder, MAIN, its TRIM preview and
    its playback in the order the instrument runs them, block after block: the per-block
    routine (sw 0x1c2712: the voices, our code with the recorder, the stock's master mix),
    then the driver's master-mix call from its site (sw 0x1c9fd2: wr_pvmix, then the stock's
    0x1c9d3f into the SPORT page), the state carried from each to the next. The runner does
    not model the stock's FX and master path (docs/waverider-dsp-silence.md: its master goes
    NaN), so the master mix is poked into MIX_BUF where the stock leaves it whole (after sw
    0x1c1f1e returns, sw 0x1c3064): a known stereo signal, as a pattern's mix. RECORD NOW,
    MAIN L+R, into a regular slot (SAMP 6, as rec.c's first empty slot), STOP; then the
    TRIM preview (CMD_PREVIEW slot, first, end, as rec.c's preview(1)); then the slot on a
    ONESHOT track once the count covers it (link.c's K_HEAD). Checks: the recording is the
    mix (one block late: the tap is the last block's) within 2 LSB and not silence; the
    SPORT page carries the mix plus the preview at an eighth (int16 / 262144) while it plays; the slot
    plays back."""
    import math as _m
    n = 10
    ONE = SM.TYPE_OF["ONESHOT"]
    slot = 5
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    mixL = [0.4 * _m.sin(2 * _m.pi * 220 * k / 48000) for k in range(32 * (n + 8))]
    mixR = [0.3 * _m.cos(2 * _m.pi * 330 * k / 48000) for k in range(32 * (n + 8))]

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def command(r, seq, cmd, src=0, chan=0, thres=0, last=0):
        for k, w in enumerate((seq, cmd, src, chan, thres, last)):
            m2.poke(r.state, cmd_at + 4 * k, w)
    cur = {"b": 0}

    def at_dispatch(r):
        b = cur["b"]
        if b == 0:                               # NOW, MAIN (1), L+R, into SAMP 6 at 0x8000 x 512
            command(r, 21, SM.CMD_NOW, src=1, chan=0 | 0x8000 << 8, last=slot << 24 | SM.REC_FRAMES)
        if b == n:
            command(r, 22, SM.CMD_STOP)
        if b == n + 1:                           # TRIM's FUNC + YES: the slot, START 0, END its frames
            command(r, 23, SM.CMD_PREVIEW, src=slot, chan=0, thres=32 * n)
        if b == n + 4:                           # the ColdFire's K_HEAD: the count covers the slot
            m2.poke(r.state, dsp.SMP_POOL_DDR + 4, max(slot + 1, m2.word(r.state, dsp.SMP_POOL_DDR + 4) or 0))

    def at_master(r):                            # the stock's master mix, whole: our known one
        b = cur["b"]
        for k in range(32):
            m2.poke(r.state, SM.MIX_BUF + 4 * k, bits(mixL[32 * b + k]))
            m2.poke(r.state, SM.MIX_BUF + 0x80 + 4 * k, bits(mixR[32 * b + k]))

    def frame(b):
        if b < n + 4:
            return base_frame(sound, machines, t0=0, trigger=b == 1).to_bytes()
        return base_frame(sound, machines, t0=ONE, trigger=b == n + 5,
                          overrides=smp_words({SM.SAMP_REC: slot + 1})).to_bytes()
    state, taps, taken, dac, played, halt = init, [], [], [], [], None
    page_l = 0x2C0478
    for b in range(n + 8):
        cur["b"] = b
        rr = run_blocks(state, lambda _b, b=b: frame(b), 1,
                        extra_hooks={m3.DISPATCH: at_dispatch, 0x1C3064: at_master})
        if not rr["ok"]:
            halt = rr.get("halt")
            break
        if b >= n + 5:
            played += smp_series(rr, 0)
        st0 = rr["state"]
        taken.append([V.bits_f32(m2.word(st0.state, SM.MIX_BUF + 4 * k) or 0) for k in range(64)])
        idx = m2.word(st0.state, 0x268A38) or 0
        r = st0.fresh_call(dsp.PVMIX_SITE_SW, regs={"R4": page_l + (idx << 8), "R13": 4})
        how = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9D3F])
        if how[0] == "stop":
            if r.state.call_stack and r.state.call_stack[-1] == dsp.PVMIX_SW + (len(dsp.pvmix_object()) - 6) // 2:
                r.state.call_stack[-1] = 0x1C9FDB
            how = fx.run(r, 400000, fx.Fixups(), stop_at=[0x1C9FDB])
        if how[0] != "stop":
            halt = f"the master-mix call: {how[0]} at block {b}"
            break
        taps.append([V.bits_f32(m2.word(r.state, SM.MAIN_TAP + 4 * k) or 0) for k in range(64)])
        base = page_l + (idx << 8)
        dac.append([((m2.word(r.state, base + 8 * k + 4 * c) or 0) ^ 0x80000000) - 0x80000000
                    for k in range(32) for c in (0, 1)])
        state = r
    ok = halt is None
    words, got = [0] * 4, []
    if ok:
        ent = dsp.SMP_POOL_DDR + 8 + 16 * slot
        words = [m2.word(state.state, ent + 4 * k) or 0 for k in range(4)]
        for k in range(words[1] // 2):
            w = m2.word(state.state, words[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got.append((h - 65536 if h >= 32768 else h) / 32768.0)
    q = lambda x: max(-32768, min(32767, int(min(0.999969, max(-1.0, x)) * 32768.0))) / 32768.0   # noqa: E731
    # the tap the recorder reads in block b is block b - 1's mix: block 0 records the tap as
    # the snapshot left it, then the mix of blocks 0 .. n - 2
    want = [q((mixL[k] + mixR[k]) * 0.5) for k in range(32 * (n - 1))]
    close = ok and len(got) >= 32 * n and max(abs(a - b) for a, b in zip(got[32:32 * n], want)) <= 2 / 32768
    # the preview: frames [0, 32 n) at PV_LEVEL (int16 / 262144: 1/8 of int16 / 32768; half until
    # the 12 dB cut), 32 a block from block n + 1's master mix
    PV_LEVEL = 0.125
    pv_ok = False
    if ok and len(dac) > n + 2:
        diffs = []
        for j, b in enumerate((n + 1, n + 2)):
            for k in range(32):
                f = 32 * j + k
                for c, mx in ((0, mixL), (1, mixR)):
                    heard = dac[b][2 * k + c] / 2147483648.0
                    diffs.append(abs(heard - mx[32 * b + k] - got[f] * PV_LEVEL))
        pv_ok = max(diffs) < 1e-4 and max(abs(x) for x in got[:64]) > 0.05
    f32 = lambda x: V.bits_f32(bits(x))         # noqa: E731  (as the DSP holds it)
    # the tap is MIX_BUF as the master-mix call takes it, bit for bit. That is the poked mix after the stock's
    # 32-sample master stage (sw 0x1c30be, in place over MIX_BUF: 1/0.7 then 0.7 in its linear range, so +-1 ULP
    # on some samples). Before G13/G14 the runner ran that stage with I4 = I6 = 0 and the tap equalled the poke.
    def dev(b, t, k):
        return abs(t[k] - f32((mixL if k < 32 else mixR)[32 * b + k % 32]))
    mix_dev = max((dev(b, t, k) for b, t in enumerate(taps) for k in range(64)), default=1.0)
    off_blocks = sorted({b for b, t in enumerate(taps) for k in range(64) if dev(b, t, k) >= 1e-6})
    tap_ok = ok and len(taken) == len(taps) and all(t == w for t, w in zip(taps, taken)) and mix_dev < 1e-6
    back = max((abs(x) for x in played), default=0.0)
    checks = {
        "every block ran, through the per-block routine and the driver's master-mix call": ok,
        "the MAIN tap is each block's whole master mix, as the master-mix call takes it": tap_ok,
        "MAIN, L+R, into SAMP 6 (a regular slot): its entry, 32 n frames, int16 in the recordings' area":
            ok and words[0] == dsp.SMP_POOL_DDR + SM.REC_OFFSET + 0x8000 * 512 and words[1] == 32 * n
            and words[3] & 0xFF == SM.FMT_I16,
        "the recording is the mix, one block late, within 2 LSB, and not silence":
            bool(close) and max(abs(x) for x in got[32:32 * n]) > 0.2,
        "TRIM's preview (FUNC + YES): the SPORT page carries the mix plus the recording at an eighth (-18 dB)": pv_ok,
        "the slot plays on a ONESHOT track once the count covers it": back > 0.05,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"halt": halt, "entry": [hex(w) for w in words], "back_peak": round(back, 4),
                        "blocks": len(taps), "tap_vs_poked_max": mix_dev, "tap_off_blocks": off_blocks}}


def step_recwhole(init, sound, machines, blocks, n=None) -> dict:
    """v0.39 (paQ and the owner on v0.38: "it only records one step and leaves the rest
    blank", MAIN or a track, the stored take the length asked for, its sound only in its
    first fraction; and "THRES 0 still triggers"). Every recording the runner made before
    ran 10..12 blocks with nothing else on the link and checked that it played: none ran
    while the ColdFire's loader worked. v0.38's count fix makes the loader work at every
    take's start (smp_count_cover: K_HEAD, 8 bytes, then checked by CMD_VERIFY), and the
    DSP took ANY new command's words 2..4 as the recorder's source, channel and threshold:
    VERIFY's (offset 0, 2 words, 0) made it IN, R, threshold 0 for the rest of the take, and
    an armed take started on the input's own hiss.

    Here each take runs as the instrument makes it, with the ColdFire's traffic as v0.38
    sends it (RECWHOLE_TRAFFIC=0: none, as before v0.38): the record command, K_HEAD's count
    and its VERIFY, a 64 KB chunk's VERIFY (LOAD TO PROJECT), a +DRIVE preview held and let
    go, a SCAN, then STOP and the save's SEND. The inputs are a real unit's: IN carries an
    input's hiss, DC offset and 50 Hz hum throughout (-45 dB, nothing played into it); MAIN idles on a
    reverb/delay tail with dither before the take's sound; every source has its own signal,
    so a take that changes source is caught wherever it does. Checks, per take, over its
    whole length: the entry's frame count is the take's, every frame its source's within
    2 LSB; an ARM starts on the sound's first block, not on the hiss or the tail. Takes of
    64 blocks here (the emulated SHARC's cost: about 10 s a block, the step an hour); the same takes 2 s long,
    and a second of hum or of a tail at THRES 0, run on the model (test_sampler.py, v039_*),
    which the runner holds this code to. On v0.38's code every take here keeps 96 frames of
    its source, then IN's right channel."""
    import math as _m
    n = n or int(os.environ.get("RECWHOLE_BLOCKS", "64"))
    traffic = os.environ.get("RECWHOLE_TRAFFIC", "1") != "0"
    quiet = 52                                       # ARM: blocks of idle input before the sound (v0.39's
                                                     # THRES 0 learns its floor over the first 48)
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    ONE = SM.TYPE_OF["ONESHOT"]
    g = SM.TRK_GAIN
    main_tap = getattr(SM, "MAIN_TAP", SM.MIX_BUF)

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]

    def q(x):
        return max(-32768, min(32767, int(min(0.999969, max(-1.0, x)) * 32768.0))) / 32768.0

    def hiss(k, ch):                                 # an input's noise, DC and 50 Hz hum: about -45 dB
        return (0.0015 + 0.0012 * ((((k + 977 * ch) * 2654435761) >> 7 & 0xFFFF) / 32768.0 - 1.0)
                + 0.004 * _m.sin(2 * _m.pi * 50 * k / 48000))

    def tail(k, ch):                                 # MAIN idle: a reverb tail, dither (-50 dB)
        return (0.002 * _m.exp(-k / 20000.0) * _m.sin(2 * _m.pi * (90 + 7 * ch) * k / 48000)
                + 0.0004 * ((((k + 31 * ch) * 40503) >> 3 & 0xFF) / 128.0 - 1.0))

    def source(sid, k, ch, armed_take):
        """source SID's input, frame K, channel CH (as the DSP holds it, a track x TRK_GAIN
        undone). An armed take's sources are idle until block QUIET"""
        on = 1.0 if not armed_take or k >= 32 * quiet else 0.0
        z = 2 * _m.pi * (k - 32 * quiet) / 48000       # (the sound at its crest on its first frame)
        if sid == 0:
            return hiss(k, ch) + on * 0.45 * _m.cos((700 if ch == 0 else 1100) * z)
        if sid == 1:
            return tail(k, ch) + on * 0.6 * _m.cos((220 if ch == 0 else 330) * z)
        t = sid - 2
        return on * (0.62 + 0.01 * t) * _m.cos((150 + 40 * t) * z + (-0.5 if ch == 0 else 0.5))

    def frames_b(b):
        return base_frame(sound, machines, t0=ONE, trigger=False, overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()

    def take(cmd, src, chan, thres, slot, place, armed_take):
        cur = {"b": 0, "seq": 40}

        def command(r, c, w2=0, w3=0, w4=0, w5=0):
            cur["seq"] += 1
            for k, w in enumerate((cur["seq"], c, w2, w3, w4, w5)):
                m2.poke(r.state, cmd_at + 4 * k, w)

        def at_dispatch(r):
            b = cur["b"]
            if b == 0:
                command(r, cmd, src, chan | place << 8, thres, slot << 24 | SM.REC_FRAMES)
            if traffic:
                if b == 2:                           # K_HEAD: the magic and the count, then its VERIFY
                    m2.poke(r.state, dsp.SMP_POOL_DDR + 4,
                            max(slot + 1, m2.word(r.state, dsp.SMP_POOL_DDR + 4) or 0))
                if b == 3:
                    command(r, SM.CMD_VERIFY, 0, 2)
                if b == n // 3:                      # LOAD TO PROJECT's chunk, checked
                    command(r, SM.CMD_VERIFY, SM.DATA_OFFSET // 4, 0x4000)
                if b == n // 2:                      # a +DRIVE preview held, and let go
                    command(r, SM.CMD_PREVIEW, SP.PREVIEW_AT, 0x10000, 4800)
                if b == n // 2 + 2:
                    command(r, SM.CMD_PREVIEW, SP.PREVIEW_AT, 0, 0)
                if b == 2 * n // 3:                  # a SCAN (tools/dn2diag.py)
                    command(r, SM.CMD_SCAN, dsp.SMP_POOL_DDR, 64)
            if b == n:
                command(r, SM.CMD_STOP, src, chan, thres)
            if traffic and b == n + 1:               # the save reads it back
                command(r, SM.CMD_SEND, (SM.REC_OFFSET + place * 512) // 4, 0x100)
            for k in range(32):
                x = 32 * b + k
                for ch in (0, 1):
                    m2.poke(r.state, SM.IN_BUF + 0x80 * ch + 4 * k, bits(source(0, x, ch, armed_take)))
                    m2.poke(r.state, main_tap + 0x80 * ch + 4 * k, bits(source(1, x, ch, armed_take)))
                    for t in range(16):
                        m2.poke(r.state, SM.TRK_BUF + SM.TRK_STRIDE * t + 0x80 * ch + 4 * k,
                                bits(source(2 + t, x, ch, armed_take) * g))
            cur["b"] += 1
        rr = run_blocks(init, frames_b, n + 3, extra_hooks={m3.DISPATCH: at_dispatch})
        if not rr["ok"]:
            return None, [], [], rr.get("halt")
        st = rr["state"].state
        ent = dsp.SMP_POOL_DDR + 8 + 16 * slot
        words = [m2.word(st, ent + 4 * k) or 0 for k in range(4)]
        got = []
        for k in range(words[1] // 2):
            w = m2.word(st, words[0] + 4 * k) or 0
            for h in (w & 0xFFFF, w >> 16):
                got.append((h - 65536 if h >= 32768 else h) / 32768.0)
        rr.pop("state", None)

        def want_frame(x):
            lft, rgt = source(src, x, 0, armed_take), source(src, x, 1, armed_take)
            if src >= 2:
                lft, rgt = lft * g * (1.0 / g), rgt * g * (1.0 / g)
            if chan == 1:
                rgt = lft
            elif chan == 2:
                lft = rgt
            return q((lft + rgt) * 0.5)
        start = 32 * quiet if armed_take else 0
        return words, got, [want_frame(x) for x in range(start, 32 * n)], None

    runs = (                                         # name, command, source, channel, THRES word, slot, place, armed
        ("MAIN L+R, RECORD NOW", SM.CMD_NOW, 1, 0, 33, 5, 0x0000, False),
        ("TRK3 MONO L, RECORD NOW", SM.CMD_NOW, 2 + 2, 1, 33, 6, 0x2000, False),
        ("IN L+R, RECORD NOW", SM.CMD_NOW, 0, 0, 33, 9, 0x8000, False),
        ("MAIN L+R, ARM at THRES 0", SM.CMD_ARM, 1, 0, 33, 7, 0x4000, True),
        ("IN L+R, ARM at THRES 0 (the input's hiss and DC)", SM.CMD_ARM, 0, 0, 33, 10, 0xA000, True),
        ("TRK3 L+R, ARM at THRES 60", SM.CMD_ARM, 2 + 2, 0, 16383, 8, 0x6000, True),
    )
    checks, numbers = {}, {}
    for name, cmd, src, chan, thres, slot, place, armed_take in runs:
        words, got, want, halt = take(cmd, src, chan, thres, slot, place, armed_take)
        if words is None:
            checks[f"{name}: ran"] = False
            numbers[name] = {"halt": halt}
            continue
        nw = len(want)
        bad = [k for k, (x, y) in enumerate(zip(got, want)) if abs(x - y) > 2 / 32768]
        late = got[-32 * 4:]
        what = (f"{name}: {nw} frames ({nw / 48000:.2f} s, the link at work throughout), every one its "
                "source's within 2 LSB, start to end")
        if armed_take:
            what += "; armed through the idle input, started on the sound's first block"
        checks[what] = words[1] == nw and len(got) == nw and not bad and max((abs(x) for x in late), default=0) > 0.1
        numbers[name] = {"entry": [hex(w) for w in words], "frames": words[1], "want": nw,
                         "wrong": len(bad), "first_wrong": bad[0] if bad else None,
                         "first_wrong_s": round(bad[0] / 48000, 4) if bad else None,
                         "late_peak": round(max((abs(x) for x in late), default=0), 4)}
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"blocks": n, "traffic": traffic, **numbers}}


def step_mainsrc(init, sound, machines, blocks) -> dict:
    """v0.37 (the owner: resampling MAIN L+R records an empty sample): the main mix buffer
    (MIX_BUF) as our recorder sees it (at our sampler's entry) and as the master mix call
    sees it (at the preview mixer's site), with a stock FM Tone track sounding"""
    seen = {"smp": [], "pvmix": []}

    def peak(r):
        return V.peak([V.bits_f32(m2.word(r.state, SM.MIX_BUF + 4 * k) or 0) for k in range(64)])   # (NaN if any is)

    def at_smp(r):
        seen["smp"].append(peak(r))

    def at_pv(r):
        seen["pvmix"].append(peak(r))

    def fb(b):
        return base_frame(sound, machines, t0=0, trigger=b == 1).to_bytes()
    rr = run_blocks(init, fb, 8, extra_hooks={dsp.SMP_SW: at_smp, dsp.PVMIX_SW: at_pv})
    nums = {k: [round(x, 5) for x in v] for k, v in seen.items()}
    print(f"    MIX_BUF peak at our sampler's entry: {nums['smp']}", flush=True)
    print(f"    MIX_BUF peak at the master mix call:  {nums['pvmix']}", flush=True)
    return {"ok": rr["ok"], "checks": {"ran": rr["ok"]}, "numbers": nums}


def step_tdm(init, sound, machines, blocks) -> dict:
    """The fast link's DSP end on the SHARC: the ColdFire's packets poked into slots 8..15
    of the TDM receive page the engine reads (DM 0x268a38 picks it), in both
    justifications, land in the pool, one a block; a packet with a wrong check, or one over
    the command block, writes nothing (the recorder's parts are written: v0.16); VERIFY's
    sums are the pool's; SEND streams the pool back through slots 14..15 of the transmit
    page, every word, decoded as the ColdFire decodes it; every sample track stays
    bit-exact.

    The transmit page is read right after the sample machines' program (at PING_SW, v0.26): the
    runner puts each block's frame where the codec's DAC page is (m4.unpack_call), which
    reaches over the transmit page's first 24 frames, before the next block's dispatch. On
    the instrument the frame arrives in its own SPI page (docs/research/sharc/link-research.md)."""
    import random
    rnd = random.Random(16)
    n = max(blocks, 12)
    base_w = (SM.DATA_OFFSET + 0x20000) // 4          # an unused stretch of the pool, words
    words = [rnd.randrange(1 << 32) for _ in range(SM.RX_WORDS * n)]
    ONE = SM.TYPE_OF["ONESHOT"]
    cmd_at = dsp.SMP_POOL_DDR + SM.CMD_OFFSET
    bad_at = 3                                        # the block whose packet's check is wrong
    cmd_blk = 5                                       # the block whose packet spans the command block
    verify_from, send_from = n + 2, n + 30
    total = send_from + (SM.RX_WORDS * n) // SM.TX_WORDS + 6
    state = {"b": 0, "pg": [], "tx": []}

    def command(r, rx, seq, cmd, a0, a1):         # v0.20: as the ColdFire sends it, by TDM
        for o, w in SL.rx_page(SL.rx_units(SM.CMD_OFFSET // 4, [seq, cmd, a0, a1, 0, 0], seq)).items():
            m2.poke(r.state, rx + o, w)

    def at_dispatch(r):
        b = state["b"]
        pg = (m2.word(r.state, SM.TDM_PAGE) or 0) & 1
        state["pg"].append(pg)
        rx = SM.TDM_RX + (pg << 11) + 32
        if b < n:
            off = base_w + SM.RX_WORDS * b
            u = SL.rx_units(off, words[SM.RX_WORDS * b:SM.RX_WORDS * (b + 1)], b)
            if b == bad_at:
                u[255] = (u[255] + 1) & 0xFFFF
            if b == cmd_blk:
                u = SL.rx_units(SM.CMD_OFFSET // 4 - 60, [0x5A5A5A5A] * SM.RX_WORDS, b)
            for o, w in SL.rx_page(u, high=b % 2 == 0).items():
                m2.poke(r.state, rx + o, w)
        else:
            for o in range(0, 32 * 64, 64):           # stock's zeros in slots 8..15
                for k in range(8):
                    m2.poke(r.state, rx + o + 4 * k, 0)
        if b == verify_from:
            command(r, rx, 21, SM.CMD_VERIFY, base_w, SM.RX_WORDS * n)
        if b == send_from:
            command(r, rx, 22, SM.CMD_SEND, base_w, SM.RX_WORDS * n)
        state["b"] += 1

    def after_smp(r):
        at = SM.TDM_TX + (state["pg"][-1] << 11) + 56
        state["tx"].append(SL.tx_decode(lambda o: m2.word(r.state, at + o) or 0))

    def frames(b):
        return base_frame(sound, machines, t0=ONE, trigger=(b == 1),
                          overrides=smp_words({SM.SAMP_REC: 1})).to_bytes()
    run = run_blocks(init, frames, total, extra_hooks={m3.DISPATCH: at_dispatch,
                                                       dsp.PING_SW: after_smp})
    ok = run["ok"]
    st = run["state"].state if ok else None

    def pool_word(w):
        return (m2.word(st, dsp.SMP_POOL_DDR + 4 * w) or 0) & 0xFFFFFFFF
    want = list(words)
    for blk in (bad_at, cmd_blk):                     # never written: the pool's zeros
        for k in range(SM.RX_WORDS * blk, SM.RX_WORDS * (blk + 1)):
            want[k] = 0
    got = [pool_word(base_w + k) for k in range(len(words))] if ok else []
    cmd_clean = ok and all(pool_word(SM.CMD_OFFSET // 4 - 60 + k) != 0x5A5A5A5A for k in range(SM.RX_WORDS))
    x = y = 0
    for w in want:
        x = (x + w) & 0xFFFFFFFF
        y = (y + x) & 0xFFFFFFFF
    stat = []
    if ok:
        for page in SM.REPLY_PAGES:
            h = []
            for k in range(8):
                w = m2.word(st, page + SM.REPLY_TAIL + 4 * k) or 0
                h += [w & 0xFFFF, w >> 16]
            stat.append(h)
    sent = {}
    for p in state["tx"]:
        if p:
            for k, w in enumerate(p[2:]):
                sent[p[0] + k] = w
    back = [sent.get(base_w + k) for k in range(len(words))]
    exact = smp_exact(run) if ok else (0, 1, 1)
    run.pop("state", None)
    checks = {
        "the run returns every block": ok,
        f"{n - 2} good packets (both justifications) put their words in the pool, one a block; "
        "the bad check's and the one over the command block wrote nothing": ok and got == want and cmd_clean,
        "VERIFY: the sums of the range, and its sequence, in both reply pages, checked": ok and all(
            h[15] == (SM.LINK_SEED + sum(h[:15])) & 0xFFFF and h[14] == 21
            and (h[10] | h[11] << 16) == x and (h[12] | h[13] << 16) == y for h in stat),
        "SEND: every word of the range back through slots 14..15, as the ColdFire decodes them":
            ok and back == want,
        "every sample track bit-exact to the model, every block": ok and exact[1] == exact[2] == 0,
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"status": stat, "packets_back": sum(1 for p in state["tx"] if p),
                        "pages": sorted(set(state["pg"])), "exact": exact, "halt": run.get("halt")}}


# -- step 4 -------------------------------------------------------------------------------------------

def _chorus_copy(state, image) -> None:
    """2026-11-12 (opt-stock): the snapshot's engine init ran stock's code, which put the delay's control words and the
    chorus's state in DDR at FX_DDR. The build's init (the bases and offsets re-pointed, dnfw.waverider.stockfx) puts
    the same words in L2 at FX_DM: every access is base-relative, and no word of L1, L2 or the FX's DDR holds an
    address inside the block after init (scratch/opt-stock ptrscan_fx.py: only a stack spill of the chorus base).
    So a build's run starts with them copied."""
    if not dsp.fx_patches():
        return                                  # a build without the move (stockfx.ENABLED off)
    _, at, _, new = dsp.fx_patches()[1]
    if image.memory.read(at, len(new)) != new:
        return                                  # stock, or a build without the move
    for k in range(0, dsp.FX_BYTES, 4):
        m2.poke(state, dsp.FX_DM + k, m2.word(state, dsp.FX_DDR + k) or 0)


def _twin_copy(state, image) -> None:
    """2026-11-10 (shrink): an image that loads the twin table at TWIN_A only has TWIN_B filled by
    entry_mark.asm before the per-block routine's first call; the runs here call that routine
    directly (sw 0x1c2712), so they start with B as the hook leaves it: B = A.
    step_twin runs the hook itself and checks it does exactly this."""
    if image.memory.read(dsp.TWIN_B, 4) == image.memory.read(dsp.TWIN_A, 4) \
            and image.memory.read(dsp.TWIN_B, dsp.TWIN_BYTES) == image.memory.read(dsp.TWIN_A, dsp.TWIN_BYTES):
        return                                  # stock, or a build that loads both
    for k in range(0, dsp.TWIN_BYTES, 4):
        m2.poke(state, dsp.TWIN_B + k, m2.word(state, dsp.TWIN_A + k))
    # (TWIN, the hook's own word, stays 0 here: these runs never enter the hook, and the word is
    # in the state span step 2 holds to the image)


# 2026-12-23: the second pass is entry_mark.asm's test of TWIN and every hook chained after it (mbx, park, the
# loader's power-on part ldrb): 93 instructions on 2.0 (13 + 11 + 47 + 22), over the 40 of 11-10 once mbx, ldrb and park
# joined the chain. A copy is 70,144. So the check is the copy itself, not a count: the second pass takes TWIN's jump
# to wr_emark_done and never runs wr_emark_copy or trackbuf.asm (entry_mark.asm: PLACEMENT IS FIXED).
EMARK_COPY_SW = dsp.EMARK_SW + 0x22            # 0x16f6a2 wr_emark_copy (4 instructions)
EMARK_DONE_SW = dsp.EMARK_SW + 0x37            # 0x16f6b7 wr_emark_done
TRACKBUF_SPAN_SW = 0x100                       # trackbuf.asm: 512 bytes of L1 from TRACKBUF_SW


def step_twin(snap, m2mach, m5: Image, stock: Image) -> dict:
    """The twin table (docs/design/dsp-load/dsp-room.md): from the post-init state on the build's image (B zero,
    as the stream fills it), the handler's call site through entry_mark.asm to the call: B ends as
    stock's B word for word, TWIN set, R4 the displaced load, R9 R10 I0 I1 as they were; a second
    pass copies nothing (B unchanged, a few instructions)."""
    regs = {f"R{k}": 0x01010101 * (k + 1) for k in range(16)}
    regs.update({"I0": 0x2DF000, "I1": 0x2DF100})
    r = fx.sr.load_snapshot(str(snap), m2mach.memory)
    r.data = m5.memory
    r.state = dataclasses.replace(r.state, concrete=m5.memory)
    zero_b = all(m2.word(r.state, dsp.TWIN_B + k) == 0 for k in range(0, dsp.TWIN_BYTES, 4))
    r = r.fresh_call(dsp.CALL_SITE_SW, regs=regs)
    how = fx.run(r, 400_000, fx.Fixups(), stop_at=[0x1C9FBC])
    first_steps = r.state.steps
    stock_b = [stock.memory.read(dsp.TWIN_B + k, 4) for k in range(0, dsp.TWIN_BYTES, 4)]
    got_b = [(m2.word(r.state, dsp.TWIN_B + k) or 0).to_bytes(4, "little") for k in range(0, dsp.TWIN_BYTES, 4)]
    reg = lambda n: (lambda v: v.value if isinstance(v, fx.Const) else None)(r.state.uregs[fx.UREG_CODES[n]])
    kept = all(reg(n) == regs[n] for n in ("R9", "R10", "I0", "I1"))
    r2 = r.fresh_call(dsp.CALL_SITE_SW, regs=regs)
    f2 = fx.Fixups()
    f2.last = collections.deque()                   # every PC of the second pass, not the last 80
    how2 = fx.run(r2, 400_000, f2, stop_at=[0x1C9FBC])
    second = list(f2.last)
    copied = any(EMARK_COPY_SW <= p < EMARK_COPY_SW + 4 or dsp.TRACKBUF_SW <= p < dsp.TRACKBUF_SW + TRACKBUF_SPAN_SW
                 for p in second)
    again = [(m2.word(r2.state, dsp.TWIN_B + k) or 0).to_bytes(4, "little") for k in range(0, dsp.TWIN_BYTES, 4)]
    checks = {
        "the build's image loads B as zeros (the stream's fill block)": zero_b,
        "the hook runs to the call (sw 0x1c9fbc)": how[0] == "stop",
        "B ends as stock's B, word for word": got_b == stock_b,
        "TWIN is TWIN_MAGIC": m2.word(r.state, dsp.TWIN_FLAG_DM) == dsp.TWIN_MAGIC,
        "R4 holds the displaced load (0x268438)": reg("R4") == 0x268438,
        "R9, R10, I0, I1 as they were": kept,
        "a second pass reaches the call and leaves B as it is": how2[0] == "stop" and again == got_b,
        "the second pass copies nothing (TWIN's jump to wr_emark_done; never wr_emark_copy or trackbuf)":
            EMARK_DONE_SW in second and not copied,
    }
    return {"ok": all(checks.values()), "checks": checks, "first_pass_instructions": first_steps,
            "second_pass_instructions": how2[2]}


def step_stock(snap, m2mach, m5: Image, stock: Image, sound, machines, blocks) -> dict:
    others = {1: 1, 2: 0, 3: 2, 4: 3}                       # WaveTone, FM Tone, FM Drum, Swarmer

    def frames(t0):
        return lambda b: base_frame(sound, machines, t0=t0, others=others, trigger=(b == 1),
                                    trigger_others=True).to_bytes()

    a = run_blocks(init_on(snap, m2mach, m5), frames(4), blocks)        # no type-5 track, M5 image
    b = run_blocks(init_on(snap, m2mach, stock), frames(4), blocks)     # the same, stock image
    c = run_blocks(init_on(snap, m2mach, m5), frames(5), blocks)        # track 0 type 5, M5 image
    d = run_blocks(init_on(snap, m2mach, m5), frames(SM.TYPE_OF["ONESHOT"]), blocks)   # track 0 ONESHOT
    e = run_blocks(init_on(snap, m2mach, m5), frames(SM.TYPE_OF["WERP"]), blocks)      # track 0 WERP
    # v0.33: each Monomachine machine on track 0 (the owner's v0.32 report: with one MnM track a
    # noise on every track's notes, the stock machines' and the input's): tracks 1-15 must stay
    # the stock run's, bit for bit, while it plays
    from dnfw.mnm import machines as MMx

    def mnm_frames(k):
        def f(b):
            fr = base_frame(sound, machines, t0=MMx.TYPES[k], others=others, trigger=(b == 1), trigger_others=True)
            for slot, w in mnm_words(k).items():
                fr.param(0, slot, w)
            return fr.to_bytes()
        return f
    mn = {MMx.NAMES[k]: run_blocks(init_on(snap, m2mach, m5), mnm_frames(k), blocks) for k in range(len(MMx.NAMES))}
    ok_runs = a["ok"] and b["ok"] and c["ok"] and d["ok"] and e["ok"] and all(x["ok"] for x in mn.values())
    mn_bad = {n: [t for t in range(1, 16) if any(blk[t] != sb[t] for blk, sb in zip(x["buffer_bits"], b["buffer_bits"]))]
              for n, x in mn.items()} if ok_runs else None
    # compared as bit patterns: the runner's FM Tone voice can produce NaN, and NaN != NaN
    all16 = ok_runs and a["buffer_bits"] == b["buffer_bits"]
    t1_15 = ok_runs and [blk[1:] for blk in c["buffer_bits"]] == [blk[1:] for blk in b["buffer_bits"]]
    active = [t for t in range(1, 16) if ok_runs and any(any(blk[t]) for blk in b["buffer_bits"])]
    nan = [t for t in range(16) if ok_runs and any(x != x for blk in b["buffers"] for x in blk[t])]
    checks = {
        "the five runs return every block": ok_runs,
        "no type-5 track: all 16 track buffers bit-identical, M5 image vs stock": all16,
        "track 0 type 5: tracks 1-15 bit-identical to the stock run": t1_15,
        "v0.13: track 0 ONESHOT (8), then WERP (9): tracks 1-15 bit-identical to the stock run":
            ok_runs and all([blk[1:] for blk in x["buffer_bits"]] == [blk[1:] for blk in b["buffer_bits"]]
                            for x in (d, e)),
        "v0.33: a Monomachine machine on track 0 (each of them): tracks 1-15 bit-identical to the stock run":
            ok_runs and not any(mn_bad.values()),
        "stock machines wrote their tracks (non-zero bits on at least one of tracks 1-4)":
            bool(set(active) & {1, 2, 3, 4}),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"others": others, "tracks_with_nonzero_bits_stock": active, "mnm_tracks_differing": mn_bad,
                        "tracks_with_nan_stock": nan,
                        "peaks_stock": [max((V.peak([x for x in blk[t] if x == x]) for blk in b["buffers"]), default=0)
                                        for t in range(16)] if ok_runs else None,
                        "loop_entries": {"m5_no_type5": a.get("loop_entries"), "stock": b.get("loop_entries"),
                                         "m5_type5": c.get("loop_entries")},
                        "halts": {k: r.get("halt") for k, r in (("a", a), ("b", b), ("c", c), ("d", d), ("e", e))
                                  if not r["ok"]}}}


# -- (step 6, PING, removed in v0.45; docs/ping.md) -----------------------------------------------------------------

PING_FIELDS = (0x1C8, 0x1CC, 0x1D0, 0x1EC, 0x1F0, 0x1F4, 0x1F8, 0x1FC, 0x204, 0x208)


def f32_of(word) -> float:
    return struct.unpack("<f", struct.pack("<I", (word or 0) & 0xFFFFFFFF))[0]


def bits_of(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def ping_settings(kind: int, *, freq=0x4800, res=0x6000, drive=0x4000, atk=0x0300, dec=0x5800,
                  curve=0x6800, strike=0x7f00, depth=0x4000, keyt=0) -> dict:
    """Frame parameter words for a FLTR page set to PING: param index -> 16-bit value
    (the stock filter parameters 66..79, frame.RECORD_FIELDS)."""
    return {66: int((kind + 0.5) / 4 * 32512), 67: freq, 68: res, 69: depth, 70: drive,
            71: atk, 72: dec, 73: curve, 74: strike, 79: keyt}


# v0.45: PING removed (owner, 2026-11-08): run_ping and step_ping went with it. ping.asm is
# now the shared tail alone (the register restore and the rejoin at 0x1c944c), still entered
# at PING_SW; ping_settings, f32_of, bits_of and PING_FIELDS stay for the steps below.


# -- step 7: SHFT (docs/design/effects/shft.md) -----------------------------------------------------------------

def shft_settings(mode: int, *, freq=0x5400, fdbk=0x0000, drive=0x3000, atk=0x0300, dec=0x5000,
                  mix=0x7f00, depth=0x4000, keyt=0) -> dict:
    """Frame parameter words for a FLTR page set to SHFT (the stock filter parameters)."""
    return {66: int((mode + 0.5) / 3 * 32512), 67: freq, 68: fdbk, 69: depth, 70: drive,
            71: atk, 72: dec, 73: mix, 79: keyt}


def run_filter_pair(init, sound, machines, blocks, ftypes, settings):
    """Track 0 (Waverider) and track 1 (WaveTone) on filter types FTYPES[0], FTYPES[1],
    with frame parameter words SETTINGS[0], SETTINGS[1], triggered on block 1; taps as
    run_ping's, at wr_ping's entry."""
    taps = []
    # v0.17: track 0's PERC voice is the Machinedrum's TRX-CY (a long ring, so a grain
    # scattered late still finds sound): its TYPE and its eight parameters, no effects
    cy = PM.NAMES.index("TRX-CY")
    source = {PERC_TYPE_SLOT: perc_type_word(cy)}
    for (_rid, slot, lo, top), x in zip(PM.PARAMS, PL.defaults("TRX-CY")):
        source[slot] = PL.word_of(x, top, lo)

    def at_entry(r):
        bufs = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]
        trig = (m2.word(r.state, TRIG_WORD) or 0) >> 16
        tap = {}
        for t in range(16):
            rec = V.track_record(t)
            tap[t] = {"before": [m2.word(r.state, bufs[t] + 4 * k) or 0 for k in range(BLOCK)],
                      "rec": {o: f32_of(m2.word(r.state, rec + o)) for o in PING_FIELDS},
                      "note": f32_of(m2.word(r.state, NOTE_CELL + 4 * t)),
                      "trig": bool(trig & (1 << t)),
                      "ftype": frame_word(r.state, FR.FILTER + 2 * t)}
        taps.append(tap)

    def frames(b):
        f = base_frame(sound, machines, t0=5, others={1: 1}, trigger=(b == 1), trigger_others=True,
                       overrides={WAV1: 0x3C00, **source, **settings[0]})
        f.header(FR.FILTER, 0, ftypes[0])
        f.header(FR.FILTER, 1, ftypes[1])
        f.sound(1, {**machines.get(1, {}), TUN1: TUN1_ZERO, **settings[1]})
        return f.to_bytes()
    run = run_blocks(init, frames, blocks, extra_hooks={dsp.PING_SW: at_entry})
    return run, taps


def step_shft(init, sound, machines, blocks) -> dict:
    """SHFT on its own (UP with feedback beside DOWN with the envelope), then beside PING
    (BOTH on track 0, PING VCFQ on track 1): every SHFT track bit-exact to
    dnfw.shft.live, every PING track still bit-exact to dnfw.ping.live."""
    from dnfw.ping import live as PL
    from dnfw.shft import live as SL
    PT, ST = PL.tables(), SL.tables()
    cases = {
        "UP+fdbk / DOWN+env": ((SL.FILTER_TYPE, SL.FILTER_TYPE),
                               (shft_settings(0, fdbk=0x7800), shft_settings(1, freq=0x3000, depth=0x7000))),
        "BOTH / PING VCFQ": ((SL.FILTER_TYPE, PL.FILTER_TYPE),
                             (shft_settings(2, freq=0x6000, mix=0x4000, keyt=0x7f00),
                              ping_settings(2, freq=0x3C00))),
    }
    results = {}
    for name, (ftypes, settings) in cases.items():
        run, taps = run_filter_pair(init, sound, machines, blocks, ftypes, settings)
        if not run["ok"] or len(taps) != blocks:
            results[name] = {"ok": False, "why": run.get("halt") or f"{len(taps)} entries"}
            continue
        sv = {t: SL.Voice() for t in range(16)}
        pv = {t: PL.Voice() for t in range(16)}
        mism, peaks, untouched, seen = {}, {}, True, set()
        for b, tap in enumerate(taps):
            after = run["machine"][b]
            for t in range(16):
                x = tap[t]
                if x["ftype"] == SL.FILTER_TYPE:
                    want = SL.block(sv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], ST)
                elif x["ftype"] == PL.FILTER_TYPE:
                    want = PL.block(pv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], PT)
                else:
                    untouched &= [bits_of(v) for v in after[t]] == x["before"]
                    continue
                seen.add((t, x["ftype"]))
                got = [bits_of(v) for v in after[t]]
                mism[t] = mism.get(t, 0) + sum(1 for g, w in zip(got, want) if g != bits_of(w))
                peaks[t] = max(peaks.get(t, 0.0), max(abs(v) for v in after[t] if v == v))
        results[name] = {"ok": True, "mismatches": mism, "peaks": peaks, "others_untouched": untouched,
                         "tracks": sorted(seen), "want": [(0, ftypes[0]), (1, ftypes[1])]}
    checks = {
        "SHFT runs on every track set to filter type 7, beside SHFT and beside PING":
            all(r.get("ok") and r["tracks"] == r["want"] for r in results.values()),
        "every SHFT track bit-exact to dnfw.shft.live, and PING beside it to dnfw.ping.live, "
        "fed the DSP's own inputs, in every block (UP, DOWN, BOTH)":
            all(r.get("ok") and not any(r["mismatches"].values()) for r in results.values()),
        "every SHFT / PING track is audible and bounded (0.001 < peak <= 1.0)":
            all(r.get("ok") and all(0.001 < p <= 1.0 + 1e-6 for p in r["peaks"].values())
                for r in results.values()),
        "tracks on other filter types pass through bit-identical":
            all(r.get("ok") and r["others_untouched"] for r in results.values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "want"} for k, v in results.items()}}


# -- step 7b: GRAN (docs/design/effects/gran.md) -----------------------------------------------------------------

GRAN_BLOCKS = 24                # 768 samples: grains start, overlap, end and read back the feedback


def gran_settings(mode: int, *, size=0x3000, dens=0x7f00, sprd=0x4000, drive=0x3000, fdbk=0,
                  mix=0x7f00) -> dict:
    """Frame parameter words for a FLTR page set to GRAN (the stock filter parameters)."""
    return {66: int((mode + 0.5) / 4 * 32512), 67: size, 68: dens, 69: sprd, 70: drive,
            71: fdbk, 73: mix}


def step_gran(init, sound, machines) -> dict:
    """GRAN in each mode, beside itself and beside SHFT: every GRAN track bit-exact to
    dnfw.grain.live (its buffer carried from block to block), SHFT beside it still
    bit-exact to dnfw.shft.live, every other track untouched."""
    from dnfw.grain import live as GL
    from dnfw.shft import live as SL
    GT, ST = GL.tables(), SL.tables()
    cases = {
        "NORM / UP+fdbk": ((GL.FILTER_TYPE, GL.FILTER_TYPE),
                           (gran_settings(0), gran_settings(1, size=0x1000, fdbk=0x6000, mix=0x5000))),
        "DOWN+sprd / REV": ((GL.FILTER_TYPE, GL.FILTER_TYPE),
                            # (v0.17: track 0's source is the MD's TRX-CY, which starts at the
                            # note: a spread of 0x7f00 put this case's one grain before it)
                            (gran_settings(2, sprd=0x2000, dens=0x2000), gran_settings(3, size=0x0800, dens=0))),
        "GRAN / SHFT": ((GL.FILTER_TYPE, SL.FILTER_TYPE),
                        (gran_settings(0, sprd=0x0400, fdbk=0x7f00), shft_settings(0, fdbk=0x7800))),
    }
    results = {}
    for name, (ftypes, settings) in cases.items():
        run, taps = run_filter_pair(init, sound, machines, GRAN_BLOCKS, ftypes, settings)
        if not run["ok"] or len(taps) != GRAN_BLOCKS:
            results[name] = {"ok": False, "why": run.get("halt") or f"{len(taps)} entries"}
            continue
        gv = {t: GL.Voice() for t in range(16)}
        sv = {t: SL.Voice() for t in range(16)}
        mism, peaks, untouched, seen = {}, {}, True, set()
        for b, tap in enumerate(taps):
            after = run["machine"][b]
            for t in range(16):
                x = tap[t]
                if x["ftype"] == GL.FILTER_TYPE:
                    want = GL.block(gv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], GT)
                elif x["ftype"] == SL.FILTER_TYPE:
                    want = SL.block(sv[t], [f32_of(w) for w in x["before"]], x["rec"], x["note"], x["trig"], ST)
                else:
                    untouched &= [bits_of(v) for v in after[t]] == x["before"]
                    continue
                seen.add((t, x["ftype"]))
                got = [bits_of(v) for v in after[t]]
                mism[t] = mism.get(t, 0) + sum(1 for g, w in zip(got, want) if g != bits_of(w))
                peaks[t] = max(peaks.get(t, 0.0), max(abs(v) for v in after[t] if v == v))
        results[name] = {"ok": True, "mismatches": mism, "peaks": peaks, "others_untouched": untouched,
                         "tracks": sorted(seen), "want": [(0, ftypes[0]), (1, ftypes[1])],
                         "grains_started": {t: gv[t].idx for t, ft in enumerate(ftypes)
                                            if ft == GL.FILTER_TYPE}}
    checks = {
        "GRAN runs on every track set to filter type 8, beside GRAN and beside SHFT":
            all(r.get("ok") and r["tracks"] == r["want"] for r in results.values()),
        "every GRAN track bit-exact to dnfw.grain.live, fed the DSP's own inputs, in every block of "
        f"{GRAN_BLOCKS} (NORM, UP, DOWN, REV; feedback; scatter), and SHFT beside it to dnfw.shft.live":
            all(r.get("ok") and not any(r["mismatches"].values()) for r in results.values()),
        "every GRAN / SHFT track is audible and bounded (0.001 < peak <= 1.0), and grains start":
            all(r.get("ok") and all(0.001 < p <= 1.0 + 1e-6 for p in r["peaks"].values())
                and all(n > 0 for n in r["grains_started"].values()) for r in results.values()),
        "tracks on other filter types pass through bit-identical":
            all(r.get("ok") and r["others_untouched"] for r in results.values()),
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {k: {kk: vv for kk, vv in v.items() if kk != "want"} for k, v in results.items()}}


# -- step 8: the Monomachine machines (v0.26, docs/design/md-mnm/mnm.md) ---------------------------------------

A2_NOTE2, A2_BLOCKS = 12, 40                    # ANALOG 2's glide runs: the second note's block, the length
A2_PARA_SLOT, A2_PARA_BLOCKS = 37, 24           # 2026-11-15: PARA's record (MOD), the PARA runs' length
A2_PARA_HELD = 80                               # PARA_a2: past the quiet test's 64 blocks (a member rests with its leader)
PARA_ENGINES = (("ANALOG2", "a2"), ("JUNO", "juno"))   # 2026-11-15: the engines PARA plays (para.ENGINES), the runs' tags
A2_ROUTE_FRAME = 0xA5A                          # the frame's route words: the track voice slot v plays, 0xa5a + 2 v
JUNO_OFF, JUNO_BLOCKS = 6, 64                    # JUNO's envelope runs (2026-11-12): the released one's note-off, the length


def _up_periods(x: list) -> list:
    """the distances between successive upward zero crossings of x (samples)"""
    ups = [i for i in range(1, len(x)) if x[i - 1] < 0.0 <= x[i]]
    return [b - a for a, b in zip(ups, ups[1:])]


def mnm_words(k: int, knobs=None) -> dict:
    """frame slot -> word for the Monomachine machine K's eight knobs (0..127, default its
    own defaults), on PERC's eight parameter records (as page.c's mnm_knob reads them)"""
    from dnfw.mnm import machines as MM
    knobs = MM.DEFAULTS[MM.NAMES[k]] if knobs is None else knobs
    words = PL.mnm_slot_words(k, knobs)          # 2026-11-11: MONOMACHINE's engines: ENGN on H, TUNE on page 2 H
    if MM.NAMES[k] == "DRONE":                   # 2026-11-11: q2 OCT at the start MACHINE SEL writes (octave 0;
        _rid, slot, lo, top = PM.FX_PARAMS[2]    # a page-2 word left 0 would be OCT -3)
        words[slot] = PL.knob_word(MM.MACHINES[k].DEFAULTS2[2], top, lo)
    if MM.NAMES[k] == "JUNO":                    # 2026-11-12: page 2 at the starts MACHINE SEL writes (ENV 0, its ADSR)
        for (_rid, slot, lo, top), x in zip(PM.FX_PARAMS, MM.MACHINES[k].DEFAULTS2):
            words[slot] = PL.knob_word(x, top, lo)
    return words


def _slim(run: dict) -> dict:
    """a run without the emulator's state (the Monomachine step keeps 16 runs: memory)"""
    run.pop("state", None)
    return run


def step_para(init, sound, machines) -> dict:
    """2026-11-16 (PARA as one voice): PARA alone, each engine (step mnm runs the same, among every machine): the
    runs bit-exact to the model and their checks (scripts/sharc_para_step.py). The slot chords' runs and checks above
    (a2_para_*, para_checks, para_inserts: the pilot's members as slots) are no longer run: no slot is a member"""
    return importlib.import_module("sharc_para_step").step(sys.modules[__name__], init, sound, machines)


def mnm_units() -> tuple[str, ...]:
    """step_mnm's units of work (2026-11-16, gate speed): each makes its own runs from the step's INIT"""
    from dnfw.mnm import machines as MM
    return (*(f"machine:{name}" for name in MM.NAMES), "silent", "drone-legato", "drone-oct", "a2-legato",
            *(f"para:{t}" for _e, t in PARA_ENGINES),   # PARA as one voice: sharc_para_step's runs, each engine
            "juno-env", "plaits-models", "plaits-walk", "mono-walk", "budget", "dynamic", "rest", "vo6-late")


# 2026-11-16 (gate speed): the step's parts, each a runner step of its own (the gate runs each in its own process,
# in parallel). Together they are every unit of mnm_units() exactly once (mnm_parts() asserts it). Grouped by the
# units' blocks and voices (the machines' runs about 70 s each on the farm), so no part is much longer than another;
# measured times: scripts/gate_times.json. (v0.56.3: PARA as one voice, sharc_para_step: a para unit is that
# engine's PV runs and guard run; the slot chords' parains units are gone with the code that ran them.)
MNM_PARTS = {"mnm-ma": ("machines:0:6", "silent"),
             "mnm-mb": ("machines:6:", "budget", "dynamic", "rest", "mono-walk", "vo6-late"),
             "mnm-drone": ("drone-legato", "drone-oct"),
             "mnm-a2": ("a2-legato",),
             "mnm-para-a2": ("para:a2",),
             "mnm-para-juno": ("para:juno",),
             "mnm-plaits": ("juno-env", "plaits-models", "plaits-walk")}


def drum_parts() -> dict[str, tuple[str, ...]]:
    """2026-12-04 (gate speed): DRUM's step in parts (sharc_drum_step.PARTS: each part's runs; together every run and
    every check of the whole step, which "drum" still runs in one process)"""
    return importlib.import_module("sharc_drum_step").drum_parts()


def rift_parts() -> tuple[str, ...]:
    """2026-12-19: RIFT's step in parts (sharc_rift_step.part_of: each case in one)"""
    return importlib.import_module("sharc_rift_step").PARTS


def mnm_parts() -> dict[str, tuple[str, ...]]:
    """MNM_PARTS with 'machines:A:B' as the machine units MM.NAMES[A:B]; every unit in exactly one part"""
    from dnfw.mnm import machines as MM
    out = {}
    for part, units in MNM_PARTS.items():
        got = []
        for u in units:
            if u.startswith("machines:"):
                lo, hi = (u.split(":") + [""])[1:3]
                got += [f"machine:{n}" for n in MM.NAMES[int(lo or 0):int(hi) if hi else None]]
            else:
                got.append(u)
        out[part] = tuple(got)
    flat = [u for us in out.values() for u in us]
    assert sorted(flat) == sorted(mnm_units()) and len(flat) == len(set(flat)), \
        ("MNM_PARTS must hold every unit of mnm_units() exactly once", sorted(set(mnm_units()) ^ set(flat)))
    return out


def step_mnm(init, sound, machines, blocks, units=None) -> dict:
    """Each Monomachine machine (its own machine type, PERC's voice) on track 0, beside the
    next one on track 1, and with every knob up: every such track's buffer and state
    bit-exact to dnfw.perc.program run on the DSP's memory at PERC's entry, every block;
    audible and bounded; an untriggered track silent; the DSP budget in track order. (Their
    pitch is test_perc_live's, on the same program in the model.)

    UNITS (2026-11-16, gate speed): None runs every unit of work (mnm_units()), as before; a set
    runs only those units, and each check is made on the runs this call made: a check over every
    run (or every machine) holds over this call's runs, a check on named runs is made where those
    runs are. Every run starts from INIT and reads nothing another unit made, so the parts of
    mnm_parts() together make every run and every check of the whole step, each on the same runs:
    the whole step's verdict on a check is the AND of the parts' verdicts on it."""
    from dnfw.mnm import machines as MM
    types = dict(enumerate(MM.TYPES))           # each voice's type (2026-11-11: MONOMACHINE's engines all its own)
    if units is not None:
        unknown = set(units) - set(mnm_units())
        assert not unknown, f"step_mnm: no unit {sorted(unknown)}"

    def want(unit):
        return units is None or unit in units

    def frames(k, note=0x3C00, trig=(1,), knobs=None, other=None):
        def fb(b):
            others = {1: types[other]} if other is not None else None
            f = base_frame(sound, machines, t0=types[k], overrides=mnm_words(k, knobs), note=note,
                           trigger=b in trig, others=others, trigger_others=True)
            if other is not None:
                f.header(FR.NOTE, 1, note)               # the same note on track 1
                for slot, w in mnm_words(other).items():
                    f.param(1, slot, w)
            return f.to_bytes()
        return fb

    runs = {}
    para_guard: dict = {}                       # 2026-11-15: PARA under the frame guard (not held to the model)
    for k, name in enumerate(MM.NAMES):
        if not want(f"machine:{name}"):
            continue
        t0 = time.perf_counter()
        runs[f"{name}"] = _slim(run_blocks(init, frames(k, other=(k + 1) % len(MM.NAMES)), blocks))
        runs[f"{name}_tops"] = _slim(run_blocks(init, frames(k, knobs=[127] * 8), blocks))
        print(f"    {name}: {round(time.perf_counter() - t0)} s", flush=True)
    if want("silent"):
        runs["silent"] = _slim(run_blocks(init, frames(0, trig=()), blocks))
    # 2026-11-10: DRONE's legato glide (GLID ~0.5): note 48 on at block 1, note 60 on at
    # block 12; "held": no note-off between (a held key, or HOLD's latch), "released": the voice's
    # note-off (frame +36, bit 0) at block 6. Bit-exact as above; after block 12 they must differ
    if "DRONE" in MM.NAMES:
        dk = MM.NAMES.index("DRONE")

        def drone_leg(released):
            def fb(b):
                f = base_frame(sound, machines, t0=types[dk], overrides=mnm_words(dk),
                               note=0x3000 if b < 12 else 0x3C00, trigger=False)
                if b in (1, 12):
                    f.put(FR.TRIG_NOTE, 1)               # note on, voice 0 (track 0's)
                if released and b == 6:
                    f.put(36, 1)                         # its note-off (amp gate off)
                f.param(0, 26, 64 << 8)                  # q0 GLID (AMD, 0..120)
                return f.to_bytes()
            return fb
        if want("drone-legato"):
            runs["DRONE_held"] = _slim(run_blocks(init, drone_leg(False), 24))
            runs["DRONE_released"] = _slim(run_blocks(init, drone_leg(True), 24))

        # 2026-11-11: DRONE's OCT (q2, EQF 0..100: 50 is 0, 65 +1, 35 -1), note 72 on at block 1: octave
        # 0, +1, -1; a turn to +1 at block 12 with no trig (112 blocks: the generators' increments follow
        # their targets in ~23 ms, Optimist's drone_follow, so the pitch slides up in ~70 ms); and a held
        # note whose second trig (block 12, the same note, GLID on) comes with OCT +1 (bit-exact only)
        def drone_oct(v0, v1=None, glide=False):
            def fb(b):
                f = base_frame(sound, machines, t0=types[dk], overrides=mnm_words(dk), note=0x4800, trigger=False)
                if b == 1 or (glide and b == 12):
                    f.put(FR.TRIG_NOTE, 1)
                f.param(0, 34, (v0 if v1 is None or b < 12 else v1) << 8)   # q2 OCT
                if glide:
                    f.param(0, 26, 64 << 8)              # q0 GLID
                return f.to_bytes()
            return fb
        for name, args, nb in ((("0", (50,), 24), ("+1", (65,), 24), ("-1", (35,), 24), ("turn", (50, 65), 112),
                                ("glide", (50, 65, True), 24)) if want("drone-oct") else ()):
            runs[f"DRONE_oct{name}"] = _slim(run_blocks(init, drone_oct(*args), nb))
    # 2026-11-11: ANALOG 2's legato glide (page 3: GLID on LEV2 slot 36, GLTY on TYPE slot 46): note 72 on at
    # block 1, note 84 at block A2_NOTE2; "held" no note-off between, "released" its note-off at block 6. One saw
    # (MIX 0), the filter open, GLID knob 30 (~9 ms, ~13 blocks). GLTY OFF, RATE, TIME
    if "ANALOG2" in MM.NAMES:
        ak = MM.NAMES.index("ANALOG2")
        a2_knobs = [0, 0, 0, 0, 127, 0, 0, 64]

        def a2_leg(released, glty):
            def fb(b):
                f = base_frame(sound, machines, t0=types[ak], overrides=mnm_words(ak, a2_knobs),
                               note=0x4800 if b < A2_NOTE2 else 0x5400, trigger=False)
                if b in (1, A2_NOTE2):
                    f.put(FR.TRIG_NOTE, 1)
                if released and b == 6:
                    f.put(36, 1)
                f.param(0, 36, 30 << 8)                  # GLID knob 30
                f.param(0, 46, glty << 8)                # GLTY 0 OFF, 1 RATE, 2 TIME
                return f.to_bytes()
            return fb
        for glty, gn in (((0, "OFF"), (1, "RATE"), (2, "TIME")) if want("a2-legato") else ()):
            runs[f"A2_held_{gn}"] = _slim(run_blocks(init, a2_leg(False, glty), A2_BLOCKS))
            runs[f"A2_released_{gn}"] = _slim(run_blocks(init, a2_leg(True, glty), A2_BLOCKS))

    pv = importlib.import_module("sharc_para_step")           # 2026-11-16: PARA as one voice (step para too)
    para_engines = tuple((e, t) for e, t in PARA_ENGINES if want(f"para:{t}"))   # (2026-11-16, gate speed: UNITS)
    runs.update(pv.runs(sys.modules[__name__], init, sound, machines, para_engines))
    para_guard.update(pv.guards(sys.modules[__name__], init, sound, machines, para_engines))
    # 2026-11-12: JUNO's VCF envelope (page 2 q0 ENV up, its ADSR at MACHINE SEL's starts): a saw at CUT 30 RES 60,
    # note 60 on at block 1; "held" no note-off, "released" its note-off at block JUNO_OFF (the release closes the
    # filter: the DN2's AMP envelope, not in this buffer, shapes the level)
    if "JUNO" in MM.NAMES:
        jk = MM.NAMES.index("JUNO")
        ENV_SLOT, ENV_LO, ENV_TOP = PM.FX_PARAMS[0][1:]

        def j_env(released):
            def fb(b):
                f = base_frame(sound, machines, t0=types[jk], overrides=mnm_words(jk, [32, 0, 0, 0, 30, 60, 0, 48]),
                               note=0x3C00, trigger=b == 1)
                f.param(0, ENV_SLOT, PL.knob_word(120, ENV_TOP, ENV_LO))
                if released and b == JUNO_OFF:
                    f.put(36, 1)
                return f.to_bytes()
            return fb
        if want("juno-env"):
            runs["JUNO_held"] = _slim(run_blocks(init, j_env(False), JUNO_BLOCKS))
            runs["JUNO_released"] = _slim(run_blocks(init, j_env(True), JUNO_BLOCKS))
    # 2026-11-09: every PLAITS model (MODL's choices past WS, which the default runs), triggered at
    # block 1 and again at block 4, its HARM/TIMB/MORP off-centre; and a track whose MODL changes
    # every two blocks through the models (each entry runs the model's init), bit-exact as above
    from dnfw.engines.plaits import plaits as PLm
    pk = MM.NAMES.index("PLAITS")
    for ix in (range(1, PLm.N_MODELS) if want("plaits-models") else ()):
        kn = [40, 90, 100, 0, 0, 0, 64, PLm.knob_of(ix)]                 # TUNE G, MODL H (2026-11-11)
        runs[f"PLAITS_{PLm.MODELS[ix]}"] = _slim(run_blocks(init, frames(pk, trig=(1, 4), knobs=kn), blocks))

    def plaits_walk(b):
        kn = [70, 30, 60, 0, 0, 0, 64, PLm.knob_of((b // 2) % PLm.N_MODELS)]
        return base_frame(sound, machines, t0=types[pk], overrides=mnm_words(pk, kn),
                          trigger=b % 2 == 1).to_bytes()
    if want("plaits-walk"):
        runs["PLAITS_walk"] = _slim(run_blocks(init, plaits_walk, max(blocks, 2 * PLm.N_MODELS + 2)))
    # 2026-11-11: MONOMACHINE (type 6) whose ENGN (page 1 H) turns to the next engine every three blocks, each at
    # its own knobs (a block with no trig after each turn: the old engine plays on until the note), bit-exact as above
    if MM.MONO_ENGINES and want("mono-walk"):
        n_eng = len(MM.MONO_ENGINES)

        def mono_walk(b):
            k = MM.MONO_FIRST + (b // 3) % n_eng
            return base_frame(sound, machines, t0=MM.MONO_TYPE, overrides=mnm_words(k),
                              trigger=b % 3 == 1).to_bytes()
        runs["MONO_walk"] = _slim(run_blocks(init, mono_walk, max(blocks, 3 * n_eng + 2)))
    # the budget: SID on tracks 0..3 at once; those whose cost fits PP.MNM_BUDGET in track
    # order play, the rest are silent
    sid = MM.NAMES.index("SID 6581")
    fits = PP.MNM_BUDGET // PP.MNM_COST["SID 6581"]

    def four(b):
        f = base_frame(sound, machines, t0=types[sid], overrides=mnm_words(sid), trigger=b == 1,
                       others={t: types[sid] for t in (1, 2, 3)}, trigger_others=True)
        for t in (1, 2, 3):
            for slot, w in mnm_words(sid).items():
                f.param(t, slot, w)
        return f.to_bytes()
    if want("budget"):
        runs["budget"] = _slim(run_blocks(init, four, blocks))

    # v0.29: dynamic voice allocation -- each new note on a new slot (0, 1, 2, 3 at blocks
    # 1, 3, 5, 7), the older voices still sounding: the newest always plays, and once more
    # than fit, the oldest are the ones silenced (before, the first slots kept the budget)
    def dyn(b):
        f = base_frame(sound, machines, t0=types[sid], overrides=mnm_words(sid), trigger=b == 1,
                       others={t: types[sid] for t in (1, 2, 3)})
        for t in (1, 2, 3):
            for slot, w in mnm_words(sid).items():
                f.param(t, slot, w)
            if b == 1 + 2 * t:
                f.trigger(t)
        return f.to_bytes()
    dyn_blocks = max(blocks, 9)
    if want("dynamic"):
        runs["dynamic"] = _slim(run_blocks(init, dyn, dyn_blocks))

    # v0.29: a voice whose sound has died away after the chain rests after
    # PP.MNM_QUIET_BLOCKS blocks -- no cost -- and its next note wakes it. The runner's AMP
    # never closes (no note-off), so the chain's silence is made right after track 0's amp
    # (its buffer zeroed there, as an AMP envelope that has closed would leave it, which is
    # what PERC's entry reads next block); the voice's own render, taken at the sample
    # machines' entry, is what the check reads after the wake
    # 2026-12-19 (the rest rule, docs/design/dsp-load/rest-rule.md): and the note let go at REST_OFF with REL 0, so
    # stock's envelope closes: a silent track alone no longer rests a voice. The control, the same silence with the
    # note held: the voice keeps its cost
    REST_AT = REST_OFF + REST_CLOSE + PP.MNM_QUIET_BLOCKS + 4
    seen_cost = {}

    def rest_frame(b, off=True):
        return let_go(base_frame(sound, machines, t0=types[sid], overrides=mnm_words(sid),
                                 trigger=b in (1, REST_AT)).to_bytes(), b, off)

    def rest_hook(r):
        seen_cost[len(seen_cost)] = m2.word(r.state, PP.ordw(PERC_L, PP.MNM_COSTS_OFF)) or 0

    def hush(r):                                # after the amp: the chain's block silent
        if len(seen_cost) <= REST_AT - 1:
            buf = m2.word(r.state, PP.BUFFERS) or 0
            for k in range(BLOCK):
                m2.poke(r.state, buf + 4 * k, 0)
    if want("rest"):
        rr = run_blocks(init, rest_frame, REST_AT + 3, extra_hooks={dsp.SMP_SW: rest_hook, AMP_RETURN: hush})
        rest_peak_after = max(V.peak(rr["perc"][b][0]["out"]) for b in (REST_AT, REST_AT + 1, REST_AT + 2)) \
            if rr["ok"] and all(0 in rr["perc"][b] for b in (REST_AT, REST_AT + 1, REST_AT + 2)) else 0.0
        rest_ok = rr["ok"] and seen_cost.get(REST_AT - 2) == 0 and seen_cost.get(2, 0) > 0 and rest_peak_after > 0.01
        rr.pop("state", None)
        rest_costs = dict(seen_cost)
        seen_cost.clear()
        rh = run_blocks(init, lambda b: rest_frame(b, off=False), REST_AT, extra_hooks={dsp.SMP_SW: rest_hook, AMP_RETURN: hush})
        held_ok = rh["ok"] and seen_cost.get(REST_AT - 2, 0) == rest_costs.get(2) and rest_costs.get(2, 0) > 0
        rh.pop("state", None)
    # upstream v1.16 (audit F62, trial AI): VO-6 with CONS 60 (consonant row 9) begins its vowel 68 blocks after its
    # strike, as the Monomachine does; the voice's own rest (dnfw.md.voice, 32 blocks) ended it before it began. Its own
    # run, not in RUNS (the model's bit-exact check is the machine's own runs')
    VO6_LATE = 84
    vo6_late = None
    if want("vo6-late"):
        vk = list(MM.DEFAULTS["VO-6"])
        vk[MM.MACHINES[MM.NAMES.index("VO-6")].PNAMES.index("CONS")] = 60
        vr = run_blocks(init, frames(MM.NAMES.index("VO-6"), knobs=vk), VO6_LATE)
        vo6_late = [V.peak(vr["perc"][b][0]["out"]) if 0 in vr["perc"][b] else 0.0 for b in range(VO6_LATE)] \
            if vr["ok"] else []
        vr.pop("state", None)
    ok_runs = all(r["ok"] for r in runs.values())
    exact = {k: perc_exact(r) for k, r in runs.items() if r["ok"]}
    names = [name for name in MM.NAMES if name in runs]          # the machines this call ran (all, UNITS None)
    peaks = {name: V.peak(perc_series(runs[name], 0)) if runs[name]["ok"] else None for name in names}
    budget = [V.peak(perc_series(runs["budget"], t)) if runs["budget"]["ok"] else None for t in range(4)] \
        if "budget" in runs else None
    # still sounding at the end (a voice that writes over its own words falls silent after
    # its first block, and its model with it: v0.26 WIP)
    late = {name: V.peak(perc_series(runs[name], 0)[-4 * BLOCK:]) if runs[name]["ok"] else None
            for name in names}
    other = {name: V.peak(perc_series(runs[name], 1)) if runs[name]["ok"] else None for name in names}
    silent = perc_series(runs["silent"], 0) if "silent" in runs else None
    n = {"exact_voice_blocks_out_state_mismatches": exact, "peaks": peaks, "peaks_track1": other,
         "instructions_per_block": {k: round(r.get("instructions", 0) / max(blocks, 1))
                                    for k, r in runs.items() if r["ok"]},
         "wall_s": {k: r.get("wall_s") for k, r in runs.items()},
         # 2026-11-11: each run's largest buffer sample (the "above 4.0" check below names no run)
         "buffer_max_abs": {k: round(max((abs(x) for blk in r["perc"] for v in blk.values() for x in v["out"]),
                                         default=0.0), 4) for k, r in runs.items() if r["ok"]},
         "halts": {k: r.get("halt") for k, r in runs.items() if not r["ok"]}}
    # 2026-11-13, the User: TB303 2x by default, its loudest corner accepted. TB303_tops (all eight knobs 127: CUT,
    # RES, ENV and ACC at their top, square, TUNE +24) peaks at 4.155 at 2x (3.771 at 4x) before it settles near
    # 1.45; that run alone may reach 4.3, every other run keeps 4.0.
    TOPS_LIMIT = {"TB303_tops": 4.3}
    checks = {}                                  # (2026-11-16: each check where its runs are: UNITS)
    if runs:
        checks["every run returns every block"] = ok_runs
        checks["every Monomachine track's buffer and state, every block of every run, are bit-exact to "
               "dnfw.perc.program run on the DSP's memory at PERC's entry"] = (
            ok_runs and all(v[0] > 0 and v[1] == 0 and v[2] == 0 for k, v in exact.items() if k != "silent")
            and ("silent" not in runs or exact.get("silent", (0, 1, 1))[1:] == (0, 0)))
    if names:
        checks["each machine sounds on track 0 and beside it on track 1 (peak > 0.005; VO-6's onset is 0.009)"] = (
            all(v is not None and v > 0.005 for v in list(peaks.values()) + list(other.values())))
        checks["each machine is still sounding in the run's last four blocks (peak > 0.005)"] = (
            all(v is not None and v > 0.005 for v in late.values()))
    if runs:
        checks["nothing is non-finite or above 4.0 in any buffer (TB303_tops: 4.3)"] = (
            ok_runs and all(math.isfinite(x) and abs(x) <= TOPS_LIMIT.get(k, 4.0) for k, r in runs.items()
                            for blk in r["perc"] for v in blk.values() for x in v["out"]))
    if silent is not None:
        checks["control: no trigger is silent (every sample 0)"] = bool(silent) and all(x == 0.0 for x in silent)
    if budget is not None:
        checks[f"the budget: of four SID tracks the first {fits} play, the rest are silent"] = (
            None not in budget and all(v > 0.01 for v in budget[:fits]) and all(v == 0.0 for v in budget[fits:]))
    if "DRONE" in runs:                          # 2026-11-10 (the User: DRONE crackles): a click detector, block boundaries
        ds = perc_series(runs["DRONE"], 0)       # (measured on 96 blocks: the largest boundary step 0.038, the note-on's one-off 0.42 at sample 70)
        steps = [abs(ds[b * BLOCK] - ds[b * BLOCK - 1]) for b in range(3, len(ds) // BLOCK)]
        checks["DRONE: no click at a block boundary after the onset (|x[n] - x[n-1]| <= 0.1 where a block starts, blocks 3..)"] = (
            runs["DRONE"]["ok"] and bool(steps) and max(steps) <= 0.1)
        n["drone_boundary_steps_max"] = round(max(steps), 4) if steps else None
    if "DRONE_held" in runs:                     # 2026-11-10: legato glides, a released note jumps
        hs, rs = perc_series(runs["DRONE_held"], 0), perc_series(runs["DRONE_released"], 0)
        # (from the note-off on, the released voice's amp releases and PERC's rest may hush it: the
        # two runs are compared up to the note-off, and from the second note's next block on)
        checks["DRONE: a note held into the next trig glides, a released one does not: "
               "the same until the note-off, different after the second note"] = (
            runs["DRONE_held"]["ok"] and runs["DRONE_released"]["ok"]
            and hs[:6 * BLOCK] == rs[:6 * BLOCK] and hs[13 * BLOCK:] != rs[13 * BLOCK:])
        n_drone = {"held_peaks": [round(V.peak(hs[b * BLOCK:(b + 1) * BLOCK]), 4) for b in range(24)],
                   "released_peaks": [round(V.peak(rs[b * BLOCK:(b + 1) * BLOCK]), 4) for b in range(24)]}
        n["drone_legato"] = n_drone
    if "DRONE_oct0" in runs:                     # 2026-11-11: OCT moves the pitch by octaves
        def ups(name, b0, b1):                   # rising zero crossings in blocks b0..b1-1
            s = perc_series(runs[name], 0)[b0 * BLOCK:b1 * BLOCK]
            return sum(1 for a, b in zip(s, s[1:]) if a < 0.0 <= b)
        z = {k: ups(f"DRONE_oct{k}", 4, 24) for k in ("0", "+1", "-1")}
        zt = (ups("DRONE_octturn", 4, 12) / 8.0, ups("DRONE_octturn", 80, 112) / 32.0)   # a block's, before / 68 blocks after
        oct_ok = all(runs[f"DRONE_oct{k}"]["ok"] for k in ("0", "+1", "-1", "turn", "glide"))
        checks["DRONE: OCT +1 doubles the note's rising zero crossings, -1 halves them (each within 25 %); "
               "a turn to +1 between trigs doubles them once the increments have followed (from 68 blocks on)"] = (
            oct_ok and z["0"] > 0
            and 1.5 <= z["+1"] / z["0"] <= 2.5 and 0.375 <= z["-1"] / z["0"] <= 0.625
            and zt[0] > 0 and 1.5 <= zt[1] / zt[0] <= 2.5)
        n["drone_octave_ups"] = {"oct": z, "turn": zt}
    if "A2_held_OFF" in runs:                    # 2026-11-11: ANALOG 2's legato glide
        a2 = {k[3:]: perc_series(r, 0) for k, r in runs.items() if k.startswith("A2_")}
        a2ok = all(r["ok"] for k, r in runs.items() if k.startswith("A2_"))
        cut, after = A2_NOTE2 * BLOCK, (A2_NOTE2 + 1) * BLOCK
        periods = {k: _up_periods(v[after:]) for k, v in a2.items()}
        # note 72 is 91.7 samples at the 48 kHz output, note 84 45.9: a glide plays the periods between
        between = {k: sum(1 for d in v if 52 <= d <= 80) for k, v in periods.items()}
        checks["ANALOG2 glide: before the second note every run is the same as GLTY OFF's (the first note jumps)"] = (
            a2ok and all(v[:cut] == a2[k.split("_")[0] + "_OFF"][:cut] for k, v in a2.items()))
        checks["ANALOG2 glide: a held note glides with RATE and with TIME (differs from OFF after it, and plays "
               "periods between the two notes' 92 and 46 samples, which OFF never does)"] = (
            a2ok and all(a2[f"held_{g}"][after:] != a2["held_OFF"][after:] for g in ("RATE", "TIME"))
            and between["held_OFF"] == 0 and between["held_RATE"] > 0 and between["held_TIME"] > 0)
        checks["ANALOG2 glide: a released note jumps (RATE and TIME bit-identical to OFF, every block)"] = (
            a2ok and a2["released_RATE"] == a2["released_OFF"] and a2["released_TIME"] == a2["released_OFF"])
        n["a2_glide_periods_between"] = between
        n["a2_glide_periods"] = {k: v[:24] for k, v in periods.items()}
    checks.update(pv.checks(sys.modules[__name__], runs, para_guard, n))   # 2026-11-16: PARA as one voice, each engine
    if "JUNO_held" in runs:                      # 2026-11-12: JUNO's VCF envelope
        jh, jr = perc_series(runs["JUNO_held"], 0), perc_series(runs["JUNO_released"], 0)
        jok = runs["JUNO_held"]["ok"] and runs["JUNO_released"]["ok"]
        cut = JUNO_OFF * BLOCK
        tail = (JUNO_BLOCKS - 8) * BLOCK
        def rms(x):
            return math.sqrt(sum(v * v for v in x) / len(x)) if x else 0.0
        # (measured 2026-11-12 on the runner: the last 8 blocks' RMS 0.175 released against 0.459 held, 0.38; the
        # peaks ring with the resonance, so the RMS is the measure)
        checks["JUNO envelope: held and released are the same until the note-off, and the release closes the "
               "filter (its last 8 blocks' RMS under 0.6 of the held one's)"] = (
            jok and jh[:cut] == jr[:cut] and rms(jh[tail:]) > 0.05 and rms(jr[tail:]) < 0.6 * rms(jh[tail:]))
        n["juno_env_tail_rms"] = {"held": rms(jh[tail:]), "released": rms(jr[tail:])} if jok else None
    if "dynamic" in runs:
        dynr = runs["dynamic"]

        def dpk(b, t):
            return V.peak(dynr["perc"][b][t]["out"]) if dynr["ok"] and t in dynr["perc"][b] else 0.0
        newest = [max(dpk(1 + 2 * k, k), dpk(2 + 2 * k, k)) for k in range(4)]   # (a SID note's onset can fall in the next block)
        last = [dpk(dyn_blocks - 1, t) for t in range(4)]
        checks["v0.29, dynamic allocation: each new note sounds by the block after its own; at the end the newest " \
               f"{fits} play and the oldest are silent"] = (
            all(v > 0.01 for v in newest) and all(v > 0.01 for v in last[4 - fits:])
            and all(v == 0.0 for v in last[:4 - fits]))
        n["dynamic_newest_peaks"], n["dynamic_last_peaks"] = newest, last
    if want("rest"):
        checks["v0.29: a voice whose sound has died away rests (no cost) and its next note wakes it"] = rest_ok
        checks["2026-12-19: ... the control: the same silence under a held note, and it does not rest"] = held_ok
        n["rest_costs"] = {k: rest_costs.get(k) for k in (2, REST_AT - 2, REST_AT + 1)}
        n["rest_peak_after"] = rest_peak_after
    if vo6_late is not None:
        checks["upstream v1.16 (audit F62): VO-6 with CONS 60 is silent until its vowel, then sounds by block 80 "
               "(it is not ended first)"] = (
            len(vo6_late) == VO6_LATE and max(vo6_late[:60]) == 0.0 and max(vo6_late[60:81]) > 0.005)
        n["vo6_cons60_first_loud"] = next((b for b, x in enumerate(vo6_late) if x > 0.0), None)
    if budget is not None:
        n["budget_peaks"] = budget
    if names:
        n["late_peaks"] = late
    return {"ok": all(checks.values()), "checks": checks, "numbers": n, "runs": runs}



def step_filters_stock(snap, m2mach, m5: Image, stock: Image, sound, machines, blocks) -> dict:
    """Tracks 1-6 on the six stock filter types (0..5), no PING: every track buffer and
    the amp's input and output bit-identical between the modified image and stock."""
    def frames(b):
        f = base_frame(sound, machines, t0=1, others={t: 1 for t in range(1, 7)}, trigger=(b == 1),
                       trigger_others=True)
        for t, ft in enumerate(range(6), start=1):
            f.header(FR.FILTER, t, ft)
        return f.to_bytes()
    a = run_blocks(init_on(snap, m2mach, m5), frames, blocks)
    b = run_blocks(init_on(snap, m2mach, stock), frames, blocks)
    ok = a["ok"] and b["ok"]
    checks = {
        "the two runs return every block": ok,
        "stock filter types 0-5 (tracks 1-6): every track buffer bit-identical, modified image vs stock":
            ok and a["buffer_bits"] == b["buffer_bits"],
        "the amp stage's input and output on track 0 bit-identical":
            ok and [bits_of(x) for x in a["amp_in"]] == [bits_of(x) for x in b["amp_in"]]
            and [bits_of(x) for x in a["amp_out"]] == [bits_of(x) for x in b["amp_out"]],
    }
    return {"ok": all(checks.values()), "checks": checks,
            "numbers": {"halts": {k: r.get("halt") for k, r in (("mod", a), ("stock", b)) if not r["ok"]}}}


# -- step 5 -------------------------------------------------------------------------------------------

def step_frame(init, frames, blocks) -> dict:
    for fr in frames:
        if len(fr) != FR.FRAME_BYTES:
            raise SystemExit(f"a frame is {len(fr)} bytes, not {FR.FRAME_BYTES}")
    run = run_blocks(init, lambda b: frames[min(b, len(frames) - 1)], blocks)
    types = sorted({t for i in run["t5_inputs"] for t in i}) if run["ok"] else []
    exact = perc_exact(run) if run["ok"] else (0, -1, -1)
    checks = {"the run returns every block": run["ok"],
              "at least one track is type 5": bool(types),
              "every type-5 track is bit-exact to dnfw.perc.program": exact[0] > 0 and exact[1:] == (0, 0)}
    if any(fr[FR.TRIG_NOTE] & 1 for fr in frames):
        # a frame that triggers track 0: it must be heard at the amp's output
        checks["triggered: track 0 audible at the amp's output (peak > 0.02)"] = (
            run["ok"] and V.peak(run["amp_out"]) > 0.02)
    return {"ok": all(checks.values()), "checks": checks, "run": run,
            "numbers": {"type5_tracks": types, "exact": exact,
                        "inputs_last_block": run["t5_inputs"][-1] if run["ok"] and run["t5_inputs"] else None,
                        "amp_out_peak": V.peak(run["amp_out"]) if run["ok"] else None,
                        "halt": run.get("halt")}}


if __name__ == "__main__":
    raise SystemExit(main())
