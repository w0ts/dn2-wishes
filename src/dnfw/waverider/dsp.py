"""Waverider's DSP half: every edit Milestone 5 makes to section 7 (the SHARC boot
stream), applied from committed artefacts. `docs/waverider-m5-dsp.md` has the
evidence for each.

    section7(stock) -> the modified boot stream
    section7_idle_only(stock) -> stock plus the idle-time stub alone (patch 4), for
                       measuring the stock engine with nothing of Waverider in it
    placements()    -> what goes where, for a report or a mod's extents

**What it does to DN2 1.11's section 7:**

1. **Adds boot blocks** in L1 block 1's free tail, byte `0x2dd600..0x2e7000`
   (Milestone 5c; M5 used L1 block 2, which silenced the instrument --
   `docs/waverider-dsp-silence.md`): `reader_m5.asm` (sw `0x16eb00`),
   `machine5_live.asm` (sw `0x16ed00`), a zeroed state block (save area, counters,
   16 reader blocks), the 129-entry increment table, the wavetable directory, and
   two original 16 x 512 int16 tables. Every payload is zero-padded to the next
   span, so the region is written end to end: each code span has >= 64 bytes of
   zeros (NOPs) after it and no byte of the region is left unwritten.
2. **Enters the type-5 loop**: the two instructions at sw `0x1c9448` (after the
   Swarmer render loop in `sw 0x1c8ef1`) become `JUMP 0x16f600` and a 16-bit NOP.
   `block_count.asm` there counts the block into reply word 2 and jumps to the loop
   at `0x16ed00`, which re-executes the two instructions before it jumps back to
   `0x1c944c`. (Until the block counter, the JUMP went straight to `0x16ed00`.)
3. **Lets a type-5 frame through**: the frame-nibble -> machine-type lookup
   `0x25d748[5]` becomes 5 (stock 0, FM Tone).
4. **Times the idle task** (`idle_load.asm`, sw `0x16f500`): the back edge of
   FreeRTOS's idle loop, `jump (pc,-0x10)` at sw `0xb88abb` in L2, becomes
   `JUMP 0x16f500`; the stub adds the idle task's own cycles to a running total in
   reply word 1 and jumps back to `0xb88aab`. The SHARC's load is then
   1 - idle / elapsed (`docs/research/sharc/sharc-load.md`).

**What it does not do, on purpose:**

- It does **not** raise `min(R2, 4)` at `0x1c294c` (Milestones 3-4 did). Measured:
  that clamp's input is the frame's per-track field at offset `84 + 2t`, not the
  machine type, which reaches the record through the lookup alone.
- It does **not** touch the per-type setup table `0x8052db90`: the dispatch indexes
  it only after `compu(type, 5)`, so type 5 already takes the no-setup arm that
  MIDI's entry `[4]` also points to (`0x1c90d4`).

Every stock byte it replaces is checked first, and every added span is checked to
lie outside every block of the stock stream (loaded or filled). This module is pure:
bytes in, bytes out.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import struct

from ..image import bootstream, sharc_object
from . import live
from .. import switches as _switches
from ..builder import selection as _sel     # dnfw.builder: FX_FDN8 / FX_XDLY off -> the stock hook, no code
from ..engines.machines import WIDE_SLOTS as _wide_slots
from ..mnm import core as _mnm_core
from ..mnm import machines as _mnm_types
from ..sampler import fastread as _smp_fast
from ..sampler import machines as _smp_types
from ..sampler import stereo as _smp_stereo, stretch as _smp_stretch
from ..sampler import dt2lamp as _smp_dt2
from ..sampler.machines import POOL_DDR as _SM_POOL_DDR

STOCK_SHA256 = "336e340aa0cdcd34e314cfa44849f709a3134f6bd4cd57dfc7e15702c83115e2"
LOAD_ALIAS = 0x28000000          # boot-stream load address = LOAD_ALIAS + DM byte address
CODE = pathlib.Path(__file__).with_name("sharc_code.json")

# L1 block 1's free tail (DM byte addresses). Block 1 is 0x2c0000..0x2f0000; the
# stock stream's last byte in it is 0x2dd52c, and the startup enables the DM cache,
# which is carved from the top of block 1 (16 KB at size code 0, the size the
# startup writes; see docs/waverider-dsp-silence.md). REGION ends 36 KB below the
# block's top, so it stays clear of a 16 KB or a 32 KB DM cache.
REGION = (0x2DD600, 0x2EB000)                # 2026-11-10 (poly16): + the voices' slots (MD_STATE_DM); W5: tables to DDR; W2: + the scanner; PING: + its code, state, tables; SHFT: + state, tables; RESONATOR: + code, scratch, tables
STOCK_BLOCK1_END = 0x2DD52C
DM_CACHE_32K = 0x2E8000                      # the lowest byte a 32 KB DM cache would own
# 2026-11-10 (poly16): the startup's DM cache is 16 KB (size code 0, decoded in
# docs/waverider-dsp-silence.md, "The startup cache configuration": 0x2ec000..0x2effff, the same
# code that leaves block 3's top 16 KB to the I-cache), so REGION may reach 4 KB below it
DM_CACHE_16K = 0x2EC000                      # the lowest byte the startup's 16 KB DM cache owns
REGION_CACHE_GAP = 0x1000
CODE_SPAN = 0x400                            # each code object is padded to this
STATE_DM, STATE_BYTES = 0x2DDE00, 0x380      # save area, PERC's scratch, idle_load's state
# PERC (v0.11, docs/design/machines/perc.md): machine type 5, in Waverider's former place. Its code is
# too big for L1 (about 26 KB), so it runs from L2, above everything the stock stream
# loads (scripts/sharc_l2_ceiling.py: neither the engine's init nor any stock machine
# touches L2 above the image's end) and well below the startup's non-cacheable window
# 0x200fa000..0x200fdfff; the I-cache (enabled by the startup, docs/waverider-dsp-silence.md)
# serves it. Its voices' state and scratch stay in L1, its tables in DDR.
# 2026-11-12 (the User, option b of scratch/perc-room): PERC starts 7.5 KB lower, at 0x200BE200 (0x200C0000 since
# v0.11): the L2 under it was unused past the bus pass's state (with the moved inserts' state it ends at 0x200BE100),
# and PERC with ANALOG 2's WDTH and PLAITS PART/STRG at 16 voices (176,550 B) no longer fit 168 KB. The ceiling
# 0x200EA000 stays.
PERC_L2_LOAD = 0x200BE200
_LDPROBE = True                              # = ldprobe.ENABLED or loader.ENABLED (checked in l2_spans)
_CHAIN = _switches.on("DN2_CHAIN")            # = dnfw.voicechain.live.chain_on() (checked in _chain)
CHAIN_ROOM = 0x4400 if _CHAIN else 0         # the voice chain's: the end of PERC's span (the lamp pool's block B)
STEREO_ROOM = _smp_stereo.ROOM if _smp_stereo.on() else 0   # the stereo sample reader's: the end of PERC's span (block B of the lamp pool)
PERC_L2_SPAN = (0x2AE00 if _LDPROBE else 0x2BE00) - CHAIN_ROOM - STEREO_ROOM   # 2.0 load probe, then the loader (stage 2): its top 4 KB, 0x200e9000..0x200ea000;
                                            #                       # 175.5 KB (2026-11-12, from 0x200be200); 168 KB (2026-11-11: 169,538 B of code with SID, the DPRO machines and VO-6 back; its end is the L2 ceiling 0x200ea000); 160 KB (v0.45 + b4, 2026-11-09: 150,710 B of code, BOUNCE's type and v0.45's PERC changes; 147 KB PLAITS VA+FM+ADD+SWARM+NOISE+PART+STRING+MODAL+BD+SD+HH, 2026-11-09: 149,892 B of code; VA 131,794; TB303: 128,282 B; PLAITS 123,128; 118,986 without SID, the DPRO machines and VO-6, 2026-11-08;
                                             # 142 KB SOPHIE, 140 KB v0.24..v0.42, 80 KB v0.17..v0.23). The span is zero-padded into
                                             # the DSP upload, so it is kept to the code
PERC_SW = 0xB80000 + (PERC_L2_LOAD - 0x20000000) // 2
assert PERC_L2_LOAD + PERC_L2_SPAN <= 0x200EA000             # (the ceiling: PARA's pool above it, 2026-11-16)       # 0xbdf100 (0xbe0000 until 2026-11-12)
L2_IMAGE_END = 0x2008823C                    # the stock stream's last L2 byte
L2_NOCACHE = 0x200FA000                      # the startup's non-cacheable L2 window starts here
PERC_SCRATCH_DM = 0x2DDE80                   # 55 words (dnfw.perc.machines.SC_WORDS)
PERC_STATE_DM, PERC_STATE_STRIDE = 0x2DE180, 128             # 16 voices x 32 words
PERC_TABLES_DDR = 0x81216000                 # dnfw.perc.machines.tables_bytes (2026-11-20: not loaded; read from L1)
# 2026-11-12 (perf, opt-synths; docs/research/coldfire/memory-map.md's DSP claims, holes F1 and F3): L1 copies of what PERC's voices
# look up every sample, which the program reads instead of the DDR originals (those stay, as does the link's
# shipping): exp2 (513 words) in F1. The hole was zeros in the upload already (spans() pads), so the upload is the
# same size. (tan stays in DDR: F3 is the bus FDN8 instances' stores, dnfw.inserts.bus.FD_L1 0x2E4050..0x2E53D0.) The sine is stock's own L1 sine S1 (STOCK_SINE_DM: 257 f32, sin(2 pi k / 256),
# loaded by stock's boot stream into block 0 and never written at run time, the runner's write-watch): the User's
# merge of SHFT's sine into it, 26 of its words one ulp apart.
PERC_EXP2_DM = 0x2E0640                      # .. 0x2E0E44
# 2026-11-21 (DSP room): PERC's constant pool (dnfw.perc.cpool), 112 words in F2, after the bus XDLY stores
# (to 0x2E1980) and before AMP ON/OFF's data (dnfw.waverider.ampsw, 0x2E1B40); its words come from gen_perc_asm.py
PERC_POOL_DM = 0x2E1980                      # .. 0x2E1B40
PERC_POOL_JSON = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "sharc" / "perc_pool.json"
# 2026-11-15 (main, the arbiter): ANALOG 2's PARA chords (dnfw.engines.analog2.para: HELD, CUR, MEM, ROLE; 49 words), the
# start of F1's free tail. Zeros in the upload (spans() pads the REGION's holes), so every DSP load starts it clear
# 2026-11-16 (PARA as one voice): ROLE, CSEQ, OWN and the pass's and the render loop's words (60 words, F1's tail)
PARA_DM, PARA_BYTES = 0x2E0E44, 240          # .. 0x2E0F34 (the claim: .. 0x2E1000)
assert PARA_DM + PARA_BYTES <= 0x2E1000
assert PARA_DM + PARA_BYTES <= 0x2E0F40      # (2026-12-21) the cue output's words after them (sampler.machines.CUEOUT_DM)
# 2026-11-16 (the User's Q5: "16 KB pool in L2"): PARA as one voice's shadow pool, 16 x 1 KB (dnfw.engines.analog2.para
# POOL), taken from the User's 64 KB reserve between PERC's ceiling (0x200EA000) and the non-cacheable window; run-time
# state, no span (the DSP's first block after a load frees every block)
# 2026-11-25 (the User, PARA with UNISON: "para has a cost, unison multiplies the voices. we run what fits on cpu"): 16 x
# 1 KB more; 2026-11-21 the bus FDN8 instances' diffusers, 28 KB, between the two.
# 2026-12-18 (the DSP room, option 4; the User: memory only a lamp uses is free while that lamp is unloaded): all 60 KB are
# the lamp pool's block D (dnfw.waverider.lou.blocks), the shadows an area of ANALOG 2's and JUNO's units, the diffusers of
# FDN8's (loader.unit_areas). 0x200F9000..0x200FA000 stays free (the User's reserve, below the non-cacheable window)
POOL_D = (0x200EA000, 0x200F9000)
STOCK_SINE_DM, STOCK_SINE_N = 0x25D980, 257
# 2026-11-12 (perf, opt-synths; the arbiter's claim): TB303's constants table (dnfw.engines.tb303.tb303_sched KTAB_AT, 128
# words) after the Monomachine render scratch's real end (0x2E5400 + core.RENDER_BYTES 3,280 = 0x2E60D0)
TB303_KTAB_DM = 0x2E6100                     # .. 0x2E6300
# upstream v1.06 (audit F27, F29): each PERC and Monomachine machine's worst block (dnfw.perc.costs), 160 words read
# by perc.guard.worst_of. At upstream's address: free here since the DT2 reader's coefficients left it (2026-11-12)
WORST_DDR = 0x81218000
# the Machinedrum machines (v0.17, docs/design/md-mnm/md.md): their tables (the sine, which the DSP fills
# itself, then the host's and DSP2's tables, read from the owner's MD firmware at build
# time), and 16 slots x 1 KB of words
MD_TABLES_DDR = 0x82000000
# v0.32: the voices' working state out of DDR into L2 (docs/research/others/others-dn2-research.md: on the
# unit a DDR access costs several times its instruction; L2 0x20088400..0x200B0000 is proven
# on units, by complex-ping's mods, and nothing of the stock's touches L2 above its image,
# scripts/sharc_l2_ceiling.py). The Machinedrum's 16 slots x 1 KB (the Monomachine voices
# keep theirs in the same slots), then the Monomachine's shared scratch (and the voice order
# in its tail). The P-I delay lines (128 KB, too big for the room) stay in DDR, at the
# address they always had, now loaded with zeros at power-on too.
MD_STATE_L2 = 0x200A0000                     # until 2026-11-10: now MD_STATE_DM (the room is left unused)
# 2026-11-10 (poly16, the User: 16 PLAITS voices on every engine): the 16 slots x 1 KB out of L2
# into L1 block 1, above XDLY's state: every voice reads and writes its slot words all through its
# block (a PLAITS voice 1,100 .. 3,000 accesses a block), and an L1 access costs no more than its
# instruction (dnfw/docs dsp-cost.md). Zeros at power-on: a fill block, nothing in the upload.
MD_STATE_DM = 0x2E7000
MNM_SCRATCH_L2 = 0x200A4000
MNM_SCRATCH_BYTES = 0x4000
# v0.36: the DPRO tables (DDRW's and DENS's busiest DDR reads, dnfw.mnm.core DP_TABLES: 976
# words), copied here from the Monomachine tables by the Digibank build, once
MNM_DT_L2 = MNM_SCRATCH_L2 + MNM_SCRATCH_BYTES        # 0x200A8000
MNM_DT_BYTES = 0x1000
# v0.37: the main mix, as the master mix call takes it, for the recorder's MAIN (sampler.machines.MAIN_TAP)
MAIN_TAP_L2 = MNM_DT_L2 + MNM_DT_BYTES                 # 0x200A9000
# 2026-11-14 (opt-md; main as the memory arbiter): P-I tables copied to L2 at power-on (dnfw.md.core.tables_in_l2):
# PI-RS's strike (674 words) after the main tap, before fdn8.asm; the modes' curve (512 words) in the gap between
# a2f.asm's span and smp.asm's (ANALOG 2's filter state left it for L1, 2026-11-11)
PIRS_TAB_L2, PIRS_TAB_BYTES = MAIN_TAP_L2 + 0x200, 4 * 674          # 0x200A9200 .. 0x200A9C88
# (2.1, the dt2 lamp: dnfw.sampler.dt2lamp; docs/design/dsp-load/engines-lamp.md 2) the sample engines left smp.asm for their
# lamp's unit: its span is SMP_FREED shorter at its start, and the P-I curve table and jsend.asm move up with it, so block C
# of the lamp pool (POOL_C_HI = JSEND_L2_LOAD) grows by SMP_FREED in one piece
SMP_FREED = 0x3200 if _smp_dt2.ENABLED else 0
PI_CURVE_L2, PI_CURVE_BYTES = 0x200B5600 + SMP_FREED, 4 * 512       # .. SMP_L2_LOAD (0x200B5600 until 2.1; 0x200B5800 until the 2.0 + v1.09 merge)
MAIN_TAP_BYTES = 0x200
MD_DELAY_DDR = 0x82200000                    # 16 slots x core.PI_DELAY_STRIDE (the P-I lines until 2026-11-16; zeros, unread)
# 2026-11-16 (the User's option A, main as the memory arbiter): the P-I delay lines (and VO-6's pulse ring) in L1
# block 2, above the sample reader's coefficients (SMP_TABLES_DM; the runner harness's frame until 2026-12-24) and below the PM cache
# (0x31C000): 16 slots x 6 KB, the lines alone (dnfw.md.core.PI_LINES_STRIDE; their block scratch is in L1 already).
# Every access was a DDR one (10 on the shared scale): PI-SD / PI-RS read three and write three words a sample.
# Nothing is loaded here: a voice clears its slot's lines when its machine starts (dnfw.md.voice), as before.
MD_DELAY_L1 = 0x302000
MD_DELAY_STRIDE = 0x1800                     # dnfw.md.core.PI_LINES_STRIDE
MD_DELAY_L1_END = MD_DELAY_L1 + 16 * MD_DELAY_STRIDE           # 0x31A000
assert MD_DELAY_L1_END <= 0x31C000
# 2026-12-18 (the DSP room, option 3; the User: memory only a lamp uses is free while that lamp is unloaded): the lines
# are an area of MACHINEDRUM's lamp (loader.md_areas: its unit MD-E, dnfw.waverider.lou L1_POOL); no area of the base's.
# A voice clears its slot's lines when it starts a P-I machine (dnfw.md.voice.clear_lines), so nothing loads or clears them.
# VO-6's pulse ring (64 words a slot), which lay in them, has its own place: L1 block 1 between the slots' words
# (MD_STATE_DM + 16 KB) and stock's DM cache (0x2EC000)
VO6_RING_DM, VO6_RING_BYTES = 0x2EB000, 16 * 256
assert MD_STATE_DM + 16 * 1024 <= VO6_RING_DM and VO6_RING_DM + VO6_RING_BYTES <= 0x2EC000
# v16 (2026-12-25, main's area): VO-6's pulse table (T: y:$131..$333) as the integers its taps multiply, FIX(T x 2^25),
# copied once at power-on (md.core.fixed_in_l2); the taps read it without their two FIX each. Above the startup's
# non-cacheable window, which stock never touches past (sharc runner trace of stock 1.12, a busy frame)
VO6_BLIT_L2, VO6_BLIT_BYTES = 0x200FE000, 4 * (0x333 - 0x131 + 1)    # .. 0x200FE80C
assert L2_NOCACHE + 0x4000 <= VO6_BLIT_L2 and VO6_BLIT_L2 + VO6_BLIT_BYTES <= 0x20100000
# FDN8 (docs/design/effects/fdn8.md, dnfw.fdn8): the reverb in the stock reverb's slot. Its code in L2 after the
# main mix's tap (inside 0x20088400..0x200b0000, the range complex-ping's mods proved on units),
# its state in L1 block 1's last 3 KB (after the Monomachine's render scratch), its ring in
# DDR (256 KB of float32, zeros at power-on). The FX bus's CJUMP to the stock reverb (sw
# 0x1c1d11) gets wr_fdn8 as its target; wr_fdn8 JUMPs on to the stock reverb unless TYPE (k 48)
# asks for FDN8.
FDN8_L2_LOAD = 0x200AA000
FDN8_L2_SPAN = 0x580                         # (2026-12-22, parains: 0x280 to the inserts' span, 1,194 B of code + the 128 B tail fit; 0x800 until then) (the 2.0 + fdn8clear merge, 2026-12-17: fdn8.asm grew to 1,194 B with the switch's clear of the stock reverb's sound words; XDLY's host moved to perc2b's unused tail, FDN8's span took its place) 0x400 2026-12-16 (stage 4 family 6): the entry, the genie table and the stock send's way; the engine is a unit (0x2C80 until then); 11,392 B (2026-12-12, fx-ports: 0x980 to the inserts; fdn8.asm 10,204 B); 13.5 KB (2026-12-07, fix5auto: 0x200 to the inserts; fdn8.asm 10,316 B); 14 KB (2026-11-22, the bus HALF tank: XDLY moved to A2F's free tail, FDN8 to the inserts' start); 9 KB (2026-11-11: 10 KB until the send pages' second page: its code went to XDLY's; fdn8.asm 7,018 B; 16 KB until XDLY took the rest)
FDN8_SW = 0xB80000 + (FDN8_L2_LOAD - 0x20000000) // 2       # 0xbd5000
FDN8_STATE_DM = 0x2E6400
FDN8_RING_DDR = 0x82400000
FDN8_RING_BYTES = 0x80000                   # 512 KB (256 KB until LONG)
# XDLY (docs/design/effects/xdly.md, dnfw.xdly): optimist's cross-modulated dual delay in the stock delay's slot.
# Its code in L2 after FDN8's (up to 0x200b0000, the range proven on units), its words in the last
# 512 B of FDN8's L1 block, its two lines in the stock delay's own 4 MB sample area in DDR. The FX
# bus's call of the stock delay (sw 0x1c1c58) gets wr_xdly as its target; wr_xdly JUMPs on to the
# stock delay unless TYPE (k 40, Delay FX Routing) asks for XDLY.
XDLY_L2_LOAD = 0x200A3100                    # (2026-12-18: 0x80, then 0x180 down, 2026-12-19: 0x200, 0x100, then 0x200 down, the RIFT walk's span grew) 0x200A3800 until then (the 2.0 + fdn8clear merge, 2026-12-17: fdn8.asm grew to 1,194 B with the switch's clear of the stock reverb's sound words; XDLY's host moved to perc2b's unused tail, FDN8's span took its place) 0x200AA400 2026-12-16 (stage 4 family 6): right after FDN8's (0x200AF480 until then); 2026-12-16 (stage 4 family 3, block C): after the inserts' and the post pass's spans, which the genies left (0x200B3E00 until then; its old span is block C); 2026-11-22: in A2F's span's free tail (a2f.asm 6,248 B); 0x200ac400 (FDN8's end) until then
XDLY_L2_SPAN = 0x400                         # 2026-12-16 (stage 4 family 6): as FDN8's (0x1A00 until then); 6.5 KB (2026-11-22, to the P-I curve table); 5 KB (2026-11-21, fx-opt2: 0x200 to the inserts; xdly.asm 4,882 B, 110 B left over the 128-B tail); 5.5 KB (4.5 KB until 2026-11-11) (2026-11-10: 0x600 to the inserts, SUB DIST GATER RING; xdly.asm 4,148 B)
XDLY_SW = 0xB80000 + (XDLY_L2_LOAD - 0x20000000) // 2       # 0xbd1880 (0xbd1980, 0xbd1a00, 0xbd1b00 until 2026-12-19, 0xbd1c00 until 2026-12-18, 0xbd5200 until the 2.0 + fdn8clear merge, 0xbd7a40 until 2.0 stage 4 family 6)
XDLY_STATE_DM = 0x2E6E00
DELAY_SITE_SW = 0x1C1C58                     # the FX bus: CALL 0xb8482c (DB), then its two pushes
DELAY_SITE_STOCK = bytes.fromhex("0418b8002c48")
STOCK_DELAY_SW = 0xB8482C
# the per-track inserts (docs/design/effects/inserts.md, dnfw.inserts): their pass in L2 after FDN8's span (inside
# the range proven on units; XDLY's branch ends its span here), their state after the code. smp.asm's
# tail JUMPs to wr_ins, which JUMPs on to PING.
INS_L2_LOAD = 0x200AA580                     # 2026-12-22 (parains: 0x280 down into FDN8's unused span, a PARA chord's gain, inserts.paragain; 0x200AA800 until then); 2026-12-16 (stage 4 family 6): the base's effects packed down to FDN8's start, block C the rest (0x200ACC80 until then); 2026-12-12 (fx-ports): 0x980 down into FDN8's unused span (0x200AD600 until then); 2026-12-07 (fix5auto): 0x200 down into FDN8's unused span (0x200AD800 until then); 2026-11-21 (fx-opt2): 0x200 down into XDLY's unused span (0x200ADA00 until then); 2026-11-10 (0x200AE000 until the four ports)
INS_L2_SPAN = 0x1980                         # (2026-12-22: +0x280, parains) (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) 5,668 B of code; 0x1800 2026-12-16 (stage 4): 5,668 B of code once the eight inserts and RECT FLNG FILT are genies (0x2E80 until then); the code (2026-12-12 (fx-ports): +0x5F0, RECT, FLNG, FILT and the type decode, 11,678 B; 2026-12-07 (fix5auto): +0x200 from FDN8's span, a fresh instance's first pass; 2026-11-29 (swap-fast): +0x90 from POST's span, the slot block's L1 copy; (fx-cost / juno-lean): +0x100 from POST's span, the swaps' bypass and its flag; 2026-11-21 (fx-opt2): +0x200, TAPE and the shapers' multifunction loops; 2026-11-20 (clip-inner): +0x100 from POST's span, the inserts' clip flags; 2026-11-13: FUZZ / TAPE AUTO, TAPE PGAIN; 2026-11-12: AUTO, the gate, quiet; 0x1c00 until then; 0x1b00 until 2026-11-11: one, the bus pass's moved inserts); 0x1800 until
                                             # 2026-11-10: two slots' state and the unpacked records need the room)
INS_SW = 0xB80000 + (INS_L2_LOAD - 0x20000000) // 2          # 0xbd52c0 (0xbd5400 until 2026-12-22, 0xbd6640 until 2.0 stage 4 family 6)
INS_STATE_DM = 0x2E3000                                      # 2026-11-11 (perf): L1, in the zeros after the shared tail (was L2 0x200af400)
# the stereo inserts after the pan (docs/design/effects/inserts.md "After the pan", dnfw.inserts.post): their code in
# L2 after the inserts' state (below the sample machines' span), their state after the code, their rings
# in DDR. The engine's call of the FX sends (sw 0x1c3054) gets wr_inpost as its target; wr_inpost JUMPs on
# to the sends.
POST_L2_LOAD = 0x200ABF00                    # (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) 0x200AC000 2026-12-16 (stage 4 family 6) (0x200AE480 until then); 2026-12-16 (stage 4): right after the inserts' span (0x200AFB00 until then); 2026-12-12 (fx-ports): 0x390 down (WIDE's AP mode), same end; 2026-11-29: 0x100 up again (the inserts' span: the swaps' bypass); 2026-11-20 (clip-inner): 0x100 up (the inserts' span); 2026-11-12 (the guard's hold; the arbiter): 0x200b0000 until then, same end
POST_L2_SPAN = 0xF00                         # (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) 3,482 B of code; 0x1000 2026-12-16 (stage 4): 3,482 B of code once CHOR WIDE JUNO are genies (0x2000 until then); the code (2026-12-12 (fx-ports): +0x390, WIDE's AP mode, 7,626 B of code; 2026-11-29: -0x100 to the inserts, 7,120 B of code; 2026-11-20: -0x100, to the inserts; 7,002 B of code; 2026-11-16: +0x300, the side blocks moved up into the free 0x200b2100..0x200b2400;
                                             # 0x1c00 until then (7,034 B of 7,040 used); 4,078 B since 2026-11-11, the unrolled loops; 0x1000 before)
POST_SW = 0xB80000 + (POST_L2_LOAD - 0x20000000) // 2        # 0xbd5f80 (0xbd6000 until the 2.0 + v1.09 merge; 0xbd7240 until 2.0 stage 4 family 6)
# 2026-11-09: DRONE's BEAT side blocks at 0x200b1b00 (dnfw.inserts.post.SIDE_L2, 0x900 B, to A2F's start; 0x200b1800
# until 2026-11-16); the A2 filter
# machines' pass (dnfw.engines.analog2.filters.program): its code, then its state
A2F_L2_LOAD = 0x200ACE00                      # (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) 0x200AD000 2026-12-16 (stage 4 family 6) (0x200B0E80 until then); 2026-12-16 (stage 4 family 4): between XDLY and the side blocks, once the models are genies (0x200B2400 until then: its old span joins block C)
A2F_L2_SPAN = 0xD00                           # 2026-12-16 (stage 4 family 6): to the side blocks (0xC80 until then); (family 4) 3,022 B of code once the five models are units (0x1A00 until then); the code (2026-11-22: 0x3400 until XDLY took the tail; a2f.asm 6,248 B); then the state (dnfw.engines.analog2.filters.program.STATE)
A2F_STATE_DM = REGION[0]                      # 2026-11-11 (perf): the state in L1, the free 2 KB at the region's start
                                              # (was L2 0x200b5800: every word an L2 access, 4 cycles)
A2F_SW = 0xB80000 + (A2F_L2_LOAD - 0x20000000) // 2
POST_STATE_DM = 0x2E3A80                                     # L1 too (was L2 0x200b1000; 0x2e3a40 until 2026-12-12, fx-ports)
SENDS_SITE_SW = 0x1C3054                     # the engine: CJUMP 0x1c1738 (DB), then its two pushes
SENDS_SITE_STOCK = bytes.fromhex("04181c003817")
# 2026-11-10: the bus inserts (docs/design/effects/inserts.md "On the track's bus", dnfw.inserts.bus): FDN8 and XDLY per
# track on the routing's per-track blocks. 2026-11-11: the routing's first instruction after its per-track
# loop (sw 0x1c1fef) becomes JUMP wr_inbus, which does that instruction and JUMPs back to sw 0x1c1ff2, so
# the main bus is summed from the blocks after the inserts (until then the engine's call of the output
# stage, sw 0x1c307b, had wr_inbus as its target: the main mix never heard them). Its code in the
# 8.5 KB between the sample machines' (to 0x200bc300 since 1.1.1; 0x200bc000 until then) and PERC's (0x200be200); its state after it (the
# instances' stores, not loaded); each instance's DDR in dnfw.inserts.design (FDN8_RING_DDR,
# XDLY_LINES_DDR), not loaded either (a fresh instance clears, or never reads, what it has not written)
INSBUS_L2_LOAD = 0x200BC400                   # (2026-12-21: 0x100 up, to the sample machines' span: the cue output in pvmix; its state with it, still under the inserts' aux words at 0x200BDA00) (1.1.1: 0x300 up, to the sample machines; its end, the state's start, kept)
INSBUS_L2_SPAN = 0x1080                      # (2026-12-22: +0x200, multi-track cue: the cue sum in the bus pass, dnfw.inserts.bus cue; its state 0x200 up, into the bus pass's free room before the inserts' aux words; 0xE80 until then) (0x1180 until 1.1.1: insbus.asm is 3,458 B, 254 B of tail left; 0x1000 until 2026-11-12: the FDN8 bound by block, the gate and its counts; 0xc00 until 2026-11-11: the unrolled copy loops, insbus.asm 3,154 B)
INSBUS_SW = 0xB80000 + (INSBUS_L2_LOAD - 0x20000000) // 2    # 0xbde200 (0xbde180 until 2026-12-21, 0xbde000 until 1.1.1)
INSBUS_STATE_L2 = INSBUS_L2_LOAD + INSBUS_L2_SPAN            # 0x200bd480 (0x200bd280 until 2026-12-22, 0x200bd180 until 2026-12-21)
# 2026-11-12: the chorus SEND's TYPE JUNO (dnfw.inserts.jsend, docs/design/effects/inserts.md "The chorus send"): its code in L2 in
# the old MD state room after opt-samples' 0x200a0000..0x200a1800 (claimed in docs/research/coldfire/memory-map.md's SHARC list); the
# FX bus's CALL of the stock chorus retargeted to it; its scratch is the post pass's (L1), its words and ring in DDR
# (the 2.0 + upstream v1.12 merge, 2026-12-20): wr_jsend moved to the top of load on use's block C, right under the P-I curve
# table, in a 0x500 room (jsend.asm is 1,140 B, its 128 B tail kept); its old span 0x200A1800..0x200A2800 is park.asm's
# (below): block C gives up 0x500 B (29,184 -> 27,904 B), not the 0x1100 park.asm needs (with park.asm at block C's top the
# SHARC runner's image, every unit placed at once, no longer fitted the pool: SUB (576 B) found no place; it fits from a
# block C end of 0x200B5000, measured)
JSEND_L2_SPAN = 0x500                        # (0x1000 at 0x200A1800 until the 2.0 + v1.12 merge)
JSEND_L2_LOAD = PI_CURVE_L2 - JSEND_L2_SPAN  # 0x200b5100
JSEND_SW = 0xB80000 + (JSEND_L2_LOAD - 0x20000000) // 2       # 0xbda880 (0xbd0c00 until the 2.0 + v1.12 merge)
# Upstream v1.12 (stability audit F48, trial AB, pass 18): park.asm (wr_park). It writes 4 (MIDI, no engine) into the
# frame's machine word of each stock voice (frame machine 0..3: FM TONE, WAVETONE, FM DRUM, SWARMER) that has been silent
# with its gate off for PARK_BLOCKS blocks, until its next trigger (scripts/gen_park_asm.py). Upstream's place
# (SMP_L2_LOAD + SMP_L2_SPAN, 0x200b8000) is insbus.asm's here; the 2.0 + v1.12 merge (2026-12-20) puts it in JSEND's old
# span after opt-samples' old 0x200a0000..0x200a1800: its code and tail, then its state (0xC0 B, zeros; it uses 0xB8) at the
# span's end. In the handler's chain: entry_mark -> mbx -> park -> the loader (or the per-block call),
# dnfw.waverider.mbx.after_park
PARK_L2_LOAD = 0x200A1800
PARK_ROOM = 0xF40                                        # its code (3,746 B in v1.12) and its 128 B tail: 30 B spare
PARK_STATE_BYTES = 0xC0
PARK_SW = 0xB80000 + (PARK_L2_LOAD - 0x20000000) // 2      # 0xbd0c00
PARK_STATE_L2 = PARK_L2_LOAD + PARK_ROOM                 # 0x200a2740: 0xC0 bytes, zeros, to 0x200a2800
PARK_BLOCKS = 8                                          # quiet blocks before a voice is parked (5.3 ms; gen_park_asm)
# the frame source R12 the handler passes to the per-block call: the SPI2 receive ring's two pages (0x2c29d0, +0x1000;
# docs/research/sharc/link-research.md, sw 0x1ca020). Upstream's park.asm acts only on R12 in 0x2c0000..0x2c2000 (its
# runner's old frame place, the codec DAC page, which the runner left on 2026-11-14); here
# R12 must lie in the receive ring, which the runner pokes for park.asm's call (sharc_waverider_m4.unpack_call)
PARK_R12_LO, PARK_R12_HI = 0x2C29D0, 0x2C49D0
CHORUS_SITE_SW = 0x1C1BE1                    # the FX bus: CALL 0xb84d5c (DB), then its two pushes
CHORUS_SITE_STOCK = bytes.fromhex("0418b8005c4d")
assert PARK_STATE_L2 + PARK_STATE_BYTES <= MNM_SCRATCH_L2
# 2026-11-12 (perc-layout, scratch/perc-layout/README.md; claimed with the DSP memory arbiter, dsp-claims): PERC's code
# that only events run (the machines' knob scaling `host` and `init` steps, and three subroutines: dnfw.md.voice
# STEP_SPAN, dnfw.perc.program SUB_SPAN; on the SHARC runner, 88 cases, not one of their instructions ran in a steady
# block) in the last free L2 inside the floor, so PERC's own span keeps the code every block runs. The same L2 SRAM
# and I-cache as PERC's span: the same cost. name -> (load address, span, sw address)
PERC2A_L2_LOAD, PERC2A_L2_SPAN = 0x2009B400, 0x4C00          # to 0x200a0000: host bodies
PERC2B_L2_LOAD, PERC2B_L2_SPAN = 0x200A2800, 0x900           # after JSEND's: init bodies, 1,536 B (0x1000 until 2026-12-18: the RIFT walk's span took 0x80, then 0x180, 0x200, 0x100 and 0x200; 0x1400 until the 2.0 + fdn8clear merge: XDLY's host took its last 1 KB; 0x1800 to MNM_SCRATCH_L2 until 2.0's RIFT walk)
# 2.0 stage 4 (the md lamp, dnfw.waverider.mdgenie; the User's go, 2026-12-15): MACHINEDRUM's host bodies leave perc2a
# for its unit MD-E, perc2a's other code (the other machines' host bodies and subroutines) goes into perc2b's span, and
# perc2a's span becomes the end of the load-on-use pool's block A (dnfw.waverider.lou POOL_A)
from . import mdgenie as _mdgenie
PERC_SPANS = {name: (at, span, 0xB80000 + (at - 0x20000000) // 2)
              for name, at, span in (("perc2a", PERC2A_L2_LOAD, PERC2A_L2_SPAN),
                                     ("perc2b", PERC2B_L2_LOAD, PERC2B_L2_SPAN))
              if not (_mdgenie.ENABLED and name == "perc2a")}
assert PARK_STATE_L2 + PARK_STATE_BYTES <= PERC2B_L2_LOAD and PERC2B_L2_LOAD + PERC2B_L2_SPAN <= MNM_SCRATCH_L2
# 2.0 (the rift lamps, dnfw.rift.walk): the RIFT walk's span, rift.asm (smp.asm's tail jumps to it, it on to the
# inserts), from perc2b's tail (allotted by the core agent, 2026-12-15; docs/research/coldfire/memory-map.md)
# 2026-12-18 (the wide machine types, docs/design/dsp-load/dsp-room-2026-12-17.md 12): 0x200A3B80, 0x480 (0x200A3C00, 0x400
# until then): the walk with their runtime slots' table. The same day (RIFT's ORGAN and STRATA): 0x200A3A00, 0x600: the
# guard's floor by machine and its steal rule (dnfw.rift.walk FLOORS, STEAL_AT)
# 2026-12-19: 0x200A3800, 0x800: PERC's fades for a voice left out and back (dnfw.perc.guard _fade, _fade_in, _keep_last)
# The same day 0x200A3700, 0x900: the asks by machine and by JUNCTION's drum (dnfw.rift.asks), the newest strike's cost; then 0x200A3500, 0xB00:
# JUNCTION's ask by its panel
RIFT_L2_LOAD, RIFT_L2_SPAN = 0x200A3500, 0xB00
RIFT_SW = 0xB80000 + (RIFT_L2_LOAD - 0x20000000) // 2          # 0xbd1a80 (0xbd1b80, 0xbd1c00, 0xbd1d00 until 2026-12-19, 0xbd1e00 until 2026-12-18)
assert PERC2B_L2_LOAD + PERC2B_L2_SPAN <= XDLY_L2_LOAD and XDLY_L2_LOAD + XDLY_L2_SPAN <= RIFT_L2_LOAD
assert RIFT_L2_LOAD + RIFT_L2_SPAN <= MNM_SCRATCH_L2
ROUTE_SITE_SW = 0x1C1FEF                     # the routing, after its per-track loop: R2 = DM(0x257980)
ROUTE_SITE_STOCK = bytes.fromhex("021025008079")
ROUTE_RESUME_SW = 0x1C1FF2
# 2026-11-10: the L2 code spans are loaded as the code and 128 bytes of zeros, not padded to the span
# (each span's zeros counted in the 1 MiB DSP upload); what lies between is loaded with nothing. 128:
# the hardware rule BRANCH-12 (scripts/gate_hwrules.py) wants 12 valid 48-bit instructions (36 parcels,
# 72 bytes) after every branch, the code's last one included
L2_TAIL = 128
# (2.0 stage 2) load on use's block C: the L2 run the effects' code leaves as each family moves into genies [lo, hi), DM
# byte addresses on 0x100 (dnfw.waverider.lou.blocks; the effects' agent sets LO). Empty (LO == HI) until a family moves
POOL_C_HI = JSEND_L2_LOAD                   # (the 2.0 + v1.12 merge, 2026-12-20: jsend.asm's span on top; park.asm's for a day) 0x200B5600 (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) 0x200B5800 2026-12-16 (stage 4 family 3): the P-I curve table's start (PI_CURVE_L2: 0x200B5800..0x200B6000 is opt-md's, copied at power-on; smp.asm's start was named here)
POOL_C_LO = 0x200AE400                      # (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) block C keeps its 28,160 B; 0x200AE600 (family 6) the side blocks' end, all of it packed down to FDN8's old start (0x200B2400 until then); (family 4) the side blocks' end: A2F's old span (0x200B2400..0x200B3E00, the models now units) and XDLY's (family 3, 0x200B3E00 until family 4)
POOL_C = (POOL_C_LO, POOL_C_HI)
# 2026-11-12 (opt-stock item 1, the User's GO): the stock delay's control words and the stock chorus's state
# (DDR 0x80459130..0x8045a6cc) in the memory arbiter's L2 allotment, one piece: dnfw.waverider.stockfx.
from . import stockfx as _stockfx                # noqa: E402
CHORUS_DDR, CHORUS_BYTES, CHORUS_DM = _stockfx.CHORUS_DDR, _stockfx.CHORUS_BYTES, _stockfx.CHORUS_L2
FX_DDR, FX_BYTES, FX_DM = _stockfx.FX_DDR, _stockfx.FX_BYTES, _stockfx.FX_L2


def fx_patches() -> list[tuple[int, int, bytes, bytes]]:
    return _stockfx.patches(sw_to_load, l2_sw_to_load)


def fx_spans(stock: bytes) -> list[tuple[str, int, bytes]]:
    """the block loaded in L2 as the stock stream loads it in DDR: zeros but for the initial words stock's .data
    gives it (the chorus's last word, base + 0x1340, starts at 1.0: found by running engine init on both)"""
    if not _stockfx.ENABLED:
        return []
    return [("the stock delay's control words and chorus's state, from DDR 0x80459130, in L2 (stock's initial "
             "words; opt-stock)", FX_DM, bootstream.read_span(stock, FX_DDR, FX_BYTES))]


REVERB_SITE_SW = 0x1C1D11                    # the FX bus: CJUMP 0xb836bc (DB), then its two pushes
REVERB_SITE_STOCK = bytes.fromhex("0418b800bc36")
STOCK_REVERB_SW = 0xB836BC
# the sample machines (v0.13, docs/design/sampling/sampler.md): code in L2 after PERC's span, voices and
# scratch in L1 (Waverider's former loop room), the sample pool in DDR from 64 MB in
# 2026-11-09 (PLAITS' eleven engines took PERC's code past 144 KB): the sample machines' code moved
# below PERC, after FDN8's code (0x200aa000..0x200ae000), so PERC's span can grow up to the
# non-cacheable window's 64 KB margin (the User's choice for this limit, 2026-11-08: move the
# sample code down). Until then it followed PERC's span:
SMP_L2_LOAD = 0x200B5E00 + SMP_FREED         # (2.1: 0x200B9000, the engines in their lamp) (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) 0x200B6000 2026-11-09 .. 1.1.1; 0x200e0400 (PLAITS VA; 0x200df800 TB303; 0x200de400 PLAITS; 0x200dd400 2026-11-08; 0x200e3800 SOPHIE; 0x200e3000 v0.24..v0.42; 0x200d4000 v0.17..v0.23, 0x200d0000 until v0.16)
assert MAIN_TAP_L2 + 0x200 <= PIRS_TAB_L2 and PIRS_TAB_L2 + PIRS_TAB_BYTES <= FDN8_L2_LOAD          # (opt-md's gaps)
assert FDN8_L2_LOAD + FDN8_L2_SPAN <= INS_L2_LOAD
assert A2F_L2_LOAD + A2F_L2_SPAN <= POOL_C_LO and POOL_C_HI <= PI_CURVE_L2
assert INS_L2_LOAD + INS_L2_SPAN <= POST_L2_LOAD and POST_L2_LOAD + POST_L2_SPAN <= A2F_L2_LOAD
assert PI_CURVE_L2 + PI_CURVE_BYTES <= SMP_L2_LOAD
SMP_L2_SPAN = 0x6600 - SMP_FREED             # (2.1: 0x3400, the engines in their lamp: smp.asm 10,440 B) (2026-12-21: +0x100 at its end, to pvmix: the cue output; the bus inserts' code and state 0x100 up into the free 1 KB before the inserts' aux words, so nothing under it moves and the lamps' base key stays) 0x6500 until then (the 2.0 + upstream v1.09 merge, 2026-12-17: 0x200 down for smp.asm's fast PCM reader, 0x100 each from the inserts' and the post pass's host spans, each keeping its 128 B tail) upstream v1.08's fast PCM reader took smp.asm to 24,134 B; 0x6300 = 24.75 KB (1.1.1: upstream v1.04's preview check and v1.05's out_guard took smp.asm to
#                                              23,434 B, past the 22,960 B room: 0x300 from insbus.asm's span); v0.28: 24 KB (the re-latch took the code past 19 KB; 20 KB v0.18..v0.27, 32 KB until v0.16)
SMP_SW = 0xB80000 + (SMP_L2_LOAD - 0x20000000) // 2          # 0xbdaf00 (the 2.0 + v1.09 merge); 0xbdb000 (below PERC, 2026-11-09; 0xbf0200 PLAITS VA; 0xbefc00 TB303; 0xbef200 PLAITS; 0xbeea00 2026-11-08; 0xbf1c00 SOPHIE; 0xbf1800 v0.24..v0.42; 0xbea000 v0.17..v0.23)
PVMIX_ROOM = 0x840                           # (2026-12-21: the cue output, pvmix.asm 1,994 B; 0x650 = 1,616 B until then) its place: the last 2,112 B of the sample machines' L2 span (1 KB until the v0.59
                                             # merge: upstream's MON took pvmix, with our Overbridge add, to 1,088 B; 1.5 KB
                                             # until 2026-11-20: the mixer meters' DAC guard took it to 1,312 B, and the
                                             # levels pass took 780 B more of smp.asm's room; 1,408 B until the same evening:
                                             # Overbridge main's peaks, ob_peaks, took it to 1,544 B)
PVMIX_L2_LOAD = SMP_L2_LOAD + SMP_L2_SPAN - PVMIX_ROOM      # v0.25: pvmix.asm (wr_pvmix)
PVMIX_SW = 0xB80000 + (PVMIX_L2_LOAD - 0x20000000) // 2
SMP_STATE_DM, SMP_STATE_STRIDE = 0x2DEF00, 128  # 16 voices x 128 bytes (v0.15)
SMP_SCRATCH_DM = 0x2DF700                    # after 16 x 128 bytes of state (v0.15)
SMP_SCRATCH_BYTES = 0x100                    # dnfw.sampler.program.SC_WORDS must fit (test_waverider_dsp)
SMP_STAGE_DM = SMP_SCRATCH_DM + SMP_SCRATCH_BYTES   # the recorder's block (dnfw.sampler.machines.REC_STAGE)
SMP_LINK_DM = SMP_STAGE_DM + 0x80            # the fast link's scratch, then its packet buffer (v0.16)
SMP_POOL_DDR = _SM_POOL_DDR                  # the pool's directory, then its frames (dnfw.sampler.machines.POOL_DDR)
# v0.18: the DT2 reader's coefficients (dnfw.sampler.program.tables_bytes, from the owner's
# DT2 image) in DDR; each voice's decimator (12 words) in L1, where Waverider's loop was.
# 2026-11-12 (opt-samples, 16 voices with room to spare): every 96 kHz sample reads a row of six
# and every output sample the decimator's four, 640 DDR reads a voice-block. The interpolator's
# 256 x 6 now lie in L2, in the room the Machinedrum slots left (MD_STATE_L2, unused since
# 2026-11-10), the decimator's four and the gain in L1 after the voices' decimators (the 128 B
# below RELATCH, free since v0.28)
SMP_TABLES_DDR = 0x81218000                             # until 2026-11-12
# 2026-12-24: from L2 (0x200A0000..0x200A1800, STRETCH's since) to the start of L1 block 2 (l1b2_spans): 16 stereo voices read them
# 12,288 times a block (docs/design/dsp-load/voice-chain.md section 19). Only smp.asm reads them
SMP_TABLES_DM, SMP_TABLES_BYTES = 0x300000, 6 * 4 * 256   # .. 0x301800
L1B2_FREE = (SMP_TABLES_DM + SMP_TABLES_BYTES, 0x301A80)  # no boot span of a build: the sampler model's slot buffer (sampler.live.BUF) and, at run time, CMP3's words (2.2.0, dnfw.cmp3.design PAR .. WORDS_END, written by its unit only)
assert L1B2_FREE[1] <= MD_DELAY_L1
SMP_DEC_DM = SMP_LINK_DM + 0x500                        # 16 x 48 bytes, to 0x2e0080 (W2_RND_DM is 0x2e0100)
SMP_DTAB_DM = SMP_DEC_DM + 16 * 48                      # 0x2e0080: 20 B (sampler.program.RELATCH is 0x2e0100)
# 2026-11-12: the reader's taps through an L1 line (sampler.program.LINE_WORDS, 24 words), its tag the word
# before it, its switch the word before that: in the rest of that room (zeros at power-on; a render sets
# both before it reads the line)
SMP_LINE_DM = SMP_DTAB_DM + 0x20                        # 0x2e00a0..0x2e0100
# W2's random table (dnfw.waverider.live.rnd_table): Waverider is gone (v0.11), but
# RESONATOR, CZ and GRAN read it here
W2_RND_DM = 0x2E0100                                         # 256 float32 in [0, 1)
# v0.50: the recorder's GAIN (dnfw.sampler.machines.REC_GAIN): a buffer take's dB index (0: none,
# the RECORDER's v0.49 scaling) and its factor. v0.50 put them at 0x2e0080; v0.52 merge: that room is
# SMP_DTAB_DM's now, so they are the sample machines' scratch words 'rgain' and 'rgfac' (zeros at load)
REC_GAIN_DM = SMP_SCRATCH_DM + 0xF4                         # 0x2df7f4, 2 words
# PING (docs/ping.md): its code (entered from machine5_live's tail), 16 x 128 bytes
# of state, a few words of scratch, then its tables (dnfw.ping.live.tables_bytes).
# v0.45: PING removed. Only its code address stays in use (ping.asm, now the shared tail);
# PING_STATE_DM, PING_T_DM and PING_TABLES_DDR are no longer loaded or read by anything
# shipped, and are kept only for the retired generators (gen_ping/gran_asm's helpers).
PING_CODE_DM, PING_CODE_SPAN = 0x2E0500, 0x1800
PING_SW = PING_CODE_DM // 2                                  # 0x170280
# 2026-11-10 (stock-hotspots item 2, docs/stock-hotspots.md): the stock engine's 16 mono track buffers
# (128 B each, 32 floats) from DDR to L1: trackbuf.asm, run once from entry_mark.asm's first pass,
# copies them to TRACKBUF_DM (the 2 KB PING's state held, zeros in the stream) and re-points the two
# tables that hold their addresses. Its code is in the free span between ping.asm's tail and there.
TRACKBUF_CODE_DM = 0x2E1000
TRACKBUF_SW = TRACKBUF_CODE_DM // 2                          # 0x170800
# DPRO's interpolator table (320 words: DDRW's and DENS's busiest reads) in L1, copied there once by
# dnfw.mnm.dpro.build beside the L2 copy (hole F2 after trackbuf.asm, whose span ends here; docs/research/coldfire/memory-map.md)
MNM_INTERP_DM, MNM_INTERP_BYTES = 0x2E1200, 0x500
# 2026-11-12 (round 13, opt-host): the inserts' per-type skip counts (dnfw.perc.guard.INS_TSKIP), in L1 hole F2 after
# trackbuf.asm and DPRO's interp table (MNM_INTERP_DM), which it follows
INS_TSKIP_DM, INS_TSKIP_BYTES = 0x2E1700, 0x50       # then each insert pass's least room (guard.INS_ROOM)
TRACKBUF_DM, TRACKBUF_BYTES = 0x2E1D00, 16 * 128             # to 0x2e2500
TRACKBUF_DDR = 0x804ACF90                                    # where the stock puts them
TRACKAUX_DM, TRACKAUX_DDR, TRACKAUX_BYTES = 0x2E1C00, 0x804ACE90, 0x100   # the extra 256 B just below them
TRACKAUX_PTR = 0x254AA0                                      # the one word that holds its address
PING_STATE_DM = PING_CODE_DM + PING_CODE_SPAN                # 0x2e1d00
PING_T_DM = PING_STATE_DM + 16 * 128                         # 0x2e2500: t, then scratch
# GRAN (v0.10): PING's and SHFT's tables moved to DDR, so GRAN's code takes theirs
# in L1 (0x2e2540, where PING's tables were) and its state SHFT's (0x2e4b00)
PING_TABLES_DDR = 0x81210000
GRAN_CODE_DM = PING_T_DM + 0x40                              # 0x2e2540
GRAN_SW = GRAN_CODE_DM // 2                                  # 0x1712a0
GRAN_SCRATCH_DM = 0x2E3A00                                   # 32 words, after GRAN's code
# SHFT (docs/design/effects/shft.md): its code is in ping.asm; 16 x 256 bytes of state (zeros, so a
# fill block in the stream); its sine and pow2 tables (dnfw.shft.live) in DDR
SHFT_STATE_DM, SHFT_STATE_STRIDE = 0x2E3B00, 256             # after GRAN's code
SHFT_TABLES_DDR = 0x81212000
# GRAN (docs/design/effects/gran.md, filter type 8): 16 x 128 bytes of state in L1, its tables and
# 16 ring buffers of 32768 float32 (128 KB a track, zeros: a fill block) in DDR
GRAN_STATE_DM, GRAN_STATE_STRIDE = SHFT_STATE_DM + 16 * SHFT_STATE_STRIDE, 128   # 0x2e4b00
# v0.43: the Monomachine machines' render scratch (dnfw.mnm.core.Layout: the decimator's input,
# SID's phases, the coefficients, the words, DPRO's buffers) out of L2 into L1 after GRAN's state:
# every Monomachine voice reads and writes it all through its block (SID about 7,000 accesses,
# DDRW 6,800, docs/design/dsp-load/dsp-cost.md), and an L1 access costs no more than its instruction. The
# bookkeeping (keys, costs, the voice order, rests, strikes) stays at MNM_SCRATCH_L2.
# 2026-12-19 (audit pass 19): the voice order's words (perc.program.ORD_DM: KEYS .. SMP_I, 0xd0 bytes), after the shared
# tail's code (ping.asm, 182 bytes at PING_CODE_DM) in its zero-padded span, so they load as zeros. Upstream's address,
# not used on this line: perc.program.ORD_L1 is off (the merge of v1.13, 2026-12-21; here 0x2e0640.. is PERC's exp2)
ORD_DM = 0x2E0600
MNM_RENDER_DM = 0x2E5400
MNM_RENDER_BYTES = 0xD00                                     # to 0x2e6100 (core.RENDER_BYTES 0xcd0 used): TB303's KTAB
                                                             # follows (2026-11-12; 0x1000 to 0x2e6400 before)
# 2026-12-14 (opt16-smp): the sample reader's block path (sampler.fastread: its W, H and frames), transient in the same
# scratch: the sample voices render alone, after PERC's loop and before the inserts, each writing it before reading it.
# 2026-12-19: up to the wave bank's cursor only, which DPRO-DDRW and DPRO-DENS keep there from block to block
# 2026-12-25: DRONE (engines.drone.drone EAR_PAIR) keeps its ears' shared words in pairs in IN's words 0..49, written
# every half before its ears read them, within its own render (the runner's step scratch holds it to that)
SMP_FAST_DM = MNM_RENDER_DM
assert _smp_fast.BYTES <= _mnm_core.DG_AT < _mnm_core.RENDER_BYTES <= MNM_RENDER_BYTES
GRAN_TABLES_DDR = 0x81214000
GRAN_BUF_DDR, GRAN_BUF_STRIDE = 0x81400000, 0x20000
# v0.26: RESONATOR and CZ are gone (their types are the Monomachine machines', in PERC's
# voice: docs/design/md-mnm/mnm.md); their L1 code and scratch are zeros, their DDR the Monomachine's:
# its scratch (the decimator's buffers), then 16 slots' own state, 2 KB each

# its tables (from the owner's Monomachine OS) are decoded with the Machinedrum's, after
# the sine (dnfw.md.core.TABLE_LAYOUT["mnm"]), from what the ColdFire sends at power-on

DDR_FLOOR = 0x80600000                       # nothing of ours below this in DDR
IDLE_DM = 0x2DEA00                           # idle_load.asm
IDLE_SW = IDLE_DM // 2                       # 0x16f500
# 2026-11-28 (the debug monitor's DSP peek, dnfw.waverider.mbx): its code in L1 block 1's unclaimed 768 B between the SLICE / GRID
# relatch words and ping.asm (0x2E0200..0x2E0500), 64 B of NOPs after it; entry_mark.asm's last JUMP goes to its start (wr_mbx), smp.asm's
# idle / link choice to wr_mbx_pkt
MBX_DM = 0x2E0200
MBX_SW = MBX_DM // 2
MBX_DATA_DM, MBX_DATA_BYTES = MBX_DM + 0x280, 0x60   # 2026-12-12: sampler.machines MBX_UNITS, MBX_DUE, MBX_RAW
IDLE_STATE_DM = 0x2DE100                     # its save area and counters (state block tail)
COUNT_DM = 0x2DEC00                          # block_count.asm, after idle_load.asm
COUNT_SW = COUNT_DM // 2                     # 0x16f600: the entry JUMP's target, which goes on to PERC
EMARK_DM = 0x2DED00                          # entry_mark.asm: EMUCLK as the handler calls 0x1c2712
EMARK_SW = EMARK_DM // 2                     # 0x16f680
SLIP_DM = 0x2DEB80                           # page_slip.asm (upstream v1.05, audit F28): a skipped block flips the page too.
SLIP_SW = SLIP_DM // 2                       # 0x16f5c0. Upstream's 0x2ded80 is inside our entry_mark.asm (144 B, to
#                                              0x2ded90), and after it no 38 B + 64 B of NOPs fit before the lookup: here
#                                              in idle_load.asm's padding (276 B, to 0x2deb14; 108 B, then 90 B of NOPs)
L2_LOAD, L2_SW = 0x20000000, 0xB80000        # L2 code: load address 0x20000000 is sw 0xb80000

# stock sites
ENTRY_SW = 0x1C9448                          # i5=dm(-0x18,i6); r10=dm(-0x22,i6)
ENTRY_STOCK = bytes.fromhex("089ce80a089c5e05")
NOP16 = bytes.fromhex("0100")                # the firmware's own 16-bit NOP (sw 0x1c9447)
LOOKUP_DM = 0x25D748                         # frame nibble -> machine type, 8 words
LOOKUP_STOCK = (0, 1, 2, 3, 4, 0, 0, 0)
MACHINE6 = 6                                 # RESONATOR: lookup[6] = 6 (stock 0, FM Tone)
MACHINE7 = 7                                 # CZ: lookup[7] = 7 (stock 0, FM Tone)
# v0.13: the lookup moves to a 16-entry copy in our region (the frame field indexes it
# unmasked, sw 0x1c295d `R2 = DM(I5, M0)` after `I5 = 0x25d748` at sw 0x1c2958), so the
# machine types can grow past 8. The word before it is 0, as stock's is (0x25d744), so a
# frame value of -1 reads FM Tone as before. Types with no engine read 0 (FM Tone).
LOOKUP_SITE_SW = 0x1C2958                    # I5 = 0x25d748
LOOKUP_SITE_STOCK = bytes.fromhex("0f150025d748")   # parcels, MSW first
# 2026-12-18 (the wide machine types; dsp-room-2026-12-17.md 12): the lookup is here, the [-1] guard word (0), then 96 words,
# in L1 block 1 between FDN8's block buffers (fdn8.program.BUF_L1_END) and the Monomachine render scratch. Until then at
# 0x2DEE00 (63 words: exactly the room before the sample voices' state); those 256 B are free
WIDE_LOOKUP_DM, WIDE_LOOKUP_WORDS = 0x2E5200, 97
WIDE_LOOKUP_BYTES = 4 * WIDE_LOOKUP_WORDS                  # 388: to 0x2E5384
assert WIDE_LOOKUP_DM + WIDE_LOOKUP_BYTES <= 0x2E5400      # MNM_RENDER_DM
LOOKUP16_DM = WIDE_LOOKUP_DM + 4
# every type a track may hold: ours (v0.26: 17 with a Monomachine machine at 16; v0.44: BOUNCE at 17; the reserved types
# too), 63 (unused), then the wide machines' runtime slots, 64..95
MACHINE_TYPES = max(16, max(_mnm_types.CF_TYPES) + 1, max(_smp_types.TYPES) + 1, _wide_slots[-1] + 1)
SMP_ENGINE_SLOT = 5                          # the engine slot the sample machines borrow
SMP_TYPES = _smp_types.TYPES                 # ONESHOT WERP STRETCH REPITCH GRID SLICE (v0.19); v0.44 BOUNCE (17)
ENGINES = {5: "PERC", 8: "ONESHOT", 12: "GRID"}   # types with an engine of ours
MNM_TYPES = _mnm_types.TYPES                 # v0.26: the Monomachine machines (PERC's voice, so PERC's slot)
assert 1 + MACHINE_TYPES == WIDE_LOOKUP_WORDS, "the machine lookup: its guard word and a word a type"
RESERVED_TYPES = tuple(_mnm_types.RESERVED)   # a machine this build leaves out (dnfw.builder; the five removed
                                             # 2026-11-08 until 2026-11-11): the MIDI engine's slot, silent
MIDI_ENGINE_SLOT = 4                         # stock's MIDI machine: the DSP renders nothing for it

IDLE_SITE_SW = 0xB88ABB                      # prvIdleTask's back edge: jump (pc,-0x10)
IDLE_SITE_STOCK = bytes.fromhex("3e07ff00f0ff")
IDLE_RETURN_SW = 0xB88AAB                    # the loop's top: call prvCheckTasksWaitingTermination
CALL_SITE_SW = 0x1C9FB9                      # the handler's `r4 = 0x268438` before `cjump 0x1c2712`
CALL_SITE_STOCK = bytes.fromhex("040f26003884")
# v1.06 (audit F28): the audio task's skip, `IF NOT SZ JUMP (PC, 0xa)` to the JUMP back to its loop,
# becomes `IF NOT SZ JUMP SLIP_SW` (page_slip.asm), which flips the page word and goes back to the loop
SLIP_SITE_SW = 0x1C9FF1
SLIP_SITE_STOCK = bytes.fromhex("300700000a00")
# v0.25: the recorder's preview (dnfw.sampler.program.pvmix). The per-block driver's call of
# 0x1c9d3f (the main mix into the SPORT page): `CJUMP 0x1c9d3f (DB)` and its two delay-slot
# pushes, 18 bytes from sw 0x1c9fd2. The site becomes `JUMP PVMIX_SW`; wr_pvmix ends with
# these same three instructions (absolute: the call, its pushes and its return are stock's).
PVMIX_SITE_SW = 0x1C9FD2
PVMIX_SITE_STOCK = bytes.fromhex("04181c003f9dfe5f00814d18c09f1c00da9f")
# 2026-11-20 (the User): AMP ON/OFF for the drum machines (dnfw.waverider.ampsw, docs/design/ui/live-select.md). Two hooks in the
# per-slot chain sw 0x1c8ef1: A before the AMP loop (`R15 = DM(I6 - 33); I5 = DM(I6 - 24)`, 8 bytes: JUMP + NOP16), B
# after VOL's loop (`R1 = 0x4f800000`, 6 bytes: JUMP). ampsw.asm in L2 (the gap after PI-RS's table), its data in L1
from . import ampsw as _ampsw                   # noqa: E402
AMPSW_L2_LOAD, AMPSW_L2_SPAN, AMPSW_SW = _ampsw.CODE_L2_LOAD, _ampsw.CODE_SPAN, _ampsw.CODE_SW
AMPSW_DATA_DM, AMPSW_DATA_END = _ampsw.DATA_DM, _ampsw.END
AMPSW_A_SW, AMPSW_B_SW = _ampsw.SITE_A_SW, _ampsw.SITE_B_SW
# (2.2.0) CMP3's host (cmp3.asm: dnfw.cmp3.program host_program; the engine a unit of the wish-fx lamp) in the last 256 B of
# ampsw's old span, before fdn8.asm; the master's CJUMP of the stock compressor (sw 0x1c215c) retargeted to it
from ..cmp3 import design as _cmp3                 # noqa: E402
CMP3_L2_LOAD, CMP3_L2_SPAN = AMPSW_L2_LOAD + AMPSW_L2_SPAN, 0x100
CMP3_SW = 0xB80000 + (CMP3_L2_LOAD - 0x20000000) // 2
COMP_SITE_SW, COMP_SITE_STOCK = _cmp3.SITE_SW, _cmp3.SITE_STOCK
assert CMP3_L2_LOAD + CMP3_L2_SPAN <= FDN8_L2_LOAD
AMPSW_A_STOCK = bytes.fromhex("089cdf07089ce80a")    # R15 = DM(I6 - 33); I5 = DM(I6 - 24) (parcels, LSB first)
AMPSW_B_STOCK = bytes.fromhex("010f804f0000")        # R1 = 0x4f800000


class DspError(ValueError):
    pass


def _rift_types() -> tuple[int, ...]:
    """2.0 (the rift lamps): RIFT's types borrow PERC's engine slot, as the sample machines do (DN2-Rift's lookup); the
    RIFT walk (dnfw.rift.walk) writes their buffers, PERC and the sampler leave them alone"""
    from ..rift import walk as RW
    return RW.TYPES


def lookup16() -> bytes:
    """the relocated machine lookup: [-1] = 0, then type -> engine slot: the stock five
    and ours as themselves, the sample machines (8..12) to 5 -- PERC's slot, so the stock
    code takes the one path for them the runner and the instrument have proven (the
    record's +0x1b4 copy indexes 8-entry tables at sw 0x1c299f and in the render code; 8
    and above would read past them). PERC and the sample machines tell themselves apart by
    the frame's own type word; one whose machine has no renderer yet stays silent on that
    slot. A removed machine's reserved type (2026-11-08) reads 4, the MIDI machine's: the DSP
    renders nothing for it, so the track is silent (exactly 0 in the SHARC runner). In PERC's
    slot it would have had the stock render for that slot (peak 0.02: what PERC does not
    claim is not silent there), as engine 0 FM Tone. Any other type reads 0 (FM Tone), as
    stock answers 5-7. (2026-12-18) The wide machines' runtime slots (64..95) read 5 for good, as
    RIFT's types: the RIFT walk writes the slot's buffer (its genie's samples, or silence), nothing patches the word; 63,
    no machine's, reads 4. (2.0 stage 4, the wishes lamp: dnfw.waverider.syngenie) an engine's type reads 4 too, until its
    unit's last patch puts it on PERC's slot."""
    from . import syngenie as _sg
    table = [MIDI_ENGINE_SLOT if t in _sg.TYPES or (_mdgenie.ENABLED and t == _mdgenie.TYPE) else   # the md lamp too
             t if t < 5 or t in ENGINES and t < 8 else
             MIDI_ENGINE_SLOT if t in RESERVED_TYPES or t == _wide_slots[0] - 1 else
             SMP_ENGINE_SLOT if t in SMP_TYPES or t in MNM_TYPES or t in _rift_types() or t in _wide_slots else 0
             for t in range(MACHINE_TYPES)]
    return struct.pack(f"<{1 + MACHINE_TYPES}I", 0, *table)


def sw_to_load(sw: int) -> int:
    return LOAD_ALIAS + 2 * sw


def dm_to_load(dm: int) -> int:
    return LOAD_ALIAS + dm


def l2_sw_to_load(sw: int) -> int:
    return L2_LOAD + 2 * (sw - L2_SW)


def _code() -> dict:
    if not CODE.exists():
        raise DspError(f"{CODE.name} is missing: run scripts/gen_waverider_sharc.py")
    return json.loads(CODE.read_text(encoding="utf-8"))


def _chain():
    """the voice chain (dnfw.voicechain.live), or None"""
    from ..voicechain import live
    if live.chain_on() != _CHAIN or ("voicechain" in _code()) != _CHAIN:
        raise DspError("DN2_CHAIN is not what the DSP code was generated with")
    assert not _CHAIN or (live.ROOM == CHAIN_ROOM and live.AT == PERC_L2_LOAD + PERC_L2_SPAN + STEREO_ROOM)
    return live if _CHAIN else None


def objects() -> dict[str, bytes]:
    """The committed SHARC objects: PERC, the entry JUMP, the stubs, the filters, the machines."""
    spec = _code()
    return {name: sharc_object.load_bytes(bytes.fromhex(spec[name]["object_parcels_be"]))
            for name in ("perc", *PERC_SPANS, "smp", "entry_jump", "idle_load", "idle_jump", "block_count",
                         "entry_mark", "emark_jump", "page_slip", "slip_jump", "lookup_ptr", "ping", "trackbuf",
                         "pvmix", "pvmix_jump", "fdn8", "xdly", "cmp3", "inserts", "inspost", "insbus", "insbus_jump", "a2f",
                         "jsend", "rift", "ampsw", "ampsw_a_jump", "ampsw_b_jump", "mbx", "f2cap", "f2", "ldboot", "ldrb", "ldr", "ldrl1", "park", "voicechain", _smp_stereo.SPAN, _smp_stretch.SPAN)
            if name in spec}


def pvmix_object() -> bytes:
    """wr_pvmix with its last three instructions (48-bit placeholders) replaced by the
    stock's own call of 0x1c9d3f and its delay-slot pushes (section7 checks the stock has
    exactly these at PVMIX_SITE_SW)"""
    code = objects()["pvmix"]
    site = PVMIX_SITE_STOCK
    from ..sampler.program import PVMIX_TAIL
    code, after = code[:-6], code[-6:]          # the JUMP back to the driver stays
    tail = code[-len(PVMIX_SITE_STOCK):]
    for k, w in enumerate(PVMIX_TAIL):
        c = tail[6 * k:6 * k + 6]               # `R0 = imm32` (17a): its low parcels the immediate
        if c[2:4] != (w >> 16).to_bytes(2, "little") or c[4:6] != (w & 0xFFFF).to_bytes(2, "little"):
            raise DspError(f"pvmix.asm's last instructions are not its placeholders ({tail.hex()})")
    return code[:-len(PVMIX_SITE_STOCK)] + site + after


def _ins_state_spans() -> list[tuple[str, int, bytes]]:
    """the pre and post insert passes' state in L1 (2026-11-11, perf: they were in L2). Not all zeros: the pre
    pass's holds GATER's rate and pattern tables (ports), which perf's zero fill did not load"""
    from ..inserts import post as ins_post
    from ..inserts import program as ins_program
    return [("the inserts' claim: the unpacked records, the flags, the pass's words, GATER's and the loops' tables (L1)",
             INS_STATE_DM, ins_program.state_bytes()),
            ("the stereo inserts' state (L1)", POST_STATE_DM, ins_post.state_bytes())]


def _a2f_state_span(obj) -> tuple[str, int, bytes]:
    """the region's first 2 KB: the A2 filters' state and mix tables when that pass is built (2026-11-11,
    perf: they were in L2), else free since v0.11 (Waverider's reader and osc 2; zeros). 2026-11-21 (DSP room):
    ANALOG 2 and JUNO read these mix tables too (analog2.tables_at), so they are loaded whenever one of those is built"""
    if "a2f" not in obj and not _a2_tables_read():
        return ("free since v0.11 (Waverider's reader and osc 2; zeros)", REGION[0], b"")
    from ..engines.analog2.filters import program as a2f_program
    st = a2f_program.state_bytes()
    assert a2f_program.STATE == A2F_STATE_DM and len(st) <= 0x800 and A2F_STATE_DM + 0x800 <= STATE_DM
    return ("the A2 filters' state and mix tables (L1)", A2F_STATE_DM, st)


def spans() -> list[tuple[str, int, bytes]]:
    """(what, load address, payload) of every block this adds, in stream order.

    Each payload is zero-padded up to the next span's start (the last to REGION's
    end), so the region is written end to end and every code object is followed by
    at least 64 bytes of zeros (a zero word is a NOP)."""
    raw = _raw_spans()
    out = []
    for k, (what, at, payload) in enumerate(raw):
        end = raw[k + 1][1] if k + 1 < len(raw) else REGION[1]
        if len(payload) > end - at:
            raise DspError(f"{what} ({len(payload)} bytes) does not fit before {end:#x}")
        if "asm" in what and end - at - len(payload) < 64:
            raise DspError(f"{what} leaves fewer than 64 bytes of NOP padding")
        out.append((what, dm_to_load(at), payload + bytes(end - at - len(payload))))
    return out


def _raw_spans() -> list[tuple[str, int, bytes]]:
    """spans()' blocks before their padding: (what, DM address, payload), in address order"""
    from ..inserts import bus as ins_bus
    obj = objects()
    return [
        _a2f_state_span(obj),
        ("state: save area, PERC scratch, idle_load's counters (zeros)", STATE_DM, bytes(STATE_BYTES)),
        ("PERC state: 16 voices x 128 bytes (zeros)", PERC_STATE_DM, bytes(16 * PERC_STATE_STRIDE)),
        ("idle_load.asm (wr_idle)", IDLE_DM, obj["idle_load"]),
        ("page_slip.asm (wr_slip; upstream v1.05, audit F28)", SLIP_DM, obj["page_slip"]),
        ("block_count.asm (wr_count)", COUNT_DM, obj["block_count"]),
        ("entry_mark.asm (wr_emark)", EMARK_DM, obj["entry_mark"]),
        ("sample machines' state: 16 voices x 128 bytes (zeros)", SMP_STATE_DM, bytes(16 * SMP_STATE_STRIDE)),
        ("sample machines' scratch (zeros)", SMP_SCRATCH_DM, bytes(SMP_SCRATCH_BYTES)),
        ("the recorder's staging block: 32 floats (zeros)", SMP_STAGE_DM, bytes(0x80)),
        ("the fast link's scratch and packet buffer (zeros; v0.16)", SMP_LINK_DM, bytes(0x500)),
        ("sample machines' decimators: 16 voices x 48 bytes (zeros; v0.18), then the decimator's four"
         " coefficients and the gain (2026-11-12)", SMP_DEC_DM, bytes(16 * 48) + _smp_tables()[-_smp_dtab():]),
        # v0.45: PING removed: ping.asm is the shared tail alone (still at PING_SW; every
        # machine of ours returns through it). PING's state span went with it; the stub pads
        # with zeros to REGION's end, so those bytes still load as zeros.
        *((("mbx.asm (wr_mbx, wr_mbx_pkt: the debug monitor's DSP peek)", MBX_DM, obj["mbx"]),) if "mbx" in obj else ()),
        # 2026-12-12: its answer's units, DUE and the registers' staging, out of the link's receive buffer (sampler.machines)
        ("the DSP peek's answer: units, DUE, registers (zeros)", MBX_DATA_DM, bytes(MBX_DATA_BYTES)),
        ("ping.asm (wr_ping: the shared tail)", PING_CODE_DM, obj["ping"]),
        ("PERC's exp2 table, its L1 copy (2026-11-12)", PERC_EXP2_DM, _perc_exp2()),
        ("trackbuf.asm (wr_trackbuf: the stock track buffers to L1, once)", TRACKBUF_CODE_DM, obj["trackbuf"]),
        ("DPRO's interpolator table in L1 (zeros, filled by the build)", MNM_INTERP_DM, bytes(MNM_INTERP_BYTES)),
        ("the inserts' per-type skip counts (zeros), each pass's least room (none seen; 2026-11-12, round 13)",
         INS_TSKIP_DM, bytes(64) + (0x7FFFFFFF).to_bytes(4, "little") * 4),
        ("the bus XDLY instances' stores in L1 (zeros; 2026-11-13, lever 5: dnfw.inserts.bus.XD_STORE)",
         ins_bus.XD_STORE, bytes(ins_bus.D.XDLY_INSTANCES * ins_bus.XD_L1_STRIDE)),
        ("PERC's constant pool: 128 words, I6 at its middle while PERC runs (2026-11-21, dnfw.perc.cpool)",
         PERC_POOL_DM, _perc_pool()),
        ("the stock track buffers in L1 (zeros; 256 B extra block, then 16 x 128 B)", TRACKAUX_DM,
         bytes(TRACKAUX_BYTES + TRACKBUF_BYTES)),
        *_ins_state_spans(),
        ("the machine lookup, 96 types ([-1] guard, then the table; v0.13, here since 2026-12-18)", LOOKUP16_DM - 4, lookup16()),
        ("TB303's constants (KTAB, 2026-11-12: dnfw.engines.tb303.tb303_sched)", TB303_KTAB_DM, _tb303_ktab()),
        ("FDN8 state: its words, the LFOs' phases, the stock buffers' chunk table", FDN8_STATE_DM, _fdn8_state()),
        ("XDLY state: its words (zeros)", XDLY_STATE_DM, _xdly_state()),
        ("Machinedrum / Monomachine voices: 16 slots x 1 KB (zeros; L2 until 2026-11-10)", MD_STATE_DM,
         bytes(16 * _md_core().MD_STRIDE)),
    ]


def _perc_pool() -> bytes:
    """the constant pool's words, as scripts/gen_perc_asm.py wrote them beside perc.asm (dnfw.perc.cpool)"""
    from ..perc import cpool as CP
    spec = json.loads(PERC_POOL_JSON.read_text(encoding="utf-8"))
    assert spec["pool_dm"] == CP.POOL_DM == PERC_POOL_DM and len(spec["words"]) == CP.POOL_WORDS
    assert PERC_POOL_DM + 4 * CP.POOL_WORDS <= AMPSW_DATA_DM
    return struct.pack(f"<{CP.POOL_WORDS}I", *spec["words"])


def _perc_exp2() -> bytes:
    from ..perc import machines as PM
    data, at = PM.tables_bytes()
    out = data[at["exp2"]:at["tan"]]
    assert PERC_EXP2_DM + len(out) <= TRACKBUF_CODE_DM
    return out


def _tb303_ktab() -> bytes:
    import struct
    from ..engines.tb303 import tb303_sched as TBS
    from ..perc import live as PL
    assert TBS.KTAB_AT == TB303_KTAB_DM
    words = TBS.ktab_words(PL.layout().md.mnm)
    assert len(words) <= TBS.KTAB_N and TB303_KTAB_DM + 4 * TBS.KTAB_N <= 0x2E6300
    return struct.pack(f"<{len(words)}I", *words)


def stock_sine() -> bytes:
    """stock's L1 sine S1 as its boot stream loads it (DT2_SECTIONS' section 7; 1.11 and 1.12 are the same)"""
    import os
    import pathlib
    from ..image import bootstream as BS
    data = pathlib.Path(os.environ["DT2_SECTIONS"], "section_7_BLOB.bin").read_bytes()
    return BS.read_span(data, dm_to_load(STOCK_SINE_DM), 4 * STOCK_SINE_N)


def _fdn8_state() -> bytes:
    if not _sel.on("FX_FDN8"):
        return b""
    from ..fdn8 import program as fdn8_program
    assert fdn8_program.STATE == FDN8_STATE_DM and fdn8_program.RING == FDN8_RING_DDR
    assert FDN8_STATE_DM >= MNM_RENDER_DM + MNM_RENDER_BYTES
    return fdn8_program.state_bytes()


def _xdly_state() -> bytes:
    if not _sel.on("FX_XDLY"):
        return b""
    from ..xdly import program as xdly_program
    from ..fdn8 import program as fdn8_program
    assert xdly_program.STATE == XDLY_STATE_DM
    assert fdn8_program.STATE + fdn8_program.STATE_BYTES <= XDLY_STATE_DM
    return xdly_program.state_bytes()


def delay_call() -> bytes:
    """the FX bus's CALL at DELAY_SITE_SW with wr_xdly as its target: the same instruction
    (parcels 0x1804, then the 24-bit address), only the address changed; the stock call when
    this build has no XDLY (dnfw.builder)"""
    if not _sel.on("FX_XDLY"):
        return DELAY_SITE_STOCK
    if XDLY_SW >> 24:
        raise DspError("wr_xdly is beyond a 24-bit address")
    return DELAY_SITE_STOCK[:2] + struct.pack("<HH", XDLY_SW >> 16, XDLY_SW & 0xFFFF)


def chorus_call() -> bytes:
    """the FX bus's CALL at CHORUS_SITE_SW with wr_jsend as its target: the same instruction (parcels 0x1804, then the
    24-bit address), only the address changed (2026-11-12, the chorus send's TYPE JUNO)"""
    if JSEND_SW >> 24:
        raise DspError("wr_jsend is beyond a 24-bit address")
    return CHORUS_SITE_STOCK[:2] + struct.pack("<HH", JSEND_SW >> 16, JSEND_SW & 0xFFFF)


def _ins():
    from ..inserts import design as ins_design
    return ins_design


def sends_cjump() -> bytes:
    """the engine's CJUMP at SENDS_SITE_SW with wr_inpost as its target: the same instruction
    (type 8a CJUMP (DB), parcels 0x1804, then the 24-bit address), only the address changed"""
    if POST_SW >> 24:
        raise DspError("wr_inpost is beyond a 24-bit address")
    return SENDS_SITE_STOCK[:2] + struct.pack("<HH", POST_SW >> 16, POST_SW & 0xFFFF)


def byp_stock(stage: int) -> bytes:
    """stock's `CJUMP STAGE (DB)` (type 8a, parcels 0x1804, then the 24-bit address), as at each BYP site"""
    return bytes.fromhex("0418") + struct.pack("<HH", stage >> 16, stage & 0xFFFF)


# 2026-11-29 (fxfix): OFF. With the three call sites retargeted (fx-cost, 9bdb2641) the DSP hung on the DN2 (no sound;
# no ColdFire frame taken after block 0), which the SHARC runner did not reproduce. Stock's BR / OVER / SRR run as
# before fx-cost (the swaps keep working: fxs_frame holds the stock cells at 0); the entries in inserts.asm stay unused
BYP_ON = False


def byp_patches() -> list[tuple[int, str, bytes, bytes]]:
    """2026-11-29 (fx-cost): stock's calls of its BR / OVER / SRR stages retargeted to the swaps' entries in inserts.asm
    (dnfw.inserts.design.BYP_SITES, program.bypass): (site sw, name, stock bytes, new bytes), only the address changed.
    None while BYP_ON is off (fxfix)"""
    if not BYP_ON:
        return []
    assert _ins().BYP_EMIT, "BYP_ON needs the bypass code: dnfw.inserts.design.BYP_EMIT"
    out = []
    for (site, name, stage), entry in zip(_ins().BYP_SITES, _ins().BYP_SW):
        if entry >> 24:
            raise DspError(f"the {name} entry is beyond a 24-bit address")
        out.append((site, name, byp_stock(stage), byp_stock(entry)))
    return out


def comp_cjump() -> bytes:
    """(2.2.0) the master's CJUMP (DB) of the stock compressor at COMP_SITE_SW with wr_cmp3 as its target: the same
    instruction, only the 24-bit address changed; the stock CJUMP when this build has no CMP3 host"""
    if "cmp3" not in _code():
        return COMP_SITE_STOCK
    if CMP3_SW >> 24:
        raise DspError("wr_cmp3 is beyond a 24-bit address")
    return COMP_SITE_STOCK[:2] + struct.pack("<HH", CMP3_SW >> 16, CMP3_SW & 0xFFFF)


def reverb_cjump() -> bytes:
    """the FX bus's CJUMP at REVERB_SITE_SW with wr_fdn8 as its target: the same instruction
    (type 8a CJUMP (DB), parcels 0x1804, then the 24-bit address), only the address changed; the
    stock CJUMP when this build has no FDN8 (dnfw.builder)"""
    if not _sel.on("FX_FDN8"):
        return REVERB_SITE_STOCK
    target = reverb_target()
    if target >> 24:
        raise DspError("the reverb's entry is beyond a 24-bit address")
    return REVERB_SITE_STOCK[:2] + struct.pack("<HH", target >> 16, target & 0xFFFF)


def reverb_target() -> int:
    """the FX bus's reverb CJUMP's target: wr_rvboost (dnfw.fdn8.boost, at the end of xdly.asm: the send reverb's BOOST,
    which goes on to wr_fdn8) when this build has XDLY's span, else wr_fdn8 itself"""
    if not _sel.on("FX_XDLY"):
        return FDN8_SW
    from ..fdn8 import boost as _boost
    from . import loader as _loader
    labs = _loader._label_sw("xdly", XDLY_SW)
    if _boost.LABEL not in labs:
        raise DspError(f"xdly.asm has no {_boost.LABEL} (scripts/gen_xdly_asm.py, then gen_waverider_sharc.py --assemble)")
    return labs[_boost.LABEL]


def _shft_tables() -> bytes:
    from ..shft import live as shft_live
    return shft_live.tables_bytes()[0]


def _md_core():
    from ..md import core
    return core


def _digibank_room() -> None:
    """DDRW's and DENS's Digibank stand-in (built by the DSP, never shipped: dnfw.mnm.core DIGI)
    must lie past the Machinedrum and Monomachine tables and before the P-I delay lines."""
    from ..mnm import core as MNC
    mdc = _md_core()
    at = MD_TABLES_DDR + mdc.TABLE_LAYOUT["mnm"][0] + MNC.DIGI_OFF
    end = at + 4 * MNC.DIGI_WORDS
    if at < MD_TABLES_DDR + mdc.TABLE_LAYOUT["_end"][0] or end > MD_DELAY_DDR:
        raise DspError(f"the Digibank stand-in {at:#x}..{end:#x} overlaps the tables or the delay lines")


def _dpro_on() -> bool:
    """DPRO-DDRW or -DENS in this build (2026-11-11: back): the Digibank stand-in and the DPRO
    tables' L2 room"""
    return bool({"DPRO-DDRW", "DPRO-DENS"} & set(_mnm_types.NAMES))


def f2_objects() -> dict[str, int]:
    """2026-11-22: FILTER 2's objects (dnfw.filter2) and their sw: wr_f2cap, then wr_f2 (2026-11-23: in L2 below the
    floor, f2_l2_spans; they were in L1 block 2)"""
    from ..filter2 import design as F2
    return {"f2cap": F2.CAP_SW, "f2": F2.F2_SW}


def l1b2_spans() -> list[tuple[str, int, bytes]]:
    """2026-11-16: (what, load address, payload) of what goes in L1 block 2 (until 2026-12-18 the P-I delay lines' zeros
    too: they are MACHINEDRUM's lamp's area now, MD_DELAY_L1).
    2026-11-22: FILTER 2's data (zeros; dnfw.filter2). 2026-11-23 (the User): no code of ours in L1 block 2 (it holds
    the DSP's PM data cache): FILTER 2's code went to L2 (f2_l2_spans)"""
    poly = _smp_tables()[:-_smp_dtab()]
    assert len(poly) == SMP_TABLES_BYTES
    out: list[tuple[str, int, bytes]] = [
        ("the DT2 sample reader's interpolator coefficients, in L1 block 2 (from the owner's DT2 image)", dm_to_load(SMP_TABLES_DM), poly)]
    obj = objects()
    if "f2" in obj and "f2cap" in obj:
        from ..filter2 import design as F2, sides as F2L
        assert MD_DELAY_L1_END <= F2.STATE
        out.append(("FILTER 2's state, PAR input, scratch and save area (zeros), in L1 block 2", dm_to_load(F2.STATE),
                    bytes(F2L.data_end() - F2.STATE)))
    from ..inserts import program as ins_program  # 2026-11-28 (fx1-swap, four slots): the pre pass's 64 instances' state
    assert MD_DELAY_L1_END <= ins_program.STATE and ins_program.STATE + ins_program.STATE_BYTES <= 0x31B000
    from . import lou as _lou                     # (plugins.md 10.9) the L1 areas' pool: after the inserts' last buffer,
    from ..inserts import design as _insd         # before FILTER 2's data
    assert all(ins_program.XBUF + 4 * _insd.BLOCK <= lo and hi <= 0x31B000 or (lo, hi) == (MD_DELAY_L1, MD_DELAY_L1_END)
               for lo, hi in _lou.L1_POOL)        # ... and MACHINEDRUM's lines' place (2026-12-18)
    out.append(("the inserts' state: 64 (voice slot, insert slot) instances x 32 B (zeros), in L1 block 2",
                dm_to_load(ins_program.STATE), ins_program.state_l1b2()))
    if (vc := _chain()) is not None:
        out += [(what, dm_to_load(at), data) for what, at, data in vc.l1_spans()]
    return out


def _check_l1b2(stock: bytes, span_list) -> None:
    """every L1 block 2 span below the PM cache (0x31C000), off the free part after the coefficients (L1B2_FREE), on no other span and on
    no stock block; the coefficients alone below that part, and there"""
    at_ = sorted((at, at + len(p)) for _, at, p in span_list)
    if any(hi > lo for (_, hi), (lo, _) in zip(at_, at_[1:])):
        raise DspError("two L1 block 2 spans overlap")
    table = (dm_to_load(SMP_TABLES_DM), dm_to_load(SMP_TABLES_DM + SMP_TABLES_BYTES))
    if at_[0] != table:
        raise DspError(f"L1 block 2 does not start with the reader's coefficients: {at_[0]}")
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        if (lo, hi) != table and not (dm_to_load(L1B2_FREE[1]) <= lo and hi <= dm_to_load(0x31C000)):
            raise DspError(f"{what} at {lo:#x} leaves L1 block 2's room")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} overlaps the stock block at {b.target:#x}")


def _f2_rings() -> list[tuple[str, int, bytes]]:
    """2026-12-10 (the User's DN2: FILTER 2 COMB - / + clicked on each voice's first note after the type was taken, the
    slot dry 10.7 ms while its ring was cleared a chunk a block): FILTER 2's comb rings zero from the load at power-on,
    as stock's boot clears filter 1's (its init's loop 0xb80546), and never cleared again (dnfw.filter2.stock)"""
    if "f2" not in objects():
        return []
    from ..filter2 import design as F2, sides as F2L
    # (2026-12-25, the rings F2.RING_STRIDE apart: slots 0..14 below STOCK_DDR, slot 15's after DDR_HI, filter2.design)
    return [("FILTER 2's comb rings: voice slots 0..14, 8,192 float32 each (zeros; 2026-12-10)", F2.RING_DDR,
             bytes(F2.STOCK_DDR - F2.RING_DDR)),
            ("FILTER 2's comb rings: voice slot 15's, 8,192 float32 (zeros; 2026-12-25)", F2.RING15, bytes(F2.RING_BYTES)), *F2L.ddr_spans()]


def _chain_ddr_spans() -> list[tuple[str, int, bytes]]:
    return vc.ddr_spans() if (vc := _chain()) is not None else []


def _worst() -> bytes:
    from ..perc import costs
    return costs.table_bytes()


def ddr_spans() -> list[tuple[str, int, bytes]]:
    """(what, load address, payload) of each DDR span (load address = address): the
    machines' and filters' state (zeros, so fill blocks) and tables."""
    if _dpro_on():
        _digibank_room()
    return [
        # (v0.45: "PING tables" at PING_TABLES_DDR dropped with PING)
        # v0.31: PERC's amp modulation (AMD) reads SHFT's sine here (dnfw.perc.live.layout).
        # v0.28 dropped this span with SHFT, so AMD read whatever the DDR held: on the
        # instrument any AMD above 0 silenced everything until a reboot (users' reports on
        # v0.29 and v0.30). The sine only; test_waverider_dsp checks every table PERC reads
        # is loaded by a span.
        # 2026-11-10 (shrink): AMD's sine and PERC's tan ship over the link (perc.machines.shipped_tail)
        # 2026-11-20 (DRUM's room): PERC's DDR exp2 (2,052 B) is no longer loaded: the program and the sample machines
        # read its L1 copy (PERC_EXP2_DM) since 2026-11-12, and no code of ours names 0x81216000..0x81216804
        # (dnfw.perc.live.table_words holds no words there either)
        ("each PERC and Monomachine machine's worst block, cycles (upstream v1.06; dnfw.perc.costs)", WORST_DDR,
         _worst()),
        ("Machinedrum sine and tables (zeros: the DSP decodes them; v0.24)", MD_TABLES_DDR,
         bytes(_md_core().TABLE_LAYOUT[_md_core().SHIPPED][0])),
        # v0.26: what ships (the host's pitch table and zpack) comes over the fast link from
        # the ColdFire at power-on (dnfw.mods.waverider's table chunk): not in this stream
        ("Machinedrum P-I delay lines: 16 slots x 8 KB (zeros; v0.32)", MD_DELAY_DDR,
         bytes(16 * _md_core().PI_DELAY_STRIDE)),
        ("FDN8's ring: 64 K float32 (zeros)", FDN8_RING_DDR, bytes(FDN8_RING_BYTES)),
        ("the inserts' TAPE rings: 64 instances x 512 float32 (zeros)", _ins().TP_RING_DDR,
         bytes(_ins().RECORDS * 4 * _ins().TP_RING)),
        ("the post inserts' rings (CHOR, WIDE): 16 voice slots x 1024 float32 (zeros)", _ins().POST_RING_DDR,
         bytes(16 * 4 * _ins().POST_RING)),
        ("the chorus send's JUNO: its words and ring (zeros; 2026-11-12)", _ins().JS_STATE,
         bytes(_ins().JS_END - _ins().JS_STATE)),
        ("sample pool: its empty directory's magic and count (v0.17: no test sounds; the +Drive's load in)",
         SMP_POOL_DDR, _smp_pool()[:8]),
        ("sample pool: the rest of its directory and names (zeros)", SMP_POOL_DDR + 8,
         bytes(len(_smp_pool()) - 8))] + _f2_rings() + _chain_ddr_spans() + _ldprobe_ddr_spans()


def _ldprobe_ddr_spans() -> list[tuple[str, int, bytes]]:
    """2.0 on-demand probe: the stub and the sled in DDR's VISA window (datasheet table 6: code fetch 0x80a00000..)"""
    from . import ldprobe
    if not ldprobe.ENABLED:
        return []
    return [("the load probe's DDR stub and sled (ldprobe)", ldprobe.DDR_DEST, ldprobe.dest_image())]


def _perc_sine() -> bytes:
    from ..shft import live as SL
    data, at = SL.tables_bytes()
    return data[at["sin"]:at["pow2"]]


def _smp_tables() -> bytes:
    from ..sampler import program as smp_program
    return smp_program.tables_bytes()


def _smp_dtab() -> int:
    from ..sampler import program as smp_program
    assert len(_smp_tables()) == smp_program.POLY_BYTES + smp_program.DTAB_BYTES
    return smp_program.DTAB_BYTES


def _smp_pool() -> bytes:
    from ..sampler import live as smp_live
    # v0.17: the Machinedrum's tables needed the DSP image's room, and since v0.16 the
    # +Drive holds the owner's own samples: the build ships an empty pool (the runner puts
    # the test sounds in itself, as the ColdFire's loader would)
    return smp_live.pool_bytes([], SMP_POOL_DDR)


# 2026-11-23 (the User): L2 between the stock image and the floor (_check_l2: image + 64 KB) holds FILTER 2's code
# alone: 0x20088400.., where complex-ping's mods ran code on units, and nothing of stock's touches L2 above its image
# (scripts/sharc_l2_ceiling.py)
L2_LOW = (0x20088400, L2_IMAGE_END + 0x10000)
L2_LOW_SPANS = ("f2cap.asm", "f2.asm")         # the spans' `what` starts with one of these


def f2_l2_spans() -> list[tuple[str, int, bytes]]:
    """2026-11-23: FILTER 2's code in L2 (dnfw.filter2.design CAP_L2, F2_L2), each with L2_TAIL zeros after it"""
    obj = objects()
    if "f2" not in obj or "f2cap" not in obj:
        return []
    from ..filter2 import design as F2
    out = []
    for name, at, span, what in (("f2cap", F2.CAP_L2, F2.CAP_SPAN, "f2cap.asm (wr_f2cap: FILTER 2's PAR input)"),
                                 ("f2", F2.F2_L2, F2.CODE_SPAN, "f2.asm (wr_f2: FILTER 2, from ampsw's hook A)")):
        code = obj[name]
        if span - len(code) < L2_TAIL:
            raise DspError(f"{name}.asm ({len(code)} bytes) leaves fewer than {L2_TAIL} bytes of its L2 span")
        out.append((f"{what}, in L2 below the floor", at, code + bytes(L2_TAIL)))
    return out


def l2_spans() -> list[tuple[str, int, bytes]]:
    """(what, load address, payload) of what goes in L2: PERC's code, then the sample
    machines', each zero-padded to its span (so at least 64 bytes of NOPs after it)."""
    obj = objects()
    out = []
    for what, name, at, span in (("perc.asm (wr_perc), in L2", "perc", PERC_L2_LOAD, PERC_L2_SPAN),
                                 *((f"{n}.asm (PERC's event code), in L2", n, a, sp)
                                   for n, (a, sp, _sw) in PERC_SPANS.items() if n in obj),
                                 ("smp.asm (wr_smp), in L2", "smp", SMP_L2_LOAD, SMP_L2_SPAN)):
        code = obj[name]
        if name == "smp":                       # v0.25: wr_pvmix in the span's last 1 KB
            room = PVMIX_L2_LOAD - at
            pv = pvmix_object()
            if room - len(code) < 64 or PVMIX_ROOM - len(pv) < 64:
                raise DspError(f"smp.asm ({len(code)} bytes) or pvmix.asm ({len(pv)}) leaves fewer than "
                               "64 bytes of its room")
            out.append((what, at, code + bytes(room - len(code)) + pv + bytes(PVMIX_ROOM - len(pv))))
            continue
        if span - len(code) < 64:
            raise DspError(f"{name}.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
        out.append((what, at, code + bytes(span - len(code))))
    from ..sampler import dt2lamp as _DT          # (2.1) with the engines' lamp, the two spans' code is its unit's
    if not _DT.on() and (_smp_stereo.SPAN in obj) != bool(STEREO_ROOM):
        raise DspError("DN2_CHAIN and DN2_STEREO are not what the DSP code was generated with")
    if STEREO_ROOM:
        out.append(_smp_stereo.l2_span(obj.get(_smp_stereo.SPAN, b"")))
    out.append(_smp_stretch.l2_span(obj.get(_smp_stretch.SPAN, b"")))
    # v0.32: the voices' working state (zeros)
    out.append(("Monomachine scratch and the voice order, in L2 (zeros; v0.32)",
                MNM_SCRATCH_L2, _mnm_scratch()))
    if _dpro_on():
        out.append(("the DPRO tables' room in L2 (zeros, filled by the build; v0.36)", MNM_DT_L2,
                    bytes(MNM_DT_BYTES)))
    out.append(("the main mix's tap for the recorder's MAIN, in L2 (zeros; v0.37)", MAIN_TAP_L2,
                bytes(MAIN_TAP_BYTES)))
    code = obj["fdn8"]
    if FDN8_L2_SPAN - len(code) < L2_TAIL:
        raise DspError(f"fdn8.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
    out.append(("fdn8.asm (wr_fdn8), in L2", FDN8_L2_LOAD, code + bytes(L2_TAIL)))
    code = obj["xdly"]
    if XDLY_L2_SPAN - len(code) < L2_TAIL:
        raise DspError(f"xdly.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
    out.append(("xdly.asm (wr_xdly), in L2", XDLY_L2_LOAD, code + bytes(L2_TAIL)))
    code = obj["inserts"]
    if INS_L2_SPAN - len(code) < L2_TAIL:
        raise DspError(f"inserts.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
    out.append(("inserts.asm (wr_ins), in L2", INS_L2_LOAD, code + bytes(L2_TAIL)))
    from ..inserts import program as ins_program
    assert ins_program.CLAIM == INS_STATE_DM
    code = obj["inspost"]
    if POST_L2_SPAN - len(code) < L2_TAIL:
        raise DspError(f"inspost.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
    out.append(("inspost.asm (wr_inpost), in L2", POST_L2_LOAD, code + bytes(L2_TAIL)))
    from ..inserts import post as ins_post
    assert ins_post.STATE == POST_STATE_DM
    # both states are zeros in L1, inside the shared tail's zero fill (spans(): ping.asm's payload runs to FDN8's
    # state), clear of ping.asm's code and of FDN8's state and the Monomachine render scratch
    assert PING_CODE_DM + 0x400 <= INS_STATE_DM
    assert INS_STATE_DM + len(ins_program.state_bytes()) <= POST_STATE_DM
    assert POST_STATE_DM + len(ins_post.state_bytes()) <= MNM_RENDER_DM
    code = obj["jsend"]
    assert POOL_C_HI <= JSEND_L2_LOAD and JSEND_L2_LOAD + JSEND_L2_SPAN <= PI_CURVE_L2
    if JSEND_L2_SPAN - len(code) < L2_TAIL:
        raise DspError(f"jsend.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
    out.append(("jsend.asm (wr_jsend: the chorus send's JUNO), in L2", JSEND_L2_LOAD, code + bytes(L2_TAIL)))
    if "rift" in obj:                            # 2.0: the RIFT walk (dnfw.rift.walk)
        code = obj["rift"]
        if RIFT_L2_SPAN - len(code) < L2_TAIL:
            raise DspError(f"rift.asm ({len(code)} bytes) leaves fewer than {L2_TAIL} bytes of its L2 span")
        out.append(("rift.asm (wr_rift: RIFT's genies), in L2", RIFT_L2_LOAD, code + bytes(L2_TAIL)))
    code = obj["insbus"]
    if INSBUS_L2_SPAN - len(code) < L2_TAIL:
        raise DspError(f"insbus.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
    out.append(("insbus.asm (wr_inbus), in L2", INSBUS_L2_LOAD, code + bytes(L2_TAIL)))
    if "ampsw" in obj:                           # 2026-11-20: AMP ON/OFF's hooks (dnfw.waverider.ampsw)
        code = obj["ampsw"]
        if AMPSW_L2_SPAN - len(code) < L2_TAIL:
            raise DspError(f"ampsw.asm ({len(code)} bytes) leaves fewer than {L2_TAIL} bytes of its L2 span")
        out.append(("ampsw.asm (wr_asw: AMP ON/OFF's two hooks), in L2", AMPSW_L2_LOAD, code + bytes(L2_TAIL)))
    if "cmp3" in obj:                            # (2.2.0) CMP3's host (dnfw.cmp3.program host_program)
        code = obj["cmp3"]
        if CMP3_L2_SPAN - len(code) < L2_TAIL:
            raise DspError(f"cmp3.asm ({len(code)} bytes) leaves fewer than {L2_TAIL} bytes of its L2 span")
        out.append(("cmp3.asm (wr_cmp3: CMP3's host, the master compressor's slot), in L2", CMP3_L2_LOAD, code + bytes(L2_TAIL)))
    from ..inserts import bus as ins_bus
    assert ins_bus.STATE == INSBUS_STATE_L2 and ins_bus.END <= PERC_L2_LOAD
    assert (ins_bus.SITE_SW, ins_bus.RESUME_SW) == (ROUTE_SITE_SW, ROUTE_RESUME_SW)
    assert SMP_L2_LOAD + SMP_L2_SPAN <= INSBUS_L2_LOAD
    assert (_ins().FDN8_SW, _ins().XDLY_SW, _ins().BUS_STATE) == (FDN8_SW, XDLY_SW, INSBUS_STATE_L2)
    out.append(("the bus inserts' head: each instance's owner (zeros), the engines' I/O descriptor",
                INSBUS_STATE_L2, ins_bus.state_bytes()))
    # the pre pass's one insert after the pass's 48-bit JUMP (2026-11-11; the moved slot 2s' state, which the bus
    # pass ran through it, went with INSERT 2 on 2026-11-28)
    assert _ins().INS_ONE_SW == INS_SW + 3 + 3 * len(_ins().BYP_SITES)
    assert _ins().BYP_SW == tuple(INS_SW + 3 + 3 * k for k in range(len(_ins().BYP_SITES)))
    # 2026-11-12: the insert instances' aux words (dnfw.inserts.design.AUTO_L2 .. BUS_AUX_END: AUTO's powers and the
    # guard's hold, perc.guard.ins_gate; the pre pass's, the bus instances'), zeros
    out.append(("the inserts' aux words: AUTO, the guard's hold (zeros), in L2", _ins().AUTO_L2,
                bytes(_ins().QUIET_END - _ins().AUTO_L2)))      # (and the per-voice quiet marks, design.QUIET_L2)
    if "a2f" in obj:                             # 2026-11-09: the A2 filter machines' pass (dnfw.engines.analog2.filters)
        from ..engines.analog2.filters import program as a2f_program
        code = obj["a2f"]
        assert a2f_program.STATE == A2F_STATE_DM and A2F_STATE_DM + 0x800 <= STATE_DM
        if A2F_L2_SPAN - len(code) < 64:
            raise DspError(f"a2f.asm ({len(code)} bytes) leaves fewer than 64 bytes of its L2 span")
        out.append(("a2f.asm (wr_a2f), in L2", A2F_L2_LOAD, code + bytes(A2F_L2_SPAN - len(code))))
    if ins_post._beat_built():                   # 2026-11-09: DRONE's BEAT side blocks (dnfw.engines.drone.drone)
        assert A2F_L2_LOAD + A2F_L2_SPAN <= ins_post.SIDE_L2 and ins_post.SIDE_L2 + ins_post.SIDE_BYTES <= POOL_C_LO
        out.append(("DRONE's BEAT side blocks: 16 slots x 36 words (zeros)", ins_post.SIDE_L2,
                    bytes(ins_post.SIDE_BYTES)))
    if ("park" in obj) != _switches.on("DN2_PARK"):
        raise DspError("DN2_PARK is not what the DSP code was generated with")
    if "park" in obj:                            # upstream v1.12 (audit F48, trial AB): park.asm's code, then its state (zeros)
        code = obj["park"]
        if PARK_ROOM - len(code) < L2_TAIL:
            raise DspError(f"park.asm ({len(code)} bytes) leaves fewer than {L2_TAIL} bytes of its L2 room")
        assert PARK_L2_LOAD + len(code) + L2_TAIL <= PARK_STATE_L2 and PARK_STATE_L2 + PARK_STATE_BYTES <= PERC2B_L2_LOAD
        out.append(("park.asm (wr_park), in L2 (upstream v1.12, audit F48)", PARK_L2_LOAD, code + bytes(L2_TAIL)))
        out.append(("park.asm's state, in L2 (zeros; upstream v1.12, audit F48)", PARK_STATE_L2, bytes(PARK_STATE_BYTES)))
    out += _ldprobe_l2_spans(obj)               # (2.0 on-demand probe, before FILTER 2's: those stay last)
    if (vc := _chain()) is not None:
        out += vc.l2_spans(obj["voicechain"])
    out += f2_l2_spans()                        # (2026-11-23: FILTER 2's code, below the floor)
    return out


def _ldprobe_l2_spans(obj) -> list[tuple[str, int, bytes]]:
    """2.0 on-demand probe (dnfw.waverider.ldprobe): the stub the routine is written over, the NOP sled, the gate"""
    from . import ldprobe, loader
    assert not (ldprobe.ENABLED and loader.ENABLED) and (ldprobe.ENABLED or loader.ENABLED) == _LDPROBE
    if loader.ENABLED:                          # 2.0 loader, stage 2 M1: its boot part (wr_ld and its L1 part ship in the tables)
        assert PERC_L2_LOAD + PERC_L2_SPAN + CHAIN_ROOM + STEREO_ROOM == loader.LDR_DM and loader.LDR_DM + loader.LDR_SPAN == 0x200EA000
        img = loader.boot_image(obj["ldrb"])
        if loader.LDR_SPAN - len(img) < 0:
            raise DspError(f"ldrb.asm ({len(img)} bytes) does not fit its L2 span")
        from . import lou
        return [("ldrb.asm (wr_ldrb: the 2.0 loader's boot part; wr_ld copied after it at run time), in L2", loader.LDR_DM,
                 img + bytes(loader.LDR_SPAN - len(img))),
                # load on use (dnfw.waverider.lou): ldr2 (wr_ld copies it there at ready), then the pool's block A (zeros)
                ("load on use: ldr2 and the pool's block A (zeros; wr_ld fills them), in L2", lou.POOL_A[0],
                 bytes(lou.POOL_A[1] - lou.POOL_A[0]))]
    if not ldprobe.ENABLED:
        return []
    assert PERC_L2_LOAD + PERC_L2_SPAN == ldprobe.L2_DEST and ldprobe.LDB_DM + ldprobe.LDB_SPAN == 0x200EA000
    code = obj["ldboot"]
    if ldprobe.LDB_SPAN - len(code) < 80:
        raise DspError(f"ldboot.asm ({len(code)} bytes) leaves fewer than 80 bytes of its L2 span")
    return [("the load probe's L2 stub and sled (ldprobe)", ldprobe.L2_DEST, ldprobe.dest_image()),
            ("ldboot.asm (wr_ldb: the load probe's gate), in L2", ldprobe.LDB_DM,
             code + bytes(ldprobe.LDB_SPAN - len(code)))]


def _a2_tables_read() -> bool:
    """ANALOG 2 or JUNO built: their filters read the A2 mix tables (analog2.tables_at)"""
    from ..mnm import machines as _mm
    return "ANALOG2" in _mm.NAMES or "JUNO" in _mm.NAMES      # 2026-11-12: JUNO's ladder reads them too


def _mnm_scratch() -> bytes:
    """the Monomachine L2 scratch: zeros. (2026-11-09..2026-11-21 it also carried ANALOG2's filter mix tables at
    analog2.TABLES_OFF; since 2026-11-21, DSP room, ANALOG 2 and JUNO read the A2 filter pass's own L1 copy,
    analog2.tables_at, the same floats: -436 B of section 7)"""
    if _a2_tables_read():
        from ..engines.analog2 import analog2 as A2
        from ..engines.analog2.filters import program as a2f_program
        words = A2.table_words()
        at = A2.tables_at() - a2f_program.STATE
        assert a2f_program.state_bytes()[at:at + 4 * len(words)] == struct.pack(f"<{len(words)}f", *words)
    out = bytearray(MNM_SCRATCH_BYTES)
    if (vc := _chain()) is not None:
        at, lanes = vc.LANES - MNM_SCRATCH_L2, vc.lanes_bytes()
        out[at:at + len(lanes)] = lanes
    return bytes(out)


def _check_l2(stock: bytes, span_list) -> None:
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        low = what.startswith(L2_LOW_SPANS) and L2_LOW[0] <= lo and hi <= L2_LOW[1]   # (FILTER 2's code, the User)
        if (lo < L2_IMAGE_END + 0x10000 and not low) or hi > L2_NOCACHE - 0x10000:
            raise DspError(f"{what} at {lo:#x}..{hi:#x} is outside {L2_IMAGE_END + 0x10000:#x}.."
                           f"{L2_NOCACHE - 0x10000:#x} (64 KB clear of the stock image and the "
                           "non-cacheable window)")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} overlaps the stock block at {b.target:#x}")
    for b in blocks:
        if 0x20000000 <= b.target < 0x20100000 and b.target + b.count > L2_IMAGE_END:
            raise DspError(f"the stock block at {b.target:#x} ends past L2_IMAGE_END")
    # 2026-11-12 (perc-layout): and ours clear of each other (PERC's three code spans sit between others' spans)
    ours = sorted((at, at + len(payload), what) for what, at, payload in span_list)
    for (_l0, h0, w0), (l1, _h1, w1) in zip(ours, ours[1:]):
        if l1 < h0:
            raise DspError(f"{w0} and {w1} overlap")


def _gran_tables() -> bytes:
    from ..grain import live as gran_live
    return gran_live.tables_bytes()[0]


def _check_ddr(stock: bytes, span_list) -> None:
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        if lo < DDR_FLOOR or hi > 0x88000000:
            raise DspError(f"{what} at {lo:#x} is outside {DDR_FLOOR:#x}..0x88000000")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} overlaps the stock block at {b.target:#x}")
    ordered = sorted((at, at + len(p), w) for w, at, p in span_list)
    for (a0, a1, w0), (b0, b1, w1) in zip(ordered, ordered[1:]):
        if b0 < a1:
            raise DspError(f"{w0} and {w1} overlap")


def placements() -> list[dict]:
    out = [{"what": what, "load_address": f"{at:#010x}", "dm_byte": f"{at - LOAD_ALIAS:#08x}",
            "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
           for what, at, payload in spans() + l1b2_spans() + ddr_spans() + l2_spans()]
    if _stockfx.ENABLED:                          # (none while the move is off: stock's block stays in DDR)
        out.append({"what": "the stock delay's control words and chorus's state in L2 (the stock stream's initial "
                            f"words at {FX_DDR:#x}; opt-stock)", "load_address": f"{FX_DM:#010x}", "bytes": FX_BYTES})
    obj = objects()
    out += [{"what": f"patch: entry JUMP {COUNT_SW:#x} (the block counter, then PERC) + NOP at sw 0x1c9448",
             "load_address": f"{sw_to_load(ENTRY_SW):#010x}",
             "bytes": len(obj["entry_jump"]) + len(NOP16),
             "stock": ENTRY_STOCK.hex(), "new": (obj["entry_jump"] + NOP16).hex()},
            {"what": f"patch: the machine lookup's base at sw {LOOKUP_SITE_SW:#x}, I5 = 0x25d748 -> "
                     f"{LOOKUP16_DM:#x} ({MACHINE_TYPES} types)",
             "load_address": f"{sw_to_load(LOOKUP_SITE_SW):#010x}", "bytes": 6,
             "stock": sharc_object.load_bytes(LOOKUP_SITE_STOCK).hex(), "new": obj["lookup_ptr"].hex()},
            {"what": f"patch: the idle loop's back edge at sw {IDLE_SITE_SW:#x} -> JUMP {IDLE_SW:#x}",
             "load_address": f"{l2_sw_to_load(IDLE_SITE_SW):#010x}", "bytes": len(obj["idle_jump"]),
             "stock": IDLE_SITE_STOCK.hex(), "new": obj["idle_jump"].hex()},
            {"what": f"patch: the driver's call of 0x1c9d3f at sw {PVMIX_SITE_SW:#x} -> JUMP {PVMIX_SW:#x} "
                     "(the recorder's preview, then the same call)",
             "load_address": f"{sw_to_load(PVMIX_SITE_SW):#010x}", "bytes": len(PVMIX_SITE_STOCK),
             "stock": PVMIX_SITE_STOCK.hex(), "new": (obj["pvmix_jump"] + PVMIX_SITE_STOCK[6:]).hex()},
            {"what": f"patch: the FX bus's CJUMP to the stock reverb at sw {REVERB_SITE_SW:#x} -> target {reverb_target():#x} "
                     "(FDN8, which JUMPs on to the stock reverb when TYPE asks for it)",
             "load_address": f"{sw_to_load(REVERB_SITE_SW):#010x}", "bytes": len(REVERB_SITE_STOCK),
             "stock": REVERB_SITE_STOCK.hex(), "new": reverb_cjump().hex()},
            {"what": f"patch: the master's CJUMP of the stock compressor at sw {COMP_SITE_SW:#x} -> target {CMP3_SW:#x} "
                     "(CMP3's host, which JUMPs on to the stock compressor while CMP3's unit is not LIVE)",
             "load_address": f"{sw_to_load(COMP_SITE_SW):#010x}", "bytes": len(COMP_SITE_STOCK),
             "stock": COMP_SITE_STOCK.hex(), "new": comp_cjump().hex()},
            {"what": f"patch: the FX bus's call of the stock delay at sw {DELAY_SITE_SW:#x} -> target {XDLY_SW:#x} "
                     "(XDLY, which JUMPs on to the stock delay when TYPE asks for it)",
             "load_address": f"{sw_to_load(DELAY_SITE_SW):#010x}", "bytes": len(DELAY_SITE_STOCK),
             "stock": DELAY_SITE_STOCK.hex(), "new": delay_call().hex()},
            {"what": f"patch: the FX bus's call of the stock chorus at sw {CHORUS_SITE_SW:#x} -> target {JSEND_SW:#x} "
                     "(the chorus send's JUNO, which JUMPs on to the stock chorus when TYPE asks for it)",
             "load_address": f"{sw_to_load(CHORUS_SITE_SW):#010x}", "bytes": len(CHORUS_SITE_STOCK),
             "stock": CHORUS_SITE_STOCK.hex(), "new": chorus_call().hex()},
            {"what": f"patch: the engine's call of the FX sends at sw {SENDS_SITE_SW:#x} -> target {POST_SW:#x} "
                     "(the post inserts, which JUMP on to the sends)",
             "load_address": f"{sw_to_load(SENDS_SITE_SW):#010x}", "bytes": len(SENDS_SITE_STOCK),
             "stock": SENDS_SITE_STOCK.hex(), "new": sends_cjump().hex()},
            {"what": f"patch: the routing after its per-track loop at sw {ROUTE_SITE_SW:#x} -> JUMP {INSBUS_SW:#x} "
                     f"(wr_inbus, which does the instruction it replaced and JUMPs back to {ROUTE_RESUME_SW:#x})",
             "load_address": f"{sw_to_load(ROUTE_SITE_SW):#010x}", "bytes": len(ROUTE_SITE_STOCK),
             "stock": ROUTE_SITE_STOCK.hex(), "new": obj["insbus_jump"].hex()}]
    if "ampsw" in obj:
        out += [{"what": f"patch: the chain before its AMP loop at sw {AMPSW_A_SW:#x} -> JUMP wr_asw_a + NOP "
                         "(AMP ON/OFF's hook A, which does the two instructions it replaced)",
                 "load_address": f"{sw_to_load(AMPSW_A_SW):#010x}", "bytes": len(AMPSW_A_STOCK),
                 "stock": AMPSW_A_STOCK.hex(), "new": (obj["ampsw_a_jump"] + NOP16).hex()},
                {"what": f"patch: the chain after VOL's loop at sw {AMPSW_B_SW:#x} -> JUMP {_ampsw.ENTRY_B_SW:#x} "
                         "(AMP ON/OFF's hook B, which does the instruction it replaced)",
                 "load_address": f"{sw_to_load(AMPSW_B_SW):#010x}", "bytes": len(AMPSW_B_STOCK),
                 "stock": AMPSW_B_STOCK.hex(), "new": obj["ampsw_b_jump"].hex()}]
    out += [{"what": f"patch: the chain's call of stock's {name} stage at sw {site:#x} -> target the swaps' entry "
                     "(inserts.asm wr_in_byp: the stage left out for a slot whose track has that swap, else JUMP on to it)",
             "load_address": f"{sw_to_load(site):#010x}", "bytes": len(old_), "stock": old_.hex(), "new": new.hex()}
            for site, name, old_, new in byp_patches()]
    out += [{"what": f"patch: the stock FX state {FX_DDR:#x} -> L2 {FX_DM:#x}, the instruction at sw {sw:#x}",
             "load_address": f"{at:#010x}", "bytes": len(old), "stock": old.hex(), "new": new.hex()}
            for sw, at, old, new in fx_patches()]
    return out


def _check_free(stock: bytes, span_list) -> None:
    blocks = [b for b in bootstream.walk(stock).blocks if b.count]
    for what, at, payload in span_list:
        lo, hi = at, at + len(payload)
        if not (dm_to_load(REGION[0]) <= lo and hi <= dm_to_load(REGION[1])):
            raise DspError(f"{what} at {lo:#x} leaves the block-1 region {REGION}")
        for b in blocks:
            if b.target < hi and lo < b.target + b.count:
                raise DspError(f"{what} at {lo:#x}+{len(payload):#x} overlaps the stock "
                               f"block at {b.target:#x}+{b.count:#x}")
    if not (STOCK_BLOCK1_END <= REGION[0] and REGION[1] <= DM_CACHE_16K - REGION_CACHE_GAP):
        raise DspError(f"the region {REGION} is not between block 1's last stock byte and 4 KB under the DM cache")
    ordered = sorted((at, at + len(p), w) for w, at, p in span_list)
    for (a0, a1, w0), (b0, b1, w1) in zip(ordered, ordered[1:]):
        if b0 < a1:
            raise DspError(f"{w0} and {w1} overlap")


IDLE_STATE_BYTES = 0x40                      # idle: saves, LAST, total, passes, BEFORE, AFTER; count: blocks, saves, MARK; MARK0


def idle_spans() -> list[tuple[str, int, bytes]]:
    """The idle stub's own blocks: its zeroed state, and its code padded to table 0."""
    code = objects()["idle_load"]
    end = COUNT_DM                           # block_count.asm follows (W5: tables are in DDR)
    if end - IDLE_DM - len(code) < 64:
        raise DspError("idle_load.asm leaves fewer than 64 bytes of NOP padding")
    return [("idle_load state (zeros)", dm_to_load(IDLE_STATE_DM), bytes(IDLE_STATE_BYTES)),
            ("idle_load.asm (wr_idle)", dm_to_load(IDLE_DM), code + bytes(end - IDLE_DM - len(code)))]


def _check_stock(stock: bytes) -> None:
    digest = hashlib.sha256(stock).hexdigest()
    if digest != STOCK_SHA256:
        raise DspError(f"section 7 sha256 {digest[:12]}... is not stock DN2 1.11's "
                       f"({STOCK_SHA256[:12]}...)")


def _check_idle_site(stock: bytes, obj: dict) -> None:
    if len(obj["idle_jump"]) != len(IDLE_SITE_STOCK):
        raise DspError(f"the idle JUMP is {len(obj['idle_jump'])} bytes, not {len(IDLE_SITE_STOCK)}")
    if bootstream.read_span(stock, l2_sw_to_load(IDLE_SITE_SW), len(IDLE_SITE_STOCK)) != IDLE_SITE_STOCK:
        raise DspError("sw 0xb88abb is not the stock idle loop's `jump (pc,-0x10)`")


# A run of zeros this long or longer inside a payload goes into the stream as a fill
# block (16 bytes, no payload) instead of as bytes. The stock stream does exactly this
# into the same L1 block (e.g. 36 bytes at 0x2dd328): the memory after boot is the
# same, byte for byte, and the stream is shorter -- the DSP upload budget is the
# stream's length (2026-10-14).
FILL_MIN = 64


def _blocks(at: int, payload: bytes) -> bytes:
    """`payload` at load address `at`, as payload blocks with every 4-aligned run of
    at least FILL_MIN zero bytes as a fill block."""
    out, i, n, start = [], 0, len(payload), 0
    while i < n:
        if i % 4 == 0 and payload[i] == 0:
            j = i
            while j < n and payload[j] == 0:
                j += 1
            k = i + ((j - i) // 4) * 4           # whole words only
            if k - i >= FILL_MIN:
                if start < i:
                    out.append(bootstream.block(at + start, payload[start:i]))
                out.append(bootstream.block(at + i, flags=bootstream.FLAG_FILL, count=k - i))
                start = i = k
                continue
            i = max(j, i + 1)
        else:
            i += 1
    if start < n:
        out.append(bootstream.block(at + start, payload[start:]))
    return b"".join(out)


def merge_spans(spans: list[tuple[str, int, bytes]]) -> list[tuple[str, int, bytes]]:
    """SPANS (what, load address, payload) in address order, each run of spans that touch (one starts where the
    previous ends) joined into one span, so `_blocks` sees the whole run: one 16 B header per run instead of per span,
    and a zero run that crosses a span boundary becomes one fill block. The loaded image is the same byte for byte
    (2026-12-06, room: 59 spans -> 23 runs). Spans that overlap are refused: the order of their blocks would matter."""
    out: list[tuple[str, int, bytes]] = []
    for what, at, payload in sorted(spans, key=lambda s: s[1]):
        if out:
            pwhat, pat, ppay = out[-1]
            pend = pat + len(ppay)
            if at < pend:
                raise DspError(f"{what} ({at:#x}) overlaps {pwhat} (ends {pend:#x})")
            if at == pend:
                out[-1] = (pwhat, pat, ppay + payload)
                continue
        out.append((what, at, payload))
    return out


# 2026-11-10 (shrink): stock's stream loads one 67,652 B table (int16, WaveTone's) twice, at L2
# TWIN_A and TWIN_B, byte for byte the same; both are read, neither is written (docs/design/dsp-load/dsp-room.md).
# The build loads A only and zero-fills B; entry_mark.asm copies A over B the first time the
# handler calls the per-block routine (TWIN_FLAG_DM == 0 as the state block loads), before any
# read: engine init, which runs earlier, touches neither (measured in the runner).
TWIN_A, TWIN_B, TWIN_BYTES = 0x2001E888, 0x200779F8, 67652
TWIN_FLAG_DM, TWIN_MAGIC = 0x2DE140, 0x54574E31                # entry_mark.asm's TWIN word, "TWN1"


def drop_twin(stream: bytes) -> bytes:
    """STREAM with the block at TWIN_B (the same bytes as TWIN_A's) turned into a fill block."""
    w = bootstream.walk(stream)
    a = [b for b in w.blocks if b.has_payload and b.target == TWIN_A and b.count == TWIN_BYTES]
    b = [x for x in w.blocks if x.has_payload and x.target == TWIN_B and x.count == TWIN_BYTES]
    if len(a) != 1 or len(b) != 1:
        raise DspError("the twin tables are not one block each at 0x2001e888 and 0x200779f8")
    pa = stream[a[0].payload_at:a[0].payload_at + TWIN_BYTES]
    pb = stream[b[0].payload_at:b[0].payload_at + TWIN_BYTES]
    if pa != pb:
        raise DspError("the twin tables differ: B cannot be copied from A")
    hb = b[0].offset                                             # its header
    fill = bootstream.block(TWIN_B, flags=bootstream.FLAG_FILL, count=TWIN_BYTES)
    return stream[:hb] + fill + stream[b[0].payload_at + TWIN_BYTES:]


def _finish(out: bytearray) -> bytes:
    result = bytes(out)
    walked = bootstream.walk(result)
    if not walked.complete or walked.stopped_at != len(result):
        raise DspError(f"the result does not walk as a boot stream ({walked.reason})")
    return result


# 2026-11-12 (the memory arbiter, after PERC's tan was given L1 0x2e4080 inside the bus FDN8 stores, inserts.bus.FD_L1,
# a run-time area no span showed: spans() pads each block to the next, so its zeros hid the stores): every area of ours
# the DSP touches, loaded or not, at its real extent. section7() refuses two that overlap; a sub-area (a named part of
# a container, e.g. the Monomachine L2 scratch's words) must lie inside its container and clear of its siblings.
def regions() -> list[tuple[str, int, int, str]]:
    """(what, lo, hi, container: "" for a top-level area) of every L1 / L2 / DDR area of ours, byte addresses"""
    from ..inserts import bus as ins_bus, design as ins_d
    from ..engines.plaits import plk
    from ..perc import machines as PM, program as PP
    from ..sampler import machines as SM, program as SP
    mdc = _md_core()
    out: list[tuple[str, int, int, str]] = []

    def area(what, lo, n, container=""):
        out.append((what, lo, lo + n, container))
    # L1: the loaded blocks (a code object with the 64 B of NOPs its jumps may run into), then the run-time areas
    for what, at, payload in _raw_spans():
        area(what, at, len(payload) + (64 if "asm" in what else 0))
    for what, at, payload in l1b2_spans():           # 2026-11-20 (ghost audit): L1 block 2's P-I lines were left out
        area(what, at - LOAD_ALIAS, len(payload))
    # (2026-12-18) in lou.L1_POOL: not the base's (dspmem leaves the lamp pool out), here so nothing else is laid on it
    area("MACHINEDRUM's P-I delay lines, 16 slots x 6 KB: its lamp's area (loader.md_areas)", MD_DELAY_L1,
         MD_DELAY_L1_END - MD_DELAY_L1)
    area("ANALOG 2's PARA chords (engines.analog2.para AREA, dsp.PARA_DM; the claim runs to 0x2E1000)", PARA_DM,
         PARA_BYTES)
    area("the cue output's words (sampler.machines.CUEOUT_DM, after PARA's in its claim; 2026-12-21)", SM.CUEOUT_DM,
         4 * len(SM.CUEOUT_WORDS))
    area("VO-6's pulse rings, 64 words a slot (md.core.ring_base; 2026-12-18)", VO6_RING_DM, VO6_RING_BYTES)
    area("SLICE / GRID relatch words (sampler.program.RELATCH)", SP.RELATCH, 16 * 16)
    # 2026-12-24: its first 132 B are the stereo sample reader's, in a build that has it. The rest is free, still counted: the ColdFire's
    # memory meter has this sum built in (cpage, dspmem.figures), so it goes when that code is next generated
    assert _smp_stereo.KEPT_L1 == 0x31BC30 and _smp_stereo.KEPT_BYTES <= 452
    area("the stereo sample reader's kept side (sampler.stereo KEPT_L1); free: upstream v1.08's fast PCM reader's scratch", 0x31BC30, 452)
    if "SMP_LINE_DM" in globals():
        area("the sample reader's taps line (SMP_LINE_DM - 8)", SMP_LINE_DM - 8, 0x2E0100 - (SMP_LINE_DM - 8))
    area("the bus FDN8 instances' stores (inserts.bus.FD_L1)", ins_bus.FD_L1, ins_d.FDN8_INSTANCES * ins_bus.FD_L1_BYTES)
    # (2026-12-14: the sample reader's block path, sampler.fastread, uses it below the wave bank's cursor, transient, as the voices do)
    from ..engines.analog2.filters import program as _A2F
    from ..inserts import program as ins_p
    from . import loader as _LD
    area("the inserts' block, PRE_TAB and the fresh pass's copy, in L1 block 2 (inserts.program LBUF, PRE_TAB, XBUF)", ins_p.LBUF,
         ins_p.XBUF + 4 * 32 - ins_p.LBUF)
    area("the genies' library, DDR's code window (loader.POOL_DM)", _LD.POOL_DM, _LD.POOL_BYTES)
    area("the A2 filters' two return words, the last of their claim (analog2.filters.program SLOT_RET, HALF_RET)", _A2F.SLOT_RET, 8)
    area("the Monomachine render scratch", MNM_RENDER_DM, MNM_RENDER_BYTES)
    from ..inserts import post as ins_post        # opt-inserts: its IN, transient in the post pass (the arbiter's 512 B)
    if ins_post.LINE:
        area("the post pass's taps line (inserts.post.LINE, transient)", ins_post.LINE, 4 * ins_post.LINE_WORDS,
             "the Monomachine render scratch")
    area("the bus pass's unit scratch (inserts.bus.UNIT_L1, transient)", ins_bus.UNIT_L1,
         ins_bus.UNIT_L1_END - ins_bus.UNIT_L1, "the Monomachine render scratch")
    area("the bus pass's own words and the send FX set aside (inserts.bus.WORDS_L1, transient)", ins_bus.WORDS_L1,
         ins_bus.WORDS_L1_END - ins_bus.WORDS_L1, "the Monomachine render scratch")
    from ..perc import pairs as PAIRS                # 2026-11-12: SIMD voice pairs' words (the arbiter's F4)
    area("SIMD voice pairs' words and snapshots (perc.pairs, F4)", PAIRS.WORDS_OFF, PAIRS.BYTES)
    # L2: the loaded code and state, then the run-time areas
    for what, at, payload in l2_spans():
        area(what, at, len(payload))
    # (2026-12-18) the lamp pool's, not the base's (dspmem leaves it out), here so nothing else is laid on it
    area("the lamp pool's block D: PARA's shadows and FDN8's diffusers, their lamps' areas", POOL_D[0], POOL_D[1] - POOL_D[0])
    area("PI-RS's strike table, copied from the decoded tables (md.core.tables_in_l2)", PIRS_TAB_L2, PIRS_TAB_BYTES)
    area("the P-I modes' curve table, copied the same way", PI_CURVE_L2, PI_CURVE_BYTES)
    area("VO-6's pulse table as integers, copied the same way (md.core.fixed_in_l2)", VO6_BLIT_L2, VO6_BLIT_BYTES)
    if _stockfx.ENABLED:                         # (fx_spans(stock): built in section7 from stock's initial words)
        area("the stock delay's control words and chorus's state (opt-stock, dnfw.waverider.stockfx)", FX_DM, FX_BYTES)
    area("the bus inserts' XDLY stores (inserts.bus HEAD_END..END)", ins_bus.HEAD_END, ins_bus.END - ins_bus.HEAD_END)
    scr = "Monomachine scratch and the voice order, in L2 (zeros; v0.32)"
    scr = next((w for w, _a, _p in l2_spans() if w.startswith("Monomachine scratch")), scr)
    mnm = MNM_SCRATCH_L2
    words = [("the budget sums (CUM_OFF)", getattr(PP, "CUM_OFF", None), 64), ("the keys", PP.MNM_KEYS_OFF, 64),
             ("the costs", PP.MNM_COSTS_OFF, 64), ("the voice order", PP.ORDER_OFF, 0x50),
             ("the rests", PP.RESTS_OFF, 64), ("the strikes", PP.STRIKES_OFF, 64), ("the bounds", PP.BOUNDS_OFF, 64),
             ("the slot counter", PP.SLOT_N, 4),
             ("the guard's LASTS, AT and RUN (perc.guard, LASTS_OFF)", getattr(PP, "LASTS_OFF", None), 0xC0),
             ("upstream v0.99's guard keys, peaks and the key now (GKEYS_OFF..GKEY_NOW_OFF)",
              getattr(PP, "GKEYS_OFF", None), getattr(PP, "GKEY_NOW_OFF", 0) + 4 - getattr(PP, "GKEYS_OFF", 0)),
             ("upstream v1.06's record of each slot's own cost (GRECS_OFF, under GKEYS)", getattr(PP, "GRECS_OFF", None), 64),
             ("the velocities (VEL_OFF)", getattr(PP, "VEL_OFF", None), 64),
             ("DRUM's hat chokes, a word a track (CHOKE_OFF)", getattr(PP, "CHOKE_OFF", None), 64),
             ("the frame guard's last header and counters (perc.fresh)", _fresh().FRESH_OFF, _fresh().FRESH_BYTES),
             ("PERC's block clock (CLOCK_OFF, DRUM's choke)", getattr(PP, "CLOCK_OFF", None), 4),
             ("each slot's machine type last block (TYPES_OFF, perc.program.type_moved)", getattr(PP, "TYPES_OFF", None),
              64),
             ("the post inserts' aux and gate words (inserts.design.POST_AUX_L2)", _ins().POST_AUX_L2 - MNM_SCRATCH_L2,
              _ins().POST_AUX_END - _ins().POST_AUX_L2)]
    from ..fdn8 import program as FDP              # 2026-11-20 (ghost audit): lever 5's diffusers, PERSISTENT delay state
    words.append(("the FDN8 diffusers of the send and of bus 0 (fdn8.program DIFF_SEND_L2, DIFF_BUS0_L2)",
                  FDP.DIFF_SEND_L2 - MNM_SCRATCH_L2, FDP.DIFF_BUS0_L2 + 4 * FDP.DIFF_WORDS - FDP.DIFF_SEND_L2))
    for what, off, n in words:
        if off is not None:
            area(what, mnm + off, n, scr)
    if (vc := _chain()) is not None:
        area("the voice chain's lanes (dnfw.voicechain.live LANES)", vc.LANES, len(vc.lanes_bytes()), scr)
    from ..rift import walk as _RW                 # 2.0 (the rift lamps): L1 block 0, allotted by the core agent 2026-12-15
    area("the RIFT walk's words (rift.walk: index, slot, return, FRESH, COST, LASTTYPE, STRIKES, STOLEN)", _RW.WORDS,
         _RW.END - _RW.WORDS)
    area("AMP ON/OFF's words, its scratch buffer and the kept pointers (ampsw, L1; zeros in the region's padding)",
         AMPSW_DATA_DM, AMPSW_DATA_END - AMPSW_DATA_DM)
    # DDR: the loaded spans (the pool's header lies inside the pool: its sub-area), then the run-time areas
    pool = "the sample pool"
    from . import ldtables, lou as _LOU          # (the tables' room, dnfw.waverider.ldtables; their room itself is stock's)
    area("the copy of stock's WAVETONE and SWARMER tables stock's lookup reads while their room is lent (lou.TAB_LOOK)",
         _LOU.TAB_LOOK, _LOU.TAB_LINES[1] - _LOU.TAB_LINES[0])
    area("the record of their unit: the words brought back, its patches (lou.TAB_REC)", _LOU.TAB_REC,
         ldtables.record_head()[-1][0] + 4)
    # (2026-12-21) the nine words of stock's lookup (L1 block 3, stock's code) the unit rewrites when the room is lent and
    # returned; kept_lines (ldrl1.asm) reads the first one: each word an area, the code around them stays stock's
    for k, (at, _mask, _value) in enumerate(ldtables.patches()):
        area(f"stock's table lookup, word {k} of the nine the tables' unit rewrites (ldtables.LOOKUP, patches)", at, 4)
    for what, at, payload in ddr_spans():
        area(what, at, len(payload), pool if SMP_POOL_DDR <= at < SMP_POOL_DDR + SM.POOL_BYTES else "")
    area("the link's shipped tables (perc.machines.shipped_tail)", MD_TABLES_DDR + mdc.TABLE_LAYOUT["_end"][0],
         len(PM.shipped_tail()))
    if _dpro_on():
        from ..mnm import core as MNC
        area("DDRW's and DENS's Digibank stand-in", MD_TABLES_DDR + mdc.TABLE_LAYOUT["mnm"][0] + MNC.DIGI_OFF,
             4 * MNC.DIGI_WORDS)
    area("PLAITS' big buffers (plk.BIG_DDR)", plk.BIG_DDR, 16 * plk.BIG_STRIDE)
    area("the bus FDN8 instances' rings", ins_d.FDN8_RING_DDR, ins_d.FDN8_INSTANCES * ins_d.FDN8_RING_STRIDE)
    area("the bus XDLY instances' lines", ins_d.XDLY_LINES_DDR, ins_d.XDLY_INSTANCES * ins_d.XDLY_LINES_STRIDE)
    if "f2" in objects():                        # 2026-11-26 (FILTER 2 with Elektron's types): its DDR (dnfw.filter2.design)
        from ..filter2 import design as F2D
        # (2026-12-10: its comb rings, DDR_LO .. STOCK_DDR, are a loaded span of their own, _f2_rings)
        assert F2D.ring(14) + F2D.RING_BYTES <= F2D.STOCK_DDR and F2D.DDR_HI <= F2D.RING15     # (2026-12-25)
        area("FILTER 2's stock filter states, Legacy scratch and PAR input (filter2.design STOCK_DDR..DDR_HI)",
             F2D.STOCK_DDR, F2D.DDR_HI - F2D.STOCK_DDR)
    area(pool, SMP_POOL_DDR, SM.POOL_BYTES)
    area("PARA as one voice's chord rows (sampler.machines PV_TABLE, the link writes them)",
         SMP_POOL_DDR + SM.PV_TABLE, 4 * 16 * SM.PV_ROW_WORDS, pool)
    if "f2" in objects():                        # 2026-11-26: FILTER 2's slot words (filter2.design.slots_off)
        from ..filter2 import design as F2S
        area("FILTER 2's slot words, the link writes them (filter2.design.slots_off)", SMP_POOL_DDR + F2S.slots_off(),
             4 * F2S.SLOT_WORDS_ALL, pool)
    area("the inserts' second record area, the link writes it (inserts.design.AREA2_OFFSET; 2026-11-28)",
         SMP_POOL_DDR + ins_d.AREA2_OFFSET, 8 + 4 * ins_d.PACK_WORDS, pool)
    # 2026-11-20 (ghost audit): the pool's inner areas, so check_regions sees them
    for what, lo, hi in (("the recordings' area (sampler.machines REC_OFFSET .. LIB_AREA)", SM.REC_OFFSET, SM.LIB_AREA),
                         ("the lamps' library store (sampler.machines LIB_AREA, LIB_STORE; 2026-12-20)", SM.LIB_AREA,
                          SM.LIB_AREA + SM.LIB_STORE),
                         ("banks B..D's pages (sampler.machines BANK_AREA .. TABLE_AREA)", SM.BANK_AREA, SM.TABLE_AREA),
                         ("the shipped tables' area (TABLE_AREA .. TABLE_READY)", SM.TABLE_AREA, SM.TABLE_READY),
                         ("the tables' READY and sum, TPG, LV_WANT (TABLE_READY .. SLICE_AREA)", SM.TABLE_READY,
                          SM.SLICE_AREA),
                         ("the slice tables (SLICE_AREA, 128 x 768 B)", SM.SLICE_AREA, SM.PV_TABLE),
                         ("the RAM check's low area (PROBE_LO)", SM.PROBE_LO, SM.PROBE_LO + SM.PROBE_BYTES),
                         ("the RAM check's high area (PROBE_HI)", SM.PROBE_HI, SM.PROBE_HI + SM.PROBE_BYTES)):
        area(what, SMP_POOL_DDR + lo, hi - lo, pool)
    opt_l1, opt_l2 = stockopt_spans()           # 2026-12-25: DN2_STOCKOPT's own code
    for what, at, payload in opt_l1:
        area(what, at - LOAD_ALIAS, len(payload) + 64)
    for what, at, payload in opt_l2:
        area(what, at, len(payload) + L2_TAIL)
    return out


def stockopt_spans() -> tuple[list[tuple[str, int, bytes]], list[tuple[str, int, bytes]]]:
    """DN2_STOCKOPT's code spans (dnfw.waverider.stockopt) as (what, load address, bytes): L1's, L2's"""
    from . import stockopt as _stockopt
    opt = [(x.what, _stockopt.load_address(x.sw), x.code) for x in _stockopt.spans()]
    return [x for x in opt if x[1] >= LOAD_ALIAS], [x for x in opt if x[1] < LOAD_ALIAS]


def _fresh():
    from ..perc import fresh                   # 2026-11-26 (t9): the frame guard's words
    return fresh


def check_regions() -> None:
    """refuse two areas of ours that overlap (regions()), by real extent"""
    reg = regions()
    tops = sorted((lo, hi, w) for w, lo, hi, c in reg if not c)
    for (a0, a1, w0), (b0, b1, w1) in zip(tops, tops[1:]):
        if b0 < a1:
            raise DspError(f"{w0} ({a0:#x}..{a1:#x}) and {w1} ({b0:#x}..{b1:#x}) overlap")
    for cont in {c for *_r, c in reg if c}:
        box = [(lo, hi) for w, lo, hi, c in reg if w == cont and not c]
        if not box:
            raise DspError(f"{cont}: no such area for its sub-areas")
        kids = sorted((lo, hi, w) for w, lo, hi, c in reg if c == cont)
        for lo, hi, w in kids:
            if not (box[0][0] <= lo and hi <= box[0][1]):
                raise DspError(f"{w} ({lo:#x}..{hi:#x}) leaves {cont}")
        for (a0, a1, w0), (b0, b1, w1) in zip(kids, kids[1:]):
            if b0 < a1:
                raise DspError(f"{w0} ({a0:#x}..{a1:#x}) and {w1} ({b0:#x}..{b1:#x}) overlap in {cont}")


def section7_idle_only(stock: bytes) -> bytes:
    """Stock DN2 1.11's section 7 plus the idle-time stub and nothing else: the stock
    engine, measured. Refuses anything but stock."""
    _check_stock(stock)
    obj = objects()
    _check_idle_site(stock, obj)
    added = idle_spans()
    _check_free(stock, added)
    out = bytearray(bootstream.insert_before_final(
        stock, b"".join(bootstream.block(at, payload) for _, at, payload in added)))
    bootstream.write_span(out, l2_sw_to_load(IDLE_SITE_SW), obj["idle_jump"])
    return _finish(out)


def section7(stock: bytes) -> bytes:
    """DN2 1.11's section 7 -> the mod's. Refuses anything else."""
    digest = hashlib.sha256(stock).hexdigest()
    if digest != STOCK_SHA256:
        raise DspError(f"section 7 sha256 {digest[:12]}... is not stock DN2 1.11's "
                       f"({STOCK_SHA256[:12]}...)")
    obj = objects()
    entry = obj["entry_jump"] + NOP16
    if len(entry) != len(ENTRY_STOCK):
        raise DspError(f"the entry patch is {len(entry)} bytes, not {len(ENTRY_STOCK)}")
    if bootstream.read_span(stock, sw_to_load(ENTRY_SW), len(ENTRY_STOCK)) != ENTRY_STOCK:
        raise DspError("sw 0x1c9448 is not the stock `i5=dm(-0x18,i6); r10=dm(-0x22,i6)`")
    if len(obj["idle_jump"]) != len(IDLE_SITE_STOCK):
        raise DspError(f"the idle JUMP is {len(obj['idle_jump'])} bytes, not {len(IDLE_SITE_STOCK)}")
    if bootstream.read_span(stock, l2_sw_to_load(IDLE_SITE_SW), len(IDLE_SITE_STOCK)) != IDLE_SITE_STOCK:
        raise DspError("sw 0xb88abb is not the stock idle loop's `jump (pc,-0x10)`")
    if bootstream.read_span(stock, sw_to_load(CALL_SITE_SW), len(CALL_SITE_STOCK)) != CALL_SITE_STOCK:
        raise DspError("sw 0x1c9fb9 is not the stock `r4 = 0x268438`")
    if bootstream.read_span(stock, sw_to_load(PVMIX_SITE_SW), len(PVMIX_SITE_STOCK)) != PVMIX_SITE_STOCK:
        raise DspError("sw 0x1c9fd2 is not the stock `CJUMP 0x1c9d3f (DB)` and its two pushes")
    if len(obj["pvmix_jump"]) != 6:
        raise DspError("the preview's JUMP is not one 48-bit instruction")
    if bootstream.read_span(stock, sw_to_load(REVERB_SITE_SW), len(REVERB_SITE_STOCK)) != REVERB_SITE_STOCK:
        raise DspError("sw 0x1c1d11 is not the stock `CJUMP 0xb836bc (DB)`")
    if bootstream.read_span(stock, sw_to_load(COMP_SITE_SW), len(COMP_SITE_STOCK)) != COMP_SITE_STOCK:
        raise DspError("sw 0x1c215c is not the stock `CJUMP 0xb8541d (DB)`")
    if bootstream.read_span(stock, sw_to_load(DELAY_SITE_SW), len(DELAY_SITE_STOCK)) != DELAY_SITE_STOCK:
        raise DspError("sw 0x1c1c58 is not the stock `CALL 0xb8482c (DB)`")
    if bootstream.read_span(stock, sw_to_load(CHORUS_SITE_SW), len(CHORUS_SITE_STOCK)) != CHORUS_SITE_STOCK:
        raise DspError("sw 0x1c1be1 is not the stock `CALL 0xb84d5c (DB)`")
    for site, name, old_, _new in byp_patches():
        if bootstream.read_span(stock, sw_to_load(site), len(old_)) != old_:
            raise DspError(f"sw {site:#x} is not stock's `CJUMP` of its {name} stage")
    if bootstream.read_span(stock, sw_to_load(SENDS_SITE_SW), len(SENDS_SITE_STOCK)) != SENDS_SITE_STOCK:
        raise DspError("sw 0x1c3054 is not the stock `CJUMP 0x1c1738 (DB)`")
    if bootstream.read_span(stock, sw_to_load(ROUTE_SITE_SW), len(ROUTE_SITE_STOCK)) != ROUTE_SITE_STOCK:
        raise DspError("sw 0x1c1fef is not the stock `R2 = DM(0x257980)`")
    if len(obj["insbus_jump"]) != len(ROUTE_SITE_STOCK):
        raise DspError(f"the bus pass's JUMP is {len(obj['insbus_jump'])} bytes, not {len(ROUTE_SITE_STOCK)}")
    if len(obj["emark_jump"]) != len(CALL_SITE_STOCK):
        raise DspError(f"the entry-mark JUMP is {len(obj['emark_jump'])} bytes, not {len(CALL_SITE_STOCK)}")
    if "ampsw" in obj:
        if bootstream.read_span(stock, sw_to_load(AMPSW_A_SW), len(AMPSW_A_STOCK)) != AMPSW_A_STOCK:
            raise DspError("sw 0x1c99b4 is not the stock `R15 = DM(I6 - 33); I5 = DM(I6 - 24)`")
        if bootstream.read_span(stock, sw_to_load(AMPSW_B_SW), len(AMPSW_B_STOCK)) != AMPSW_B_STOCK:
            raise DspError("sw 0x1c9a3a is not the stock `R1 = 0x4f800000`")
        if len(obj["ampsw_a_jump"]) + len(NOP16) != len(AMPSW_A_STOCK) or len(obj["ampsw_b_jump"]) != len(AMPSW_B_STOCK):
            raise DspError("AMP ON/OFF's JUMPs are not one 48-bit instruction each")
    if bootstream.read_span(stock, sw_to_load(SLIP_SITE_SW), len(SLIP_SITE_STOCK)) != SLIP_SITE_STOCK:
        raise DspError("sw 0x1c9ff1 is not the stock audio task's `IF NOT SZ JUMP (PC, 0xa)`")
    if len(obj["slip_jump"]) != len(SLIP_SITE_STOCK):
        raise DspError(f"the page-slip JUMP is {len(obj['slip_jump'])} bytes, not {len(SLIP_SITE_STOCK)}")
    lookup = struct.unpack("<8I", bootstream.read_span(stock, dm_to_load(LOOKUP_DM), 32))
    if lookup != LOOKUP_STOCK:
        raise DspError(f"the machine lookup is {lookup}, not stock {LOOKUP_STOCK}")
    if bootstream.read_span(stock, sw_to_load(LOOKUP_SITE_SW), 6) != sharc_object.load_bytes(LOOKUP_SITE_STOCK):
        raise DspError("sw 0x1c2958 is not the stock `I5 = 0x25d748`")
    if len(obj["lookup_ptr"]) != 6:
        raise DspError("the lookup pointer patch is not one 48-bit instruction")
    opt_l1, opt_l2 = stockopt_spans()           # 2026-12-25: DN2_STOCKOPT's own code (none when set empty)
    added = spans() + opt_l1
    _check_free(stock, added)
    l1b2 = l1b2_spans()
    _check_l1b2(stock, l1b2)
    ddr = ddr_spans()
    _check_ddr(stock, ddr)
    l2 = l2_spans() + opt_l2
    _check_l2(stock, l2)
    ch = fx_spans(stock)
    _check_l2(stock, ch)
    for sw, at, old, _ in fx_patches():
        if bootstream.read_span(stock, at, len(old)) != old:
            raise DspError(f"sw {sw:#x} is not the stock instruction opt-stock re-points (dnfw.waverider.stockfx)")
    check_regions()

    out = bytearray(bootstream.insert_before_final(
        stock, b"".join(_blocks(at, payload) for _, at, payload in merge_spans(added + l1b2 + ddr + l2 + ch))))
    bootstream.write_span(out, sw_to_load(ENTRY_SW), entry)
    bootstream.write_span(out, sw_to_load(LOOKUP_SITE_SW), obj["lookup_ptr"])
    bootstream.write_span(out, l2_sw_to_load(IDLE_SITE_SW), obj["idle_jump"])
    bootstream.write_span(out, sw_to_load(CALL_SITE_SW), obj["emark_jump"])
    bootstream.write_span(out, sw_to_load(SLIP_SITE_SW), obj["slip_jump"])      # v1.06: audit F28
    bootstream.write_span(out, sw_to_load(PVMIX_SITE_SW), obj["pvmix_jump"])
    bootstream.write_span(out, sw_to_load(REVERB_SITE_SW), reverb_cjump())
    bootstream.write_span(out, sw_to_load(DELAY_SITE_SW), delay_call())
    bootstream.write_span(out, sw_to_load(SENDS_SITE_SW), sends_cjump())
    bootstream.write_span(out, sw_to_load(CHORUS_SITE_SW), chorus_call())
    bootstream.write_span(out, sw_to_load(ROUTE_SITE_SW), obj["insbus_jump"])
    if "ampsw" in obj:                           # 2026-11-20: AMP ON/OFF (dnfw.waverider.ampsw)
        bootstream.write_span(out, sw_to_load(AMPSW_A_SW), obj["ampsw_a_jump"] + NOP16)
        bootstream.write_span(out, sw_to_load(AMPSW_B_SW), obj["ampsw_b_jump"])
    if (vc := _chain()) is not None:             # its way in is wr_ping's last JUMP (scripts/gen_ping_asm.py)
        for sw, old, new in vc.patches():
            if bootstream.read_span(stock, sw_to_load(sw), len(old)) != old or len(new) != len(old):
                raise DspError(f"sw {sw:#x} is not the stock instruction the voice chain's JUMP takes the place of")
            bootstream.write_span(out, sw_to_load(sw), new)
    for site, _name, _old, new in byp_patches():  # 2026-11-29: the swaps replace stock's BR / OVER / SRR (fx-cost)
        bootstream.write_span(out, sw_to_load(site), new)
    for _, at, _, new in fx_patches():
        bootstream.write_span(out, at, new)
    from . import stockopt as _stockopt          # 2026-12-25: DN2_STOCKOPT's rewrites of the stock machines (none when set empty)
    _stockopt.apply(stock, out, _stockopt.patches())
    result = drop_twin(bytes(out))            # 2026-11-10: entry_mark.asm copies A over B
    walked = bootstream.walk(result)
    if not walked.complete or walked.stopped_at != len(result):
        raise DspError(f"the result does not walk as a boot stream ({walked.reason})")
    return result
