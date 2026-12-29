"""The SHARC's L1 / L2 claims (docs/research/coldfire/memory-map.md "DSP optimisation claims 2026-11-12") as data, and three checks:
every claim disjoint from every other; every module-level L1 / L2 address constant of dnfw inside a claim that names
its module (or the constant itself, for dnfw.waverider.dsp); every span dsp.py loads starting inside a claim that takes
spans. A new area, or one placed inside another owner's room, fails here until its claim is added.

2026-11-12: the L1 "hole" F3 was allotted although inserts.bus.FD_L1 (the bus FDN8 stores, a run-time area outside
dsp.py) filled it; this file is what would have caught it."""

from __future__ import annotations

import importlib
import pkgutil

import pytest

import dnfw
from dnfw.waverider import dsp

ALIAS = 0x28000000
L1 = (dsp.REGION[0], dsp.DM_CACHE_16K)            # our L1 room: REGION and the gap below the DM cache
L2 = (dsp.L2_IMAGE_END, dsp.L2_NOCACHE)           # L2 above the stock image, below the non-cacheable window
L1B2 = (0x300000, 0x31C000)                       # 2026-11-16: L1 block 2 below its PM cache (nothing stock's loaded)


def _pool_a_claims() -> list[tuple]:
    """the stock FX allotment's claims: opt-stock's hot state and perc-layout 2a while stockfx is on; (2.0 load on use)
    with stockfx off, ldr2 and the pool's block A there instead (dnfw.waverider.lou.POOL_A), and with the md lamp
    (dnfw.waverider.mdgenie: perc2a retired) block A runs on over perc2a's former span"""
    from dnfw.waverider import lou, stockfx
    perc2a = ("perc-layout 2a: PERC's event-only code", 0x2009B400, 0x200A0000, ("dnfw.waverider.dsp", "dnfw.perc"), True)
    if stockfx.ENABLED:
        return [("opt-stock: the send FX' hot state", 0x20098400, 0x2009B400,
                 ("dnfw.waverider.dsp", "dnfw.waverider.stockfx", "dnfw.fx"), True), perc2a]
    lo, hi = lou.POOL_A
    over_perc2a = hi > perc2a[1]
    a = ("2.0 load on use: ldr2 and the pool's block A (stock FX's allotment, stockfx off"
         + ("; and perc2a's former span, the md lamp's room" if over_perc2a else "")
         + ("; 2.1: and STRETCH's code room, the dt2 lamp's)" if hi > 0x200A0000 else ")"), lo, hi,
         ("dnfw.waverider.lou", "dnfw.waverider.loader", "dnfw.waverider.storeprobe", "dnfw.waverider.dsp",
          "dnfw.waverider.stockfx", "dnfw.fx", *(("dnfw.perc",) if over_perc2a else ()),
          *(("dnfw.sampler.stretch.AT",) if hi > 0x200A0000 else ())), True)   # (2.1) the room's old start, the block's end
    return [a] if over_perc2a else [a, perc2a]


_F = dsp.SMP_FREED                               # (2.1) 0x3200 with the dt2 lamp, else 0


def _stretch_claims() -> list[tuple]:
    """2026-12-25: STRETCH's code and its search's words; (2.1, the dt2 lamp) the code is the unit's and its room block A's (in
    _pool_a_claims), the words the base's"""
    from dnfw.sampler import dt2lamp, stretch
    if dt2lamp.ENABLED:
        return [("STRETCH's search's words (2.1: STRETCH is the dt2 lamp's)", stretch.TEMPLATE, 0x200A1800, ("dnfw.sampler.stretch",), True)]
    return [("smpsr.asm (STRETCH), its search's words", 0x200A0000, 0x200A1800, ("dnfw.sampler.stretch",), True)]


def _chain_claims() -> list[tuple]:
    """2026-12-24: the voice chain (DN2_CHAIN) and the stereo sample reader (DN2_STEREO too), at the end of PERC's span, which is
    shorter by them; without the switches the room is PERC's and the chain's addresses are in NOT_AREAS"""
    lo = dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN
    out = []
    if dsp.STEREO_ROOM:
        out.append(("smpst.asm (the stereo sample reader), its right decimators (2.1: the decimators alone, the reader is the dt2 "
                    "lamp's)", lo, lo + dsp.STEREO_ROOM, ("dnfw.sampler.stereo",), True))
        lo += dsp.STEREO_ROOM
    if dsp.CHAIN_ROOM:
        out.append(("voicechain.asm, the right sides' state and blocks", lo, lo + dsp.CHAIN_ROOM, ("dnfw.voicechain.live",), True))
    return out


# (name, lo, hi, owners, spans): owners are module names (any constant of theirs may lie inside) or, for
# dnfw.waverider.dsp, "dnfw.waverider.dsp.NAME" (that constant only); spans: dsp.py may load a span starting here
CLAIMS = [
    # L1 block 2 (2026-11-16; 0x300000..0x301A80 was the SHARC runner harness's frame: the coefficients since 2026-12-24,
    # then (2.2.0) CMP3's words; the harness's frame reaches 0x9c bytes past 0x300000, sharc_waverider_m4 STACK_LOW)
    # (2026-12-18: MACHINEDRUM's lamp's area, in lou.L1_POOL; VO-6's ring has its own place, block 1 below)
    ("the sample reader's interpolator coefficients (2026-12-24; from L2 0x200A0000)", 0x300000, 0x301800,
     ("dnfw.waverider.dsp.SMP_TABLES_DM", "dnfw.waverider.dsp.L1B2_FREE"), True),
    # (2.2.0, the User 2026-12-28: "split it in two holes") CMP3's parameter block and words: written by its unit at run
    # time only (no boot span: dsp.L1B2_FREE stays free of the build's image; the sampler model's slot buffer,
    # sampler.live.BUF, is in the model's own memory, never the DSP's). No object's footprint touches it
    # (docs/memmap-footprint.json, 2026-12-28)
    ("CMP3's parameter block and words (dnfw.cmp3.design PAR, STATE)", 0x301800, 0x301A80, ("dnfw.cmp3.design",), False),
    ("the voice chain's work memory, its mask, its match words (2026-12-24; not loaded with DN2_CHAIN=0)", 0x301A80, 0x301E60,
     ("dnfw.voicechain.live",), True),
    ("the P-I delay lines, 16 slots x 6 KB", 0x302000, 0x31A000,
     ("dnfw.waverider.dsp.MD_DELAY_L1", "dnfw.waverider.dsp.MD_DELAY_L1_END"), False),
    ("VO-6's pulse rings, 16 slots x 256 B", 0x2EB000, 0x2EC000, ("dnfw.waverider.dsp.VO6_RING_DM",), False),
    # 2026-11-22: FILTER 2 (dnfw.filter2): its state, PAR input, scratch and save area (2026-11-23: its code left for
    # L2, below; 0x31A000..0x31B000 free)
    # 2026-11-28 (four slots): the inserts' per-record state; 2026-11-29 (swap-fast): a slot's block in L1 and PRE_TAB
    ("the inserts' state, a slot's block, PRE_TAB", 0x31A000, 0x31A8C0, ("dnfw.inserts.program",), True),
    # 2026-12-07 (fix5auto): a fresh instance's first pass: a copy of the block (32 floats)
    ("the inserts' fresh-pass scratch, XBUF", 0x31A8C0, 0x31A940, ("dnfw.inserts.program",), True),
    # (the 2.0 + upstream v1.09 merge, 2026-12-17) FILTER 2's data to the most it may grow to (filter2.design RUN_END
    # 0x31BC2C), then upstream v1.08's fast PCM reader's scratch (rows, ticks, flag: 964 B; upstream's 0x2E0200 is mbx.asm's)
    ("FILTER 2's data", 0x31B000, 0x31BC30, ("dnfw.filter2.design", "dnfw.filter2.program", "dnfw.filter2.sides"), True),
    ("the stereo sample reader's kept side (2026-12-24; used with both switches only)", 0x31BC30, 0x31BCC0, ("dnfw.sampler.stereo",), False),
    # L1 block 1, REGION
    # (2026-12-25) its last 200 bytes but the return words: a model on two lanes, FILTER 2's pairs (filters.twos; filter2.analogs fills them)
    ("a2f state", 0x2DD600, 0x2DDE00, ("dnfw.engines.analog2.filters.program", "dnfw.engines.analog2.filters.twos",
                                       "dnfw.filter2.analogs", "dnfw.waverider.dsp.A2F_STATE_DM"), True),
    ("save area, PERC scratch, guard, idle", 0x2DDE00, 0x2DE180,
     ("dnfw.perc.program", "dnfw.perc.guard", "dnfw.waverider.dsp.STATE_DM", "dnfw.waverider.dsp.PERC_SCRATCH_DM",
      "dnfw.waverider.dsp.IDLE_STATE_DM", "dnfw.waverider.dsp.TWIN_FLAG_DM",
      # 2026-11-21: block_count.asm's block count (its own word, 0x2de118, written there each block); the MD voices
      # read it (dnfw.md.voice, live note-start knobs 7155f643)
      "dnfw.md.core.BLOCKS_WORD",
      "dnfw.cmp3.design.BLOCKS",           # (2.2.0) CMP3 reads it too: a gap starts it fresh (dnfw.cmp3.program gap)
      # 2026-12-19 (claude/rift10): RIFT's machines read the same words under DN2-Rift's names: the block count, and the frame
      # guard's mark and limit (test_rift_deadline holds each equal to ours; none writes them)
      "dnfw.rift.walk.BLOCKS", "dnfw.rift.contact.program.BLOCKS", "dnfw.rift.chorus.program.BLOCKS",
      "dnfw.rift.perc.guard.BLOCKS", "dnfw.rift.perc.guard.MARK0", "dnfw.rift.perc.guard.LIMIT", "dnfw.rift.perc.guard.HARD",
      # 2026-11-28: the debug monitor's DSP mailbox keeps its saves and the last request served in 0x2de150..0x2de164 (dnfw.waverider.mbx)
      "dnfw.waverider.mbx.SAVE_R9", "dnfw.waverider.mbx.SAVE_R10", "dnfw.waverider.mbx.SAVE_I0", "dnfw.waverider.mbx.SAVE_I1",
      "dnfw.waverider.mbx.SAVE_R11", "dnfw.waverider.mbx.LAST",
      # 2.0 on-demand probe (claude/dsp-ondemand): its gate's state and last sum in 0x2de168..0x2de170 (dnfw.waverider.ldprobe)
      "dnfw.waverider.ldprobe.ST", "dnfw.waverider.ldprobe.CHK", "dnfw.waverider.ldprobe.CNT",
      "dnfw.waverider.ldprobe.GO_LAST", "dnfw.waverider.ldprobe.CALLS",
      # 2.0 loader, stage 2 (claude/dsp-ondemand): the same six words, once the probe is off (dnfw.waverider.loader)
      "dnfw.waverider.loader.ZW"), True),
    ("PERC state", 0x2DE180, 0x2DEA00, ("dnfw.waverider.dsp.PERC_STATE_DM",), True),
    ("idle_load code", 0x2DEA00, 0x2DEB80, ("dnfw.waverider.dsp.IDLE_DM",), True),
    # 1.1.1 (upstream v1.05, audit F28): page_slip.asm in idle_load's old padding (upstream's 0x2ded80 is entry_mark's)
    ("page_slip code", 0x2DEB80, 0x2DEC00, ("dnfw.waverider.dsp.SLIP_DM",), True),
    ("block_count code", 0x2DEC00, 0x2DED00, ("dnfw.waverider.dsp.COUNT_DM",), True),
    ("entry_mark code", 0x2DED00, 0x2DEE00, ("dnfw.waverider.dsp.EMARK_DM",), True),
    ("sample machines' state", 0x2DEF00, 0x2DF700, ("dnfw.waverider.dsp.SMP_STATE_DM",), True),
    ("sample machines' scratch", 0x2DF700, 0x2DF800,     # v0.52 merge: the recorder's GAIN words rgain/rgfac too
     ("dnfw.waverider.dsp.SMP_SCRATCH_DM", "dnfw.waverider.dsp.REC_GAIN_DM", "dnfw.sampler.machines"), True),
    ("recorder staging", 0x2DF800, 0x2DF880, ("dnfw.sampler.machines", "dnfw.waverider.dsp.SMP_STAGE_DM"), True),
    ("fast link", 0x2DF880, 0x2DFD80, ("dnfw.sampler.machines", "dnfw.waverider.dsp.SMP_LINK_DM"), True),
    ("decimators", 0x2DFD80, 0x2E0080, ("dnfw.waverider.dsp.SMP_DEC_DM",), True),
    # opt-samples: the decimator + LEV gain table (0x2E0080..0x2E0094), the taps line (switch 0x2E0098, tag 0x2E009C,
    # its words to 0x2E0100)
    ("opt-samples' sample reader", 0x2E0080, 0x2E0100,
     ("dnfw.sampler", "dnfw.waverider.dsp.SMP_DTAB_DM", "dnfw.waverider.dsp.SMP_LINE_DM"), False),
    ("SLICE / GRID relatch", 0x2E0100, 0x2E0200, ("dnfw.sampler.program", "dnfw.waverider.dsp.W2_RND_DM"), False),
    # 2026-11-28 (the debug monitor's DSP peek): L1's unclaimed 768 B before ping.asm
    ("mbx.asm (the debug monitor's DSP peek)", 0x2E0200, 0x2E0500,
     ("dnfw.waverider.mbx", "dnfw.waverider.dsp.MBX_DM",
      # 2026-12-12: the answer's units, DUE and register staging, out of the link's receive buffer (sampler.machines)
      "dnfw.waverider.dsp.MBX_DATA_DM", "dnfw.sampler.machines.MBX_UNITS", "dnfw.sampler.machines.MBX_DUE",
      "dnfw.sampler.machines.MBX_RAW", "dnfw.waverider.ldprobe.STAGE0"), True),
    ("ping code (the shared tail) + its 128 B", 0x2E0500, 0x2E0640, ("dnfw.waverider.dsp.PING_CODE_DM",), True),
    ("F1: opt-synths' PERC exp2 copy", 0x2E0640, 0x2E0E44, ("dnfw.waverider.dsp.PERC_EXP2_DM",), True),
    ("F1: ANALOG 2's PARA chords (plaits16; main, the arbiter, 2026-11-15; one voice, F1's tail, 2026-11-16)",
     0x2E0E44, 0x2E0F40,
     ("dnfw.engines.analog2.para", "dnfw.waverider.dsp.PARA_DM"), False),
    # 2026-12-21: F1's free tail after PARA's words (0x2E0F34): the cue output's words (OUT = HP MIX, sampler.program.cue_out)
    ("F1: the cue output's words (the cue screen's OUT; wr_pvmix's cue_out)", 0x2E0F40, 0x2E1000,
     ("dnfw.sampler.machines.CUEOUT_DM", "dnfw.sampler.program"), False),
    ("trackbuf code + its 128 B", 0x2E1000, 0x2E1200, ("dnfw.waverider.dsp.TRACKBUF_CODE_DM",), True),
    ("F2: opt-mnm's DPRO interp table", 0x2E1200, 0x2E1700, ("dnfw.mnm", "dnfw.waverider.dsp"), True),
    ("F2: the inserts' per-type skip counts, each pass's room (opt-host, round 13)", 0x2E1700, 0x2E1750,
     ("dnfw.perc.guard", "dnfw.waverider.dsp.INS_TSKIP_DM"), True),
    ("F2: the bus XDLY instances' stores (opt-inserts, lever 5, 2026-11-13)", 0x2E1750, 0x2E1980,
     ("dnfw.inserts.bus",), True),
    ("F2: PERC's constant pool, I6 at its middle while PERC runs (dsp-room, 2026-11-21; 112 words at the combined-67 merge)", 0x2E1980, 0x2E1B40,
     ("dnfw.perc.cpool", "dnfw.waverider.dsp.PERC_POOL_DM"), True),
    # 2026-11-20 (claude/drum-ampsw; F2's tail, unclaimed until then): AMP ON/OFF's words, scratch buffer, kept pointers
    ("F2: AMP ON/OFF's data (dnfw.waverider.ampsw)", 0x2E1B40, 0x2E1C00,
     ("dnfw.waverider.ampsw", "dnfw.waverider.dsp.AMPSW_DATA_DM"), False),
    ("the stock track buffers in L1", 0x2E1C00, 0x2E2500,
     ("dnfw.waverider.dsp.TRACKAUX_DM", "dnfw.waverider.dsp.TRACKBUF_DM"), True),
    ("F4: SIMD voice pairs' words and snapshots (the arbiter, 2026-11-12)", 0x2E2500, 0x2E2980,
     ("dnfw.perc.pairs",), True),
    # (2.2.0) F4's unused tail (dnfw.perc.pairs uses it to 0x2E2980): CMP3's block buffers, scratch written before it is
    # read every block (dnfw.cmp3.design BUFS); run time only, no boot span
    ("CMP3's block buffers (dnfw.cmp3.design BUFS: 13 x 128 B)", 0x2E2980, 0x2E3000, ("dnfw.cmp3.design",), False),
    ("the inserts' state", 0x2E3000, 0x2E3A80, ("dnfw.inserts.program", "dnfw.inserts.design",
                                                 "dnfw.waverider.dsp.INS_STATE_DM"), True),
    # (2026-12-24: split where post.py's own assert puts the border: WD_TAB's end is paragain.AREA)
    ("the stereo inserts' state", 0x2E3A80, 0x2E3EE4, ("dnfw.inserts.post", "dnfw.waverider.dsp.POST_STATE_DM"), True),
    ("PARA's gain ramps of the stereo inserts", 0x2E3EE4, 0x2E4050, ("dnfw.inserts.paragain",), False),
    ("the bus FDN8 instances' stores (run time)", 0x2E4050, 0x2E4C70, ("dnfw.inserts.bus",), False),
    # 2026-11-22 (HALF): TRANSIENT, FDN8's block only, written before read (dnfw.fdn8.stages: X S F, program.BUF_L1;
    # XDLY's x / xb, xdly.program._xx, borrow them while XDLY runs; HALF's decimator sums and output in F / S)
    ("FDN8's block buffers (transient)", 0x2E4C70, 0x2E5170, ("dnfw.fdn8", "dnfw.xdly"), False),
    ("machine lookup (96 types; 0x2DEE00 until 2026-12-18)", 0x2E5200, 0x2E5400,
     ("dnfw.waverider.dsp.WIDE_LOOKUP_DM", "dnfw.waverider.dsp.LOOKUP16_DM"), True),
    ("the Monomachine render scratch (opt-inserts: IN transient in the post pass)", 0x2E5400, 0x2E6100,
     ("dnfw.waverider.dsp.MNM_RENDER_DM", "dnfw.waverider.dsp.SMP_FAST_DM", "dnfw.inserts.post", "dnfw.inserts.bus", "dnfw.sampler.program"), False),   # post.LINE, bus.UNIT_L1, the circular-buffer probe's PROBE_BUF (read only)
    ("TB303's constants table KTAB (opt-synths, 2026-11-12)", 0x2E6100, 0x2E6300,
     ("dnfw.engines.tb303.tb303_sched", "dnfw.waverider.dsp.TB303_KTAB_DM"), True),
    ("FDN8 state", 0x2E6400, 0x2E6B2C, ("dnfw.fdn8.program", "dnfw.waverider.dsp.FDN8_STATE_DM"), True),
    ("FDN8 state (spare)", 0x2E6B2C, 0x2E6E00, ("dnfw.fdn8.program",), False),
    ("XDLY state", 0x2E6E00, 0x2E6F00, ("dnfw.xdly.program", "dnfw.waverider.dsp.XDLY_STATE_DM"), True),
    ("FDN8's L / R sums (transient, FDN8's block only; XDLY's unused tail)", 0x2E6F00, 0x2E7000, ("dnfw.fdn8",), False),
    ("Machinedrum / Monomachine voice slots", 0x2E7000, 0x2EB000, ("dnfw.waverider.dsp.MD_STATE_DM",), True),
    # L2 above the stock image
    # 2026-11-23 (the User): FILTER 2's code, below dsp.py's floor (dsp.L2_LOW: FILTER 2's code alone may sit there)
    ("FILTER 2's code: f2cap.asm, f2.asm (below the floor)", 0x20088400, 0x20089E00,
     ("dnfw.filter2.design", "dnfw.waverider.dsp.L2_LOW"), True),
    # opt-stock: the stock delay's control words and the chorus's state, moved from DDR 0x80459130 (5,532 B, FX_L2;
    # CHORUS_L2 inside it); the rest of the allotment reserved for the reverb's hot words
    *_pool_a_claims(),
    # 2026-12-25: STRETCH (the sample reader's coefficients until 2026-12-24; they are in L1 block 2)
    *_stretch_claims(),
    # 2026-12-20 (the 2.0 + upstream v1.12 merge): park.asm's code, then its state, in JSEND's old span (jsend.asm: block C's top)
    ("park.asm and its state (upstream v1.12, audit F48)", 0x200A1800, 0x200A2800,
     ("dnfw.waverider.dsp.PARK_L2_LOAD", "dnfw.waverider.dsp.PARK_STATE_L2"), True),
    ("perc-layout 2b: init bodies", 0x200A2800, 0x200A3100, ("dnfw.waverider.dsp", "dnfw.perc"), True),
    # (the 2.0 + fdn8clear merge, 2026-12-17) XDLY's host in perc2b's unused tail, FDN8's span grown in its place
    ("xdly.asm", 0x200A3100, 0x200A3500, ("dnfw.waverider.dsp.XDLY_L2_LOAD",), True),
    ("rift.asm (the RIFT walk, from perc2b's tail; 2026-12-18: + 0x80 for the wide types' table, + 0x180 for the guard's floors and steal; 2026-12-19: + 0x200 for its fades, + 0x100 for the asks, + 0x200 for JUNCTION's by its panel)", 0x200A3500, 0x200A4000, ("dnfw.waverider.dsp",), True),
    # 2026-11-14: lever 5's FDN8 diffusers (send + bus 0, persistent delay state) are the Monomachine scratch's first
    # 0x2550 bytes: a claim of their own, so nothing else lands there (opt-md's P-I tables once did); the scratch's
    # base constants name the span, its words start at +0x2FC0
    ("lever 5: the FDN8 diffusers (send, bus 0), in the Monomachine L2 scratch's span", 0x200A4000, 0x200A6550,
     ("dnfw.fdn8.program", "dnfw.waverider.dsp.MNM_SCRATCH_L2", "dnfw.perc.program.MNM_SCRATCH",
      "dnfw.perc.fresh.SCRATCH",
      "dnfw.rift.perc.program.MNM_SCRATCH"), True),   # (2.0: RIFT's shim of ours, test_rift_shims holds it equal)        # (2026-11-26: the frame guard names the scratch's base too)
    ("the Monomachine L2 scratch (the voices' bookkeeping, the inserts' aux words)", 0x200A6550, 0x200A7580,
     ("dnfw.perc.program", "dnfw.rift.perc.program.ORDER",      # (2.0: RIFT's shim of our ORDER)
      "dnfw.inserts.design.POST_AUX_L2",
      "dnfw.inserts.design.POST_GW_L2", "dnfw.inserts.design.POST_AUX_END",
      "dnfw.perc.fresh"), False),               # (2026-11-26: the frame guard's words, FRESH_OFF: dsp.regions holds them)
    ("the voice chain's lanes (dnfw.voicechain.live, 2026-12-24; not loaded with DN2_CHAIN=0)", 0x200A7580, 0x200A8000,
     ("dnfw.voicechain.live",), True),
    ("the DPRO tables", 0x200A8000, 0x200A9000, ("dnfw.waverider.dsp.MNM_DT_L2",), True),
    ("the main mix's tap", 0x200A9000, 0x200A9200, ("dnfw.sampler.machines", "dnfw.waverider.dsp.MAIN_TAP_L2"), True),
    ("opt-md: PI-RS's strike table (copied at power-on)", 0x200A9200, 0x200A9C88,
     ("dnfw.waverider.dsp.PIRS_TAB_L2",), False),
    # 2026-11-20 (claude/drum-ampsw): the gap after PI-RS's table (unclaimed until then)
    ("ampsw.asm (AMP ON/OFF's hooks)", 0x200A9C90, 0x200A9F00,
     ("dnfw.waverider.ampsw", "dnfw.waverider.dsp.AMPSW_L2_LOAD"), True),
    # (2.2.0) ampsw's last 256 B (its code 406 B + its 128 B tail end at 0x200A9EA6): CMP3's host, cmp3.asm
    ("cmp3.asm (CMP3's host: the master compressor's slot)", 0x200A9F00, 0x200AA000,
     ("dnfw.waverider.dsp.CMP3_L2_LOAD",), True),
    # 2026-12-16 (2.0 stage 4 family 6): FDN8 and XDLY are units; their hosts and the other effects packed down to here
    ("fdn8.asm", 0x200AA000, 0x200AA580, ("dnfw.waverider.dsp.FDN8_L2_LOAD",), True),
    ("inserts.asm", 0x200AA580, 0x200ABF00, ("dnfw.waverider.dsp.INS_L2_LOAD",), True),
    ("inspost.asm", 0x200ABF00, 0x200ACE00, ("dnfw.waverider.dsp.POST_L2_LOAD",), True),
    # DRONE's BEAT and ANALOG 2's WDTH write the slot's side block (one machine a slot at a time)
    ("a2f.asm (2026-12-16: the models are units, stage 4 family 4)", 0x200ACE00, 0x200ADB00,
     ("dnfw.engines.analog2.filters.program", "dnfw.waverider.dsp.A2F_L2_LOAD"), True),
    ("the side blocks (DRONE's BEAT, ANALOG 2's WDTH)", 0x200ADB00, 0x200AE400,
     ("dnfw.inserts.post", "dnfw.engines.drone.drone", "dnfw.engines.analog2.analog2"), True),
    # (2.1, the dt2 lamp: dnfw.sampler.dt2lamp) smp.asm SMP_FREED shorter at its start, jsend.asm and the P-I curve table up with
    # it, block C SMP_FREED longer
    ("load on use's block C (stage 4: the effects' old spans; 2.1: smp.asm's freed start)", 0x200AE400, 0x200B5100 + _F,
     ("dnfw.waverider.lou", "dnfw.waverider.dsp.POOL_C_LO"), True),
    # 2026-12-20 (the 2.0 + upstream v1.12 merge): jsend.asm at block C's top (its old span is park.asm's)
    ("juno-chorus: jsend.asm", 0x200B5100 + _F, 0x200B5600 + _F,
     ("dnfw.waverider.dsp.JSEND_L2_LOAD", "dnfw.inserts", "dnfw.waverider.dsp.POOL_C_HI"), True),   # (POOL_C_HI: block C's exclusive top)
    ("opt-md: the P-I modes' curve table (copied at power-on)", 0x200B5600 + _F, 0x200B5E00 + _F,
     ("dnfw.waverider.dsp.PI_CURVE_L2",), False),
    ("smp.asm and pvmix", 0x200B5E00 + _F, 0x200BC400,
     ("dnfw.waverider.dsp.SMP_L2_LOAD", "dnfw.waverider.dsp.PVMIX_L2_LOAD"), True),
    ("insbus.asm", 0x200BC400, 0x200BD280, ("dnfw.waverider.dsp.INSBUS_L2_LOAD",), True),
    ("the bus inserts' state", 0x200BD280, 0x200BE100, ("dnfw.inserts", "dnfw.waverider.dsp.INSBUS_STATE_L2"), True),
    ("perc.asm", dsp.PERC_L2_LOAD, dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN, ("dnfw.waverider.dsp.PERC_L2_LOAD",), True),
    *_chain_claims(),
    # 2.0 on-demand probe (claude/dsp-ondemand): PERC's top 4 KB: the L2 stub, the sled, the gate (dnfw.waverider.ldprobe)
    # 2026-12-12 (stage 2): the loader's place once the probe is off: wr_ld, then its L1 part's words (dnfw.waverider.loader)
    ("the load probe: stub, sled, gate; the loader", 0x200E9000, 0x200EA000,
     ("dnfw.waverider.ldprobe", "dnfw.waverider.loader"), True),
    # 2026-11-16 (the User's Q5: "16 KB pool in L2 (Recommended)"): PARA as one voice's shadow pool, from the User's 64 KB reserve
    # 2026-11-21 the bus FDN8 instances' diffusers, 2026-11-25 the shadow pool's second half. 2026-12-18 (the DSP room, option
    # 4): the 60 KB are the lamp pool's block D, those two areas of their lamps (0x200F9000..0x200FA000 stays free)
    ("the lamp pool's block D (PARA's shadows, FDN8's diffusers)", 0x200EA000, 0x200F9000,
     ("dnfw.engines.analog2.para", "dnfw.waverider.dsp.POOL_D"), False),
]

# constants that are bounds, retired names or harness layouts, not areas (with why)
NOT_AREAS = {
    "dnfw.fdn8.program.BUF_L1_END": "a bound: the room for FDN8's block buffers ends where the machine lookup starts (dsp.WIDE_LOOKUP_DM)",
    "dnfw.waverider.dsp.L2_IMAGE_END": "a bound: the stock image's end",
    "dnfw.perc.guard.INS_TEL_END": "a bound: the inserts' telemetry's end (the XDLY stores, lever 5, start there)",
    "dnfw.waverider.dsp.L2_NOCACHE": "a bound: the non-cacheable window",
    "dnfw.waverider.dsp.DM_CACHE_32K": "a bound: a 32 KB DM cache's floor",
    "dnfw.waverider.dsp.MD_STATE_L2": "retired 2026-11-10 (the room is left unused)",
    "dnfw.waverider.dsp.ORD_DM": "upstream v1.13's voice order in L1: not used on this line (perc.program.ORD_L1 off)",
    "dnfw.perc.program.ORD_DM": "upstream v1.13's voice order in L1: not used on this line (ORD_L1 off)",
    "dnfw.waverider.dsp.GRAN_CODE_DM": "GRAN: not loaded since v0.27",
    "dnfw.waverider.dsp.GRAN_SCRATCH_DM": "GRAN: not loaded",
    "dnfw.waverider.dsp.GRAN_STATE_DM": "GRAN: not loaded",
    "dnfw.waverider.dsp.SHFT_STATE_DM": "SHFT: not loaded (only its tables travel)",
    "dnfw.waverider.dsp.PING_STATE_DM": "PING: removed v0.45 (its name kept)",
    "dnfw.waverider.dsp.PING_T_DM": "PING: removed v0.45",
    "dnfw.inserts.design.BUS_STATE_END": "a bound",
    "dnfw.waverider.ampsw.END": "a bound: AMP ON/OFF's data's end (the track buffers start there)",
    "dnfw.waverider.dsp.AMPSW_DATA_END": "a bound: AMP ON/OFF's data's end",
    # 2026-11-16: numbers that fall in L1 block 2's range (L1B2), not DSP areas
    "dnfw.perc.live.BUF": "the model harness's slot buffer (the runner's frame area, 0x300000; never in a build)",
    "dnfw.sampler.live.BUF": "the model harness's slot buffer (as perc.live's)",
    "dnfw.rift.bench.BUF0": "(2.0, vendored from DN2-Rift) the rift bench's fake slot buffers (the runner's frame area)",
    "dnfw.rift.chorus.live._BUF": "(2.0, vendored) the chorus model's fake block buffer (the runner's frame area)",
    "dnfw.sampler.machines.REC_FRAMES": "a count: 66 s of frames",
    "dnfw.mods.platform.STOCK_LENGTH": "a length: MAIN OS's bytes",
    "dnfw.safemode.STOCK_LEN": "a length: stock 1.12's MAIN OS bytes (SAFE MODE's restore table), a ColdFire size",
    "dnfw.mods.multitone.STOCK_LEN": "a length: stock 1.12's MAIN OS bytes, unpacked (Multitone's stock-base check), a ColdFire size",
}
if not dsp.CHAIN_ROOM:
    NOT_AREAS |= {f"dnfw.voicechain.live.{n}": "the voice chain: not loaded with DN2_CHAIN=0 (PERC's span)"
                  for n in ("AT", "CODE", "MEMORY", "BLOCKS", "END")}
HARNESS = ("dnfw.md.bench", "dnfw.mnm.bench")      # the model's bench layouts, not the DSP's


def _claim_of(a: int):
    return [c for c in CLAIMS if c[1] <= a < c[2]]


def _constants():
    out = set()
    for m in pkgutil.walk_packages(dnfw.__path__, "dnfw."):
        if m.name.startswith(HARNESS):
            continue
        try:
            mod = importlib.import_module(m.name)
        except Exception:                          # (modules that need the owner's ROMs or tools to import)
            continue
        for n, v in vars(mod).items():
            if isinstance(v, int) and not isinstance(v, bool):
                a = v - ALIAS if L1[0] <= v - ALIAS < L1[1] else v
                if L1[0] <= a < L1[1] or L2[0] <= a < L2[1] or L1B2[0] <= a < L1B2[1]:
                    out.add((a, getattr(mod, "__name__", m.name), n))
    return sorted(out)


def _owns(claim, module: str, name: str) -> bool:
    q = f"{module}.{name}"
    return any(q == o or (not o.startswith("dnfw.waverider.dsp.") and module.startswith(o)) for o in claim[3])


def test_claims_are_disjoint():
    s = sorted(CLAIMS, key=lambda c: c[1])
    for a, b in zip(s, s[1:]):
        assert a[2] <= b[1], f"{a[0]} ({a[1]:#x}..{a[2]:#x}) overlaps {b[0]} ({b[1]:#x}..{b[2]:#x})"
    for c in s:
        assert c[1] < c[2] and (L1[0] <= c[1] and c[2] <= L1[1] or L2[0] <= c[1] and c[2] <= L2[1]
                                or L1B2[0] <= c[1] and c[2] <= L1B2[1]), c[0]


def test_real_extents_fit_their_claims():
    """what the code really takes stays inside its claim (the spans are padded, so their lengths say nothing)"""
    from dnfw.inserts import bus, design, post
    obj = dsp.objects()
    assert dsp.PING_CODE_DM + len(obj["ping"]) + dsp.L2_TAIL <= 0x2E0640
    assert dsp.TRACKBUF_CODE_DM + len(obj["trackbuf"]) + dsp.L2_TAIL <= 0x2E1200
    assert bus.FD_L1 + design.FDN8_INSTANCES * bus.FD_L1_BYTES <= 0x2E4C70
    assert post.SCRATCH + post.SCRATCH_BYTES <= 0x2E4050
    assert dsp.SMP_DEC_DM + 16 * 48 <= 0x2E0080
    assert dsp.MD_STATE_DM + 16 * 1024 <= 0x2EB000
    from dnfw.md import core as MDK                   # 2026-11-16: the P-I lines in L1 block 2
    assert dsp.MD_DELAY_STRIDE == MDK.PI_LINES_STRIDE and dsp.MD_DELAY_L1 + 16 * dsp.MD_DELAY_STRIDE <= 0x31A000
    assert dsp.MNM_RENDER_DM + dsp.MNM_RENDER_BYTES <= 0x2E6100   # (TB303's KTAB from 0x2E6100)
    from dnfw.fdn8 import program as fp, stages      # 2026-11-14: FDN8's transient block buffers
    from dnfw.xdly import program as xp
    x, _s, _f = stages.bufs()
    lo, hi = stages.lr_bufs()
    assert fp.VT3 + 4 * fp.NV <= 0x2E6B2C and x == fp.BUF_L1 == 0x2E4C70 and x + stages.BUF_BYTES <= 0x2E5170
    assert xp.STATE + 4 * len(xp._NAMES) <= 0x2E6F00 <= lo and hi + 4 * 32 <= 0x2E7000
    if hasattr(dsp, "FX_DM"):                      # opt-stock's block (dnfw.waverider.stockfx)
        assert 0x20098400 <= dsp.FX_DM and dsp.FX_DM + dsp.FX_BYTES <= 0x2009B400


@pytest.mark.parametrize("addr,module,name", _constants())
def test_every_address_constant_is_inside_its_owners_claim(addr, module, name):
    q = f"{module}.{name}"
    if q in NOT_AREAS:
        return
    claims = _claim_of(addr)
    if name.endswith("END") and _claim_of(addr - 1):   # an end marker sits at its claim's top (2026-11-25: the next
        claims = _claim_of(addr - 1)                   # claim may start right there: FDN8's diffusers, PARA's bank 2)
    assert claims, f"{q} = {addr:#x} is in no claim: add it to CLAIMS (and docs/research/coldfire/memory-map.md)"
    assert any(_owns(c, module, name) for c in claims), \
        f"{q} = {addr:#x} lies in {claims[0][0]!r}, which does not list it: another owner's room"


def test_every_span_starts_inside_a_claim_that_takes_spans():
    for what, at, _payload in list(dsp.spans()) + list(dsp.l2_spans()):
        a = at - ALIAS if at >= ALIAS else at
        if not (L1[0] <= a < L1[1] or L2[0] <= a < L2[1]):
            continue
        claims = _claim_of(a)
        assert claims and any(c[4] for c in claims), f"span {what!r} at {a:#x} starts in {claims or 'no claim'}"


def test_no_code_of_ours_in_l1_block_2():
    """2026-11-23 (the User): L1 block 2 holds the DSP's PM data cache, and ADI's SHARC+ manual says code should not be
    placed in blocks 1 or 2 with data caches on there; the DN2 stopped its DSP soon after FILTER 2's code, then in block
    2, first ran its slots (v0.69.2-f2). Every object of ours that is code loads outside 0x300000..0x320000"""
    from dnfw.filter2 import design as F2
    for name, sw in dsp.f2_objects().items():
        assert not 0x300000 <= 2 * sw < 0x320000 or sw >= dsp.L2_SW, (name, hex(sw))
    for what, at, _payload in list(dsp.l1b2_spans()):
        assert ".asm" not in what, what
    assert F2.CAP_L2 >= dsp.L2_LOW[0] and F2.CODE_L2_END <= dsp.L2_LOW[1]


def test_paras_words_load_as_zeros_every_time_the_dsp_loads():
    """2026-11-15 (main, the arbiter): ANALOG 2's PARA chords (dnfw.engines.analog2.para) live across blocks in L1 F1
    and must start clear after any DSP load, not only the first: the upload writes the REGION end to end (each span
    padded with zeros to the next), so PARA's words are inside a span's zero padding and nothing loads code or data
    there (entry_mark's first-time flag TWIN relies on the same)"""
    from dnfw.engines.analog2 import para
    assert (para.AREA, 4 * para.WORDS) == (dsp.PARA_DM, dsp.PARA_BYTES)
    lo, hi = dsp.PARA_DM, dsp.PARA_DM + dsp.PARA_BYTES
    covered = 0
    for _what, at, payload in dsp.spans():
        a = at - dsp.LOAD_ALIAS
        if a < hi and a + len(payload) > lo:
            assert not lo < a < hi, f"a span starts inside PARA's words at {a:#x}"
            part = payload[max(lo - a, 0):min(hi - a, len(payload))]
            assert part == bytes(len(part)), "PARA's words are not zeros in the upload"
            covered += len(part)
    assert covered == dsp.PARA_BYTES


def test_the_wide_types_places_are_theirs():
    """2026-12-18 (dsp-room-2026-12-17.md 12): the machine lookup (its guard word and 96 words) and the RIFT walk with the
    runtime slots' table are areas of their own, each whole in the upload"""
    lo, hi = dsp.WIDE_LOOKUP_DM, dsp.WIDE_LOOKUP_DM + dsp.WIDE_LOOKUP_BYTES
    walk_lo, walk_hi = dsp.RIFT_L2_LOAD, dsp.RIFT_L2_LOAD + dsp.RIFT_L2_SPAN
    assert hi - lo == 4 * (1 + 96) and lo % 4 == 0
    assert walk_hi - walk_lo >= 1006 + dsp.L2_TAIL and walk_hi <= dsp.MNM_SCRATCH_L2
    code = len(dsp.objects()["rift"]) + dsp.L2_TAIL
    assert code <= walk_hi - walk_lo
    here = [(what, a, b) for what, a, b, _c in dsp.regions() if a < hi and b > lo]
    assert [(a, b) for _w, a, b in here] == [(lo, hi)] and "machine lookup" in here[0][0]
    loaded = [(at, payload) for _what, at, payload in dsp.spans() if at == dsp.dm_to_load(lo)]
    assert len(loaded) == 1 and len(dsp.lookup16()) == hi - lo
    words, rest = loaded[0][1][:hi - lo], loaded[0][1][hi - lo:]
    assert words == dsp.lookup16() and rest == bytes(len(rest))     # (the render scratch after it, zeros, in the same span)


def test_block_d_holds_paras_shadows_and_fdn8s_diffusers():
    """2026-12-18 (the DSP room, option 4): the planner puts the two areas in block D, the memory they had in the base, so
    the room for code in the other blocks is what it was"""
    from dnfw.engines.analog2 import para
    from dnfw.waverider import loader as LD, lou
    at = LD.preload_areas()
    a2, juno, fdn = (LD.unit_index(n) for n in (*LD.PARA_UNITS, "FDN8"))
    assert lou.blocks()[-1] == dsp.POOL_D
    assert at[a2] == at[juno] == [para.POOL] == [dsp.POOL_D[0]]
    assert at[fdn] == [para.POOL + para.POOL_BYTES] and at[fdn][0] + LD.unit_areas(fdn)[0][0].total() == dsp.POOL_D[1]
    assert [para.block_at(b) for b in range(para.POOL_N)] == [para.POOL + para.BLOCK * b for b in range(para.POOL_N)]


def test_an_object_older_than_its_area_is_refused():
    """2026-12-18: FDN8's unit declared its diffusers' area while its committed object still named the old fixed place (the
    generators had not all been run): it would have written into whatever holds block D. data_refs refuses such an object"""
    import pytest

    from dnfw.waverider import loader as LD
    from dnfw.waverider import reloc as RL
    k = LD.unit_index("FDN8")
    areas, refs = LD.unit_areas(k)
    assert refs and {j for j, _off in refs} == {0}
    with pytest.raises(ValueError, match="stale"):              # (a second area no instruction names)
        LD.data_refs(k, areas + [RL.Area(RL.A_L2, 0, 12, 4096)])
