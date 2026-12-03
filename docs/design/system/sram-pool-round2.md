# On-chip SRAM, round 2: what the frame still reads from DDR, and where it could go (2026-12-02)

Stage 1 study for the User (no firmware change, no DN2, no build). Round 1 (`sram-pool.md` sections 7-7.7, built in
`csrc/include/sram_pool.h`) moved the matrix's route tables, `env_out` and the knob rows into on-chip SRAM and gave
**-10.95 % of the CPU** on the DN2 (Overbridge mode, `docs/guides/cpu-speed.md` section 2). This note finds the next
gains of the same kind, ranks them, and says what each needs.

Tags: **[M]** measured on the DN2 (the round-1 A/B profiles: build B = sram-p0 4863a85d, 208,643 PC samples over the
why-cpu and notes / play runs; A = main 2a222cde); **[M-emu]** measured in the emulator (counted accesses and modelled
cache lines, section 1); **[D]** read in the code or stock's disassembly; **[E]** estimate, with its basis;
**UNVERIFIED** a guess or a hardware fact not checked.

## 0. Short answer

- **The frame still touches ~606 DDR lines (9.7 KB) a frame** [M-emu, main b5c3c875, 16 notes playing], more than the
  8 KB data cache, so most are refilled every frame. Of these, ~290 are our data read by our code, ~156 are **stock's
  data read by our code** (110 of them stock's live LFO state, read only by our `lfo_fast`), ~150 are stock's code on
  stock's data, the rest is the interrupted task's stack.
- **One block is a third of what is left**: stock's live LFO state (`0x44640c18 + 120 v`, 1,920 B; 108-120 lines a frame
  in every scenario). In the emulator runs **no stock code read or wrote it**, only `lfo_fast` [M-emu, section 2.3]:
  it is ours in practice and could move. It needs ~1.3-1.9 KB of *persistent* SRAM.
- **Mode 6 (Overbridge) has almost no SRAM left**: persistent spare 40 B (+ three unused gaps of 256, 88 and 52 B, the
  256 B one unchecked on the unit), frame scratch 1,168 B (F's spare, orders 1-4 only). The big round-2 items need
  persistent room, so in mode 6 they wait on **P2** (stock's Overbridge ring 16 -> 8 buffers, 8,096 B; the User decides,
  after a read-only DN2 check). Modes 5 HS, 2 and unplugged have 17-23 KB (P1, cleared at each USB setup).
- **Without any new SRAM** three things still pay: pack the per-voice flags our loops read one byte of from big records
  (`pv_ch[s].live`, `sl_v[v].n`, the sound's type byte: ~27-41 lines a frame, **-0.4..-1.2 %**, low risk, every mode);
  the Overbridge slots 14-15 side buffer in the unused 256 B at `0x80000b00` (hotspots 1b, **-0.6..-0.8 %**, mode 6);
  the DSP reply as a flipped double buffer instead of the per-frame copy (`skl_rcopy`, **-0.8..-1.2 %**, every mode,
  DSP-link risk).
- **With P2** (mode 6) and P1 (other modes): stock's LFO state into SRAM (**-1.6..-3.3 %**), the matrix's remaining DDR
  rows (**-0.9..-2.0 %**), and the Overbridge receive copy by eDMA (hotspots 1a, **-2.5..-3.5 %**, mode 6, high risk).
- **Placing data to avoid cache-set conflicts does not pay today** (the notes frame is capacity-bound: a fully
  associative cache of the same size misses more) but will once the working set drops under 8 KB (section 4.2).

Price per DDR line removed, calibrated on round 1: **0.015-0.05 % of the CPU per line a frame** (section 1.3).

## 1. Method

### 1.1 Emulator traffic (scratch tool, removed after the study)

A Unicorn hook on every data access in DDR (`0x40000000..0x4fffffff`) and SRAM, with its pc, and on every executed
pc, during the sequencer tick and the audio interrupt (`0x40025e36` to its `rte`); outside them the hooks are off. The
set-ups are the existing harnesses':

- **isr** (`emu_cpu_ab.py`'s coupled ColdFire, `dsp=False`, stock's `ui1200M` snapshot with the build installed): state
  `notes` (a trig on every track, pattern 4 steps, PLAY) and `stopped`; 80 measured frames after 120 + the state's set-up.
- **mx** (`emu_insframe_ab.py`'s matrix worst case: 16 routes on every track, every LFO moving, ENV2 locks, trigs):
  smoother, MOD SETUP pass, `mod_eval`, `ins_period`; 60 frames.

Each access is put down to a function (the build's `c_text_symbols`, stock's names) and a data area (the build's
`layout` symbols, `struct mx_state`'s fields, stock ranges by 256 B), then fed to cache models: 16-byte lines, LRU,
copyback + write-allocate; **cold8** 8 KB 4-way cold at each frame (the UI ran in between: pessimistic), **warm8** the
same carried between frames (the UI's traffic ignored: optimistic), **fa8** 8 KB fully associative (warm8 - fa8 =
conflict misses), **warm16** a 16 KB check. The 8 KB / 4-way geometry is the repo's (`cpu-speed.md` section 1),
not re-checked in the manual (UNVERIFIED, as in `emu_mx_lines.py`). Per line it also keeps the bytes used and whether
each byte's first access in the frame was a write (frame scratch) or a read (state).

Builds: main b5c3c875 (`DN2wishes_v0.80.1_12-02_main_b5c3c875_TEST.syx`), and for the calibration A = main 2a222cde
and B = sram-p0 4863a85d (the two builds of the round-1 DN2 A/B). Runs on the farm's Linux bench (1 CPU each, nice 19,
capped at 4 GiB, peak 2.0 GiB, 20-40 s each).

### 1.2 DN2 profiles

The round-1 A/B's PC samples (`worktrees/sramab/ab/prof`), per instruction (the stacked pc is the next one: a stall of
instruction i shows at i+1, `hotspots.md`). B's hot routines keep their round-1 addresses on main (HotLayout); their
data addresses moved by 2 KiB.

### 1.3 Calibration on round 1

| | A (2a222cde) | B (sram-p0) | B - A |
|---|---:|---:|---:|
| DN2 busy, why-cpu, transport stopped [M] | 90.55 % | 79.60 % | **-10.95 %** = -18,250 cycles a frame (250 MHz, 1,500 frames/s: 166,667 cycles a frame) |
| emulator `stopped`: DDR lines a frame / cold8 / warm8 misses [M-emu] | 725 / 754 / 583 | 513 / 518 / 262 | -212 / -236 / -321 |
| emulator `notes` [M-emu] | 1,001 / 1,094 / 976 | 605 / 618 / 377 | -396 / -476 / -600 |
| instructions in the interrupt [M-emu] | 39,844 | 40,670 | +2 % |
| instruction-cache misses (cold8) [M-emu] | 1,074 | 1,074 | 0: the gain was all data |

- **Whole-frame price**: 18,250 cycles for 212-396 lines = **46-86 cycles a line (0.028-0.052 % of the CPU)**.
- **Direct price** (only the routine that lost the lines; DN2 per-function drop / emulator lines): `lfo_fast` -1.03 %
  for 72 lines = 24 cycles a line; `f2_prep` -0.70 % / 28 = 42; `mx_eval` -3.65 % / 115 (stopped) = 53.
- About a third of round 1's gain came from routines whose own lines did not change (`f2_frame` -0.66, `fn_4002a414`
  -0.39, `pack_group` -0.25, `audio_isr` -0.47 [M]): fewer lines evicted. Hence the range used below: **0.015 %
  (direct, low) to 0.05 % (with the relief round 1 showed, high) per line a frame**, each estimate also capped by the
  routine's DN2 share minus its instruction floor (CPI 1).
- The 11-21 line probe's 13 cycles a fill is a floor; round 1 paid ~2-6 x that (copyback pushes, DDR latency, refills of
  evicted neighbours).

## 2. What the frame still reads from DDR

### 2.1 By routine (main b5c3c875, `notes` [M-emu]; DN2 share from B [M])

Lines = distinct DDR lines a frame (cold). SRAM accesses cost no fill. "Instr" = emulator instructions a frame.

| routine | our data | stock data | warm8 | SRAM acc | instr | DN2 % stopped / all | where the lines are |
|---|---:|---:|---:|---:|---:|---|---|
| `lfo_fast` | 16 | **110.5** | 74 | 480 | 5,774 | 6.84 / 7.00 | stock LFO state 109 (659 accesses, 1,358 of its 1,920 B used), `mx_atab` 2, `mx_eow` 2; mx worst case 118 |
| `mx_eval` | 62.8 | 2.5 | 48 | 2,162 | 6,347 | 7.45 / 8.78 | `mx env[16][2]` 25, `mx_sp_val` 5, `mx sound[]` 4, `ins_cell` 3, `ins_moff` 3, track records (SPREAD byte) 2.5; `mx_atab` 2 (13 in the mx worst case); mx worst case 48.5 |
| `f2_prep` | 28 | 0 | 25 | 144 | 794 | 0.76 / 1.11 | `f2_tcell` 26 (each voice's track row, 28 B), `f2_par` 2; mx worst case 31 |
| `pv_final` | 21 | 1 | 14 | 0 | 177 | 0.52 / 1.24 | `pv_ch[s].live`: **16 lines for 16 bytes** (168 B stride); CPI on the DN2 11.7 |
| `smp_tdm` | 19.5 | 0 | 10.5 | 0 | 176* | 4.02 / 4.34 | `smp_lstate` 5.5, `smp_tdm_sent` 3, stack; on the DN2 mostly the uncached Overbridge reads (hotspots 1) |
| `pack_group` | 19.2 | 0 | 11 | 0 | 481 | 1.15 / 1.26 | `ins_tpg_w` 4, `ins_cell` 3.5, `ins_pkt`/`ins_pkt2` 4.4, stack 7 |
| `sl_smooth` | 19 | 13 | 12 | 17 | 393 | 0.75 / 0.84 | `sl_v[v].n`: **15 lines for 30 bytes** (518 B stride); each voice's sound type byte (13 lines, 1 byte each) |
| `mods_fast` | 16 | 0 | 14 | 1,408 | 6,446 | 6.12 / 6.08 | `mx_dmask[4][16]` 16 (4 in the stopped and mx states); the DN2 shows no wait in it [M] |
| `audio_isr` (stock) | 15.8 | 14.9 | 12 | 491 | 2,666 | 5.37 / 5.66 | its own stack frame (236 B) 15.8, stock words `0x4058f500..f800` 8 |
| `f2_frame` | 15.5 | 0 | 13 | 96 | 1,190 | 0.79 / 1.53 | `f2_pkt` 9.5, `f2_tbw` 2 |
| `ms_frame` | 7 | 3 | 9 | 36 | 716 | 0.79 / 0.97 | `ms_frames` area 5 |
| `rt_frame` | 6 | 4.8 | 10 | 0 | 217 | 0.40 / 0.56 | |
| `sm_fast` | 1 | 0 | 0 | 4,158 | 8,912 | 7.91 / 7.96 | nothing: all SRAM; its cost is instructions (CPI 1.5) |
| `wish_voice_copy` | 0 | 0 | 0 | 1,184 | 736 | 1.38 / 1.46 | SRAM to SRAM |
| stock: `fn_4002a414` | 0 | 52 | 27 | 0 | 361 | 0.91 / 1.07 | the voice allocator's state `0x40288200..`, `0x4059d800..` |
| stock: `fn_40134770` | 0 | 25 | 24 | 10 | 134 | 0.67 / 0.72 | `0x4059d900..0x4059db00` |
| stock: `fn_4002b1b6`, `fn_400db88e` | 0 | 17 + 16 | 10 | 0 | 361 | 0.34 + 0.31 | track records; `0x42c656xx` (60 B in 15 lines) |

\* the Overbridge path does not run in the emulator (no USB stream). Not in the emulator at all (mode 6 only, DN2
[M], `hotspots.md`, same in B's profile): `obf_build_pair` 4.75 %, `smp_tdm`'s uncached reads, `obf_in_loop` 0.93 %
(uncached TX), stock's USB `fn_40005a86` 1.91 % (mask 7).

Totals (`notes`): our code on our data 256 + `struct mx_state` 32 = **288 lines**; **our code on stock's data 156**
(LFO state 110, sound type bytes in `tobj_cmp` 17 and `sl_smooth` 13, `rt_frame` 5, `smp_lfo_fix` 4, `ms_frame` 3,
`mx_eval` 2.5); stock's code on stock's data 151; stock's code on ours 26 (the stack). In the mx worst case 366 lines,
of which LFO state 108, `f2_tcell` 29, `mx env` 24, `ins_cell` 15. Per voice (16 voices, per-voice routines):
`lfo_fast` 7 lines (112 B), `mx_eval` 2.3-4 lines, `f2_prep` 1.6-1.9, `pv_final` / `sl_smooth` 1 line each for 1-2 bytes.

### 2.2 The DN2 view of the same (B [M])

The DN2's biggest waits in B, by instruction: `lfo_fast`'s loads of the LFO state (`move.l $54(a2)` 0.23 %, `$50(a2)`
0.18 %, the `add.l` after a load 0.31 %), `sl_smooth`'s per-voice `clr.w (a0); lea $206(a0)` (0.23 % for one
instruction), `pv_final`'s per-slot loop (1.24 % for 177 instructions a frame), `f2_prep`'s seven `move.l k(a0)` from
`f2_tcell` (0.4 %). `sm_fast` and `mods_fast` show no wait (flat, EMAC). Instructions per routine are not on the DN2;
the emulator's counts give the CPI column's basis (CPI = DN2 cycles / emulator instructions, only a guide: the DN2's
test project is 16 ANALOG 2 PARA tracks, the emulator's stock's default kit).

### 2.3 Stock's live LFO state: who touches it

A watch on `0x44640c18..0x44641398` (every access, every Unicorn of the process, inside or outside the interrupt):

- coupled `notes` run (keys, trigs recorded on 16 tracks, PLAY, ~500 periods with the UI running) [M-emu]: **only
  `lfo_fast`** (462,523 accesses, all inside the interrupt); **no stock pc, no task-level access**.
- the UI fuzz (one seed, 16 steps): the two menu runs that finished saw only `lfo_fast`; the fuzz itself did not
  complete in the scratch set-up (section 8, R1: still open).
- static [D]: two absolute references, `pea`/`lea 0x44640c18` at `0x40137a20`/`0x40137a3e`, in stock's LFO
  evaluator, which `lfo_fast` replaces; the block sits inside a larger stock object (`lea 0x446404be` at `0x40137698`).
- bytes [M-emu]: each LFO's 40 B: 0..23 and 36..37 read, 0..39 written; **24..35 written and never read** by anyone
  seen. Per voice 3 x 26 B live = 1,248 B for 16 voices, or 1,920 B as laid out.

## 3. SRAM still free or borrowable, per mode

| mode | persistent (every frame, survives) | frame scratch (orders 1-4 of the interrupt) | cleared at each USB setup (mode-keyed) |
|---|---|---|---|
| 6, Overbridge | O spare 4 B, P0 spare 4 + 32 B; gaps `0x80000b00..0c00` 256 B (unchecked on the unit: D4), `0x80003a88..` 88 B, `0x800024dc..` 52 B | **F spare `0x80006450..0x800068e0`, 1,168 B** | none; **P2 8,096 B** if the ring is cut (below); the bulk ring `0x8000cb40..` 16 x 256 B if fewer are used (C6) |
| 5 HS, USB audio | same | same | P1 `0x80009700..0x8000db40`, 17,472 B |
| 5 FS (`usbfs_on`, jank) | same | same | `0x8000c948..0x8000db40`, 4,600 B |
| 2 (MIDI only), unplugged | same | same | `0x80008000..0x8000db40`, 23,360 B until a setup; unplugged after mode 6 probably keeps mode 6's ring [I, open] |

Notes:
- Frame-stage blocks other than F are not borrowable [D, `sram-pool.md` 7.3]: the mirror rows are live at orders 3-5,
  the DSPI staging is read by DMA through most of the frame and kept for the link watchdog, the reply and its copy
  are live from one entry to the next.
- **A mode-keyed block takes only data that can be rebuilt**: read-only copies with a DDR master and the arm protocol of
  `sram-pool.md` 3.3 (route tables, `f2_tcell`, `mx_dmask`, `ins_cell`). Mutable state (LFO state, envelopes) would be
  zeroed by a USB setup: it belongs in O/P0. So the useful move is a **swap**: mutable hot state into O/P0, the live
  route tables (3,648 B, read-only copies) out to P1/P2 with DDR fallback.
- **P2** (`sram-pool.md` 3.5): stock's Overbridge packet ring cut from 16 to 8 buffers of 1,012 B frees
  `0x8000ab20..0x8000cb40` (8,096 B) in mode 6. Two immediates (`moveq #15` at `0x40002f90`, `0x400031f6`) and the
  completion side (not read yet). Needs check C1 (how many packet buffers are ever in flight, PEEK only) and the
  User's decision (a stock USB change; a buffer reused too early = clicks in the Overbridge stream [I]).
- With P2 or P1, every mode has room for: the live tables (3,648 B; 5 FS: 4,600 B fits them), LFO state, the
  matrix's rows, and in mode 6 the Overbridge receive copy (2,048 B).

## 4. Other memory tricks of the same family

### 4.1 Packing: one hot byte per big record

The loops that check one flag in each voice's (or slot's) big record touch one line per voice for one byte [M-emu]:
`pv_final` reads `pv_ch[s].live` (168 B stride: 16 lines, 16 bytes); `sl_smooth` reads `sl_v[v].n` (518 B stride:
15 lines, 30 bytes); `sl_smooth` and `tobj_cmp` each read the voice's sound type byte `VSOUND(v)[SOUND_TYPE]`
(stock's sound records, 1,163 B apart: 13-17 lines, 1 byte each). A 16-byte array (or a 16-bit mask) kept beside the
record, written wherever the field is written, makes each of them one line. No SRAM, same output, every mode.
`mx env[16][2]` is 384 B with 232 B used (24 lines; packed to 16 B a voice: 16 lines).

### 4.2 Hot data placed against set conflicts (HotLayout for data)

The ColdFire's caches are split (8 KB instruction, 8 KB data), so data never conflicts with the hot code; only data
with data. Measured [M-emu]:

| state | lines a frame | warm8 (4-way) | fa8 (fully assoc.) | reading |
|---|---:|---:|---:|---|
| `notes` | 606 | 390 | 522 | capacity-bound: placement gains nothing |
| `stopped` | 513 | 272 | 153 | ~120 conflict misses a frame |
| mx worst case | 366 | 117 | 8 | ~109 conflict misses a frame |

The oversubscribed sets (more than 4 hot lines) hold mostly stock's LFO state (it spans every set), `mx env`,
`f2_tcell`, the track records. So: not worth it today in the busiest state; **worth it after the working set drops
under 8 KB** (the LFO state alone takes 108 lines out), when pinning the remaining hot data to distinct sets would
turn the warm model's conflict misses into hits. How much of that survives the UI running between frames is
UNVERIFIED (the warm model ignores it). Pinning the hot data's addresses also stops layout drift (as round 1 did for
code).

### 4.3 Copy once per load, not per frame

Tables the UI writes and the frame only reads (`f2_tcell` 476 B, `mx_dmask` 256 B, `ins_cell` 17 x 28 B,
`mx sound[]`, the SPREAD byte of each track) keep their DDR master; the UI pass writes the SRAM copy when it changes
(kit / pattern load, a knob, a layout), with the interrupt off, as the live route tables already are. In a mode-keyed
block the arm protocol (`sram-pool.md` 3.3) covers the clears.

### 4.4 Stock's tables our routines read

Stock's LFO state (section 2.3: ours in practice); the sound type byte (4.1); the track records' SPREAD byte in
`mx_eval` (2.5 lines); stock's LFO waveform table `0x4020b800` (1.5 lines, constant). Only the first is large.
Stock's own code on stock's data (~150 lines: the voice allocator `fn_4002a414` 52 lines, `fn_40134770` 25,
`fn_4002b1b6` 17, `fn_400db88e` 16) would need stock edits at many sites (the allocator's arrays have ~40 absolute
references [D]); of these, 444 B are written first in every frame [M-emu] (`0x4059d900..`, `0x40288200..`): frame
scratch candidates for F, if their lifetime is proven.

### 4.5 No copy at all: the DSP reply as a double buffer

`skl_rcopy` copies the 2,748-byte reply into its copy at each entry: **1.18-1.24 % of the CPU** [M]. With two buffers
and a pointer flipped at each entry (the reply DMA's destination alternating), nothing is copied. Needs every reader
of the copy to follow the pointer: ours (UI meters, livectl, telemetry, the sampler link) and stock's `0x40025350`
(rare, task) [D, `sram-pool.md` 7.2]; whether the interrupt reads the copy itself is open. Frees no SRAM.

### 4.6 Code (instruction cache)

The interrupt misses ~1,000-1,070 instruction lines a frame [M-emu], unchanged by round 1. Their cost on the DN2 is not
known: `sm_fast` (no data misses) runs 8,912 instructions in 13,260 cycles with 168 instruction misses, which bounds
it at 0-26 cycles a miss; `mods_fast` 0-48 (UNVERIFIED either way, EMAC stalls blur it). Hot code in SRAM would need
persistent room (P1/P2 modes only) and RAMBAR to allow instruction fetch (set by the bootstrap; not read: UNVERIFIED).
The CACR "half lock" of the V4e caches (lock half of the data or instruction cache) would be a cache-side SRAM; not
checked in the manual (UNVERIFIED).

## 5. Candidates

Price: 0.015-0.05 % a line a frame (1.3), capped by the routine's DN2 share minus its instruction floor.

| # | candidate | bytes / home | lines a frame removed | routine (DN2 share) | estimate | risk | needs |
|---:|---|---|---|---|---|---|---|
| 1 | **Pack the per-voice flags** (4.1): `pv_ch` live, `sl_v` n, a 16-byte copy of the voices' sound type | ~48 B, DDR (no SRAM) | 27-41 [M-emu] | `pv_final` 0.52-1.24, `sl_smooth` 0.75-0.84 [M] | **-0.4..-1.2 %**, every mode | low: layout only, same output | host + emulator bit identity (`emu_insframe_ab`-style), `paravoice`, slides tests |
| 2 | **S side buffer in the 256 B gap** `0x80000b00` (hotspots 1b) | 256 B persistent | 1 uncached ~40-cycle sequence a TDM row | `smp_tdm` 4.02 [M] | **-0.6..-0.8 %**, mode 6 [E, `hotspots.md`] | medium (row mask, carry) | check D4 on the unit; static proof no stock code names the gap; `srampool` allow-list; `check_stocklink` obbuild |
| 3 | **Reply double buffer** (4.5) | 0 | (2,748 B SRAM copy) | `skl_rcopy` 1.18-1.24 [M] | **-0.8..-1.2 %**, every mode | medium-high: DSP link | every reader found (emulator read watch on the copy); `linkfast`, link watchdog, `stockout` |
| 4 | **Stock LFO state into SRAM** (2.3) | 1,248-1,920 B persistent | 108-120 [M-emu] | `lfo_fast` 6.84 [M], floor ~3.5 | **-1.6..-3.3 %** | medium: our code only, in the runs so far | persistent room: mode 6 only with P2 + the swap (3); the fuzz watch (section 8); `lfo_fast` base as a pointer |
| 5 | **The matrix's remaining DDR rows** into SRAM: `mx env` 384, `f2_tcell` 476, `mx_dmask` 256, `ins_cell`/`ins_moff`, `mx sound[]`, `mx_sp_val` | ~1.6-2.1 KB (persistent / copies) | 50-76 [M-emu] | `mx_eval` 7.45, `f2_prep` 0.76-1.11, `pack_group` 1.15 [M] | **-0.9..-2.0 %** | low-medium (round 1's pattern) | room as 4; copies by the UI pass (4.3) |
| 6 | **Overbridge receive copy by eDMA** (hotspots 1a) | 2,048 B, P2 | 512 uncached loads a period | `obf_build_pair` 4.75 + `smp_tdm` [M] | **-2.5..-3.5 %**, mode 6 [E, `hotspots.md`] | high: a new DMA channel, no eDMA model in the harness | P2; the eDMA model (`cpu-dma.md`) before any gate |
| 7 | **P2 itself** (ring 16 -> 8) | frees 8,096 B, mode 6 | 0 | - | 0 alone; unlocks 4, 5, 6 in mode 6 | stock USB change | check C1 (read-only), the User's yes, an Overbridge stream recorded for clicks |
| 8 | **Order 4 on an SRAM stack in F's spare** | ~512 B of the 1,168 | ~10 [M-emu: `pack_group` 7, `lfo_fast` 3] | - | **-0.15..-0.5 %**, every mode | medium (stack switch in the interrupt; a level-6/7 handler pushes onto it) | a depth bound (level 5-7 handlers included); `srampool` F rules extended |
| 9 | Stock allocator's per-frame arrays into F (4.4) | 444 B frame scratch | ~28 [M-emu] | `fn_4002a414` + `fn_40134770` ~1.6-1.8 [M] | **-0.4..-1.0 %** [E] | high: ~40 stock sites, lifetime unproven | a lifetime watch (task readers), stock edits |
| 10 | Data HotLayout (4.2) | 0 | conflicts: 0 now (`notes`), ~110-120 warm misses (`stopped`, mx) | all | **0..-1.5 %**, UNVERIFIED, only after 4 / 5 | low | the warm effect measured on the DN2 after 4 |
| 11 | `mx_atab` (2 KB of s32) as s16 or in SRAM | 1-2 KB | 2 (`notes`) .. 13 (mx worst case) | `lfo_fast`, `mx_eval` | **-0.03..-0.6 %** | s16 only if every value fits (UNVERIFIED) | |
| 12 | Hot code in SRAM; CACR half lock (4.6) | 4-12 KB | ~1,000 instruction lines | all | unknown (UNVERIFIED) | high | a probe of the cost of an instruction miss; RAMBAR read on the unit |

## 6. Ranking

By expected gain over risk, in the busiest mode (6):

1. **#1 packing the per-voice flags** (-0.4..-1.2 %, low risk, no SRAM, every mode). Start here.
2. **#2 the S side buffer in the 256 B gap** (-0.6..-0.8 %, mode 6), after check D4.
3. **#7 P2's check C1** (read-only): it decides whether mode 6 gets room at all. With P2:
   **#4 stock's LFO state** (-1.6..-3.3 %) and **#5 the matrix's rows** (-0.9..-2.0 %) via the swap (live tables to
   P2/P1, state to O/P0); then **#6** if more is wanted (-2.5..-3.5 %, high risk).
4. **#3 the reply double buffer** (-0.8..-1.2 %, every mode) if the link's readers are few and the link steps hold.
5. **#8 the order-4 SRAM stack** (small, cheap).
6. **#10 data HotLayout** once the working set is under 8 KB; #9, #11, #12 last.

Sum, mode 6, without P2 (1 + 2 + 3 + 8): **E -2..-3.7 %**. With P2 (+ 4 + 5): **another -2.5..-5.3 %**, and 6 on top.
These are not additive with certainty: each line removed also makes the remaining ones cheaper or dearer near the
8 KB cliff (round 1 gained a third of its total that way).

## 7. What a DN2 A/B needs

- Round 1's recipe (`cpu-speed.md` 0, `worktrees/sramab/NOTE.md`): fresh boot, the test project built by keys (never
  loaded or saved), settings read back, why-cpu 20 s and the notes steps, order **A, B, A** (noise 0.1 %: a gain under
  ~0.3 % is not a gain), the same USB mode on all three runs and stated.
- **Mode 6 for every candidate** (the worst case), **mode 5 as well** for the mode-keyed ones (P1 homes and fallbacks).
- The test project must exercise what is changed: PARA tracks (`pv_final`), slides on some tracks (`sl_smooth`), FILTER
  2 on several tracks (`f2_prep`), LFO routes on every track (the matrix), ENV2 locks; 16 voices.
- Before the DN2 (rule 2, a test build): the brick-risk steps; `srampool` with each new block in its allow-list; for #3
  the link steps (`linkfast`, the link watchdog, `stockout`); for #2/#6 `overbridge` and `check_stocklink`; for P2 an
  Overbridge stream recorded from the DAW (clicks) next to C1's numbers.

## 8. Open checks

| id | what | how | decides |
|---|---|---|---|
| R1 | nobody but `lfo_fast` touches stock's LFO state (project load, kit change, machine change, a sound's LFO edit) | the scratch watch over the UI fuzz (run on the bench, result below) and a project load (`emu_project_load.py`) | #4 |
| R2 | readers of the reply copy `0x800053a4..0x80005e60` inside the interrupt and in tasks | emulator read watch, static scan | #3 |
| R3 | the allocator arrays' lifetime | write/read watch across the frame and the tasks | #9 |
| C1 | packet buffers in flight in mode 6 (`sram-pool.md` 6) | PEEK only | P2 (#4-#6 in mode 6) |
| C6 | bulk buffers used in mode 6 | PEEK only | more mode-6 room |
| D4 | `0x80000b00..0x80000c00` unused on the unit | PEEK only | #2 |
| G1 | the data cache's geometry and line-fill cost; the CACR half lock | the MCF5441x manual | the price per line, #12 |

R1 so far (2026-12-02, scratch watch over the UI fuzz on main b5c3c875, seed 3, 16 steps): the fuzz's two
waverider-menu runs finished and show **only our pcs** on the block (37,016 accesses, all inside the interrupt, no
stock pc, no task); the fuzz itself stopped at its warm-up with a CPU exception (vector 4 at `0x405c6a00`) in this
scratch set-up, which forces the emulator flag `weakptr` off for an older snapshot. The cause was not looked into
and is not taken as a finding about the build (the gate's own fuzz runs with its own settings). **R1 stays open**:
the fuzz and a project load still have to run under the watch with the gate's own settings. (Settled in section 9.)

## 9. Checks settled (2026-12-02, claude/r2chk)

| id | answer | for the plan |
|---|---|---|
| D4 | the three gaps read zero in mode 6 [M] | **#2 go** (mode 6), with its other conditions |
| C1 | 3-4 packet buffers in flight, up to 7-8; 11 primed at once at every stream start [M, D] | **P2 16 -> 8 no-go**; 16 -> 12 (4,048 B) possible, the User decides |
| C6 | all 16 bulk buffers in use [M] | no extra mode-6 room there |
| R1 | only our code touches stock's LFO state: `lfo_fast`, and `mx_scaled` reads it [M-emu] | **#4 go**, two more readers to move with it |
| R2 | readers found: stock's ISR in mode 6, one stock task, and four routines of ours [D, M-emu] | **#3 holds**, with more sites to change |
| R3 | 596 B of the allocator's arrays are frame scratch in every run [M-emu] | **#9: the lifetime holds** in the runs; still high risk (stock edits) |

### 9.1 On the DN2 (D4, C1, C6)

How: the User's DN2 on the Mac's USB, slot 1's guest v0.80.1 (`remoteui-6`, code `0x46a40000` + 449,680 B), the
Digitone app (Overbridge) open on the Mac. Only the test channel's MON PEEK was used, over about 6 minutes (~2,000
requests). Nothing was written and no key was pressed, so the transport state was not checked. The state measured:
the mode word `0x4058f2a8` = 6; started `0x4030629c` = 1; the packet sequence `0x40306290` went up by 48,000 a second
and the frame count `0x4058f8d4` by 1,500 a second (32 samples a frame). The packet index `0x40306038` cycled, and
every packet buffer's first byte was 7 with a sequence at +2 that rose by 7 from one buffer to the next. **The ring
was streaming.** No other USB mode, power-on or load state was read.

**D4 [M].** `0x80000b00..0x80000c00`, `0x800024dc..0x80002510` and `0x80003a88..0x80003ae0` read all zero in 5 reads
over ~4 minutes (3 while streaming, 1 after the ~2,000 requests of USB traffic, 1 dump of `0x80000a00..0x80000c60`).
The dump shows four 64-byte dTDs at `0x80000a00..0x80000b00` with live words up to `0x80000afc`. So stock's
dTD/variables block ends at `0x80000b00`, not `0x80000ab8` as `sram-pool.md` 1.1 says, and the gap starts right after
the last dTD. A zero read is evidence, not proof (a rare writer or a writer of zeros would not show). #2 still needs its
static proof (no stock code names the gap), the `srampool` allow-list, and a canary.

**C1 [D].** How the ring works, read in `scratch/dup-study/stock112.dis` (`0x40002c7c..0x40003374`):
- At each stream start, `0x40003036` (called from `0x400065c2`) primes **11** pre-roll packets on endpoint queue 7.
  Each is `0x40002f84`: the next ring index, the buffer zeroed, byte 7, the sequence.
- The first pre-roll completion (callback `0x40002cb8`) sets `0x4030629c`. From then on the builder `0x40003118` fills
  the current buffer with 7 samples of 140 B (20 + 7 x 140 = 1,000 of 1,012 B) and primes it as soon as it is full.
- Every dTD comes from the 32-entry pool `0x80008000` (`0x40002c7c`, counter `0x4030603c`). Nothing else primes
  packets.
- **One buffer holds 7 samples: 6,857 buffers a second, ~4.6 per audio frame.** The ring of 16 turns over every
  2.33 ms. (`sram-pool.md` 3.5's "one a period, reused after 10.7 ms" is wrong.)

**C1 [M].** A single request reads 8 dTDs (their token and buffer) at one moment on the unit. 1,900 such samples were
taken, half of them with a random 0-4.7 ms delay so they do not lock to the stream's phase:
- **8 consecutive pool dTDs:** active runs with an inactive dTD on both sides measured 1 to 5 dTDs (most often 3-4).
  The longest run seen reached the window's edge at 7, and once 8 neighbours spanned the active ones.
- **Every 4th dTD of the pool:** 0 active 206 times, 1 active 1,643 times, 2 active 51 times, never 3. So 12 or more
  were never in flight at a sampled moment.

So **3-4 packet buffers are in flight, up to 7-8** (about 1 ms of audio queued). With the Mac host this is probably
its 1 ms scheduling (not checked). A DAW plug-in, or a Windows host, may queue more (UNVERIFIED).

What this means for P2 (`sram-pool.md` 3.5):
- **16 -> 8 is a no-go.** Up to 8 buffers in flight plus the one being built is 9. Also, every stream start primes 11
  at once: with 8 buffers the 9th to 11th primes would rezero buffers that are already queued.
- **16 -> 12** keeps the stock pre-roll: 11 + the one being built = 12, with no slack at the start. In steady state
  it leaves 3 buffers over the most seen. It frees 4 x 1,012 = **4,048 B** (`0x8000bb90..0x8000cb40`) in mode 6.
  That is enough for the LFO state (#4, 1,248-1,920 B) and most of the matrix rows (#5), **not** for #6's 2,048 B
  receive copy beside them.
- Cutting the pre-roll as well changes the stream's latency: a bigger stock change.
- Either way the User decides, after an Overbridge stream recorded for clicks on more than one host (Mac app, DAW
  plug-in, Windows), stream starts and stops included.

**C6 [M].** The bulk ring `0x8000cb40..0x8000db40`: two reads in each of 4 states, and all 16 buffers held data every
time. The bulk index `0x40306030` was seen at 6, 15, 4 and 15. At most 1 bulk dTD was active at a time; the rest had
completed (buffer pointer advanced by 256). [D] Stock primes all 16 at setup (`0x400030b0`). The consumer `0x40003376`
re-primes one (`0x400035b2`) after it handles a buffer. So the 16 buffers are a receive queue whose depth is set by
the consumer, not by the controller. **No free room there.**

### 9.2 In the emulator (R1, R2, R3)

How: on the farm's Linux server (the crash-test bench of `sandbox_crash.sh`), the build
`DN2wishes_v0.80.1_12-02_main_b5c3c875_TEST.syx` (sha 87e59a3c) with its own snapshot (`emu_install_snapshot.py`, as
`sandbox_crash_run.py` makes it). Each step ran as **`ship_gate.py --only STEP`** in
the bench container, so with the gate's own harness and environment: `weakptr` off, LOWTRAP, CODEGUARD, the RAM guard
and the DDR alias. Steps: `fuzz` (seeds 3 and 7, 24 steps, the arp scenario, the interrupt at its real rate),
`presettrack` (a preset loaded into a track, interrupt running), `engine` (SAVE/LOAD round trip), `destpop` (an LFO's
routes edited), `paravoice`.

A scratch watch, never committed, was added through the gate tracer's sitecustomize. It hooks every CPU read and write
of four ranges, by pc, inside or outside the audio interrupt (entry `0x40025e36` to its `rte` `0x40027bc6`), through
`0x4...` and the uncached alias. For the reply copy and the allocator's arrays it also records, per 4-byte word, the
first access in each interrupt. **Every step passed under the watch** (fuzz: "3/3 runs pass", peak 2.7 GiB).
Interrupts: fuzz 8,396, presettrack 2,186. engine, destpop and paravoice call the routines by hand, with no
interrupt, so their "outside" counts are the harness's.

**The fuzz's CPU exception does not reproduce.** The study's scratch run hit vector 4 at `0x405c6a00`. With the gate's
own set-up the fuzz finished both seeds and the arp scenario with no exception.

**R1 [M-emu]: stock's LFO state `0x44640c18..0x44641398`.**
- Every run: only `lfo_fast` (ISR: fuzz 3.2 M writes, 2.3 M reads) and **`mx_scaled`** (ours, `matrix.c` 691: the
  matrix's first UI pass reads each LFO's output word `LFO_OUT(v)`, from the task in the fuzz and destpop, inside the
  frame in presettrack).
- No stock pc touched it, except stock's reset BSS clear `0x400004d2` (zero at boot, engine's run from reset).
- Nothing touched it through a preset load into a track, SAVE/LOAD, LFO route edits, machine changes, or the fuzz's
  pages and keys.
- [D] Stock references it only in its own evaluator `0x40137a06`, which `lfo_fast` replaces. The 16 x 120 array at
  `0x446404be` that `0x40137698` writes ends below it (last writes at `0x44640a86`).
- The backup copy `0x4463fd18..0x44640498` (1,920 B, written live -> backup by `lfo_fast` when its flag is set, as
  stock does) has no stock reference outside the evaluator [D]. It was not watched.
- Not covered: a kit change through the UI, and a project load from the +Drive. The emulator serves no project file
  here; engine's SAVE/LOAD is the gate's load.
- **#4: go.** The move must also carry `mx_scaled` / `LFO_OUT` (`matrix.c` 152), `lfo_fast`'s backup copy and the
  zero at load (stock's BSS clear no longer covers an SRAM home).

**R2 [D, M-emu]: the reply copy `0x800053a4..0x80005e60`.** Readers:
- **Stock's interrupt, mode 6 only** (order 6, not run in the emulator: no USB stream):
  - `0x40027966` reads the word at `0x800053ba`.
  - `0x40138740` and the packet builder `0x40003118` read from `0x800053c0` (`pea 0x800053c0` at `0x400277ac`,
    `0x40027978`, `0x40027a10`, `0x40027a34`).
  - The other branch first clears `0x800053c0` + 0x54 (`0x40027a08`; ours `skl_rxclr`, `hooks.S` 631-666).
- **Stock task**: the routine at `0x40025350` (`lea 0x800053a4` at `0x4002540c`, reads words from +0x1c).
- **Stock's interrupt entry** hands `0x800053a4` to the link `0x400cf922` as its receive buffer (replaced by stocklink:
  reply at `0x80001a20`, `skl_rcopy` copies).
- **Ours**:
  - `skl_rcopy`: the writer, order 5.
  - `smp_status`: `sampler/link.c` `REPLY_TAIL`, `0x80005e40..0x80005e60`; inside the interrupt in presettrack, from
    the task in the fuzz and destpop.
  - `mix_clip_in`: `meter/mixer.c` `REPLY_W6`, `0x800053bc`; inside the interrupt, every frame.
  - `scope.c`'s `RECORDS` (`0x800053c0` + 84 f): not run in these steps.
  - `devtest/dumps.c`.
- Measured order: in every interrupt `mix_clip_in` reads `0x800053bc` **before** `skl_rcopy` rewrites it. So it reads
  the previous frame's reply, as the copy gives it today.
- **#3 holds**, with these sites to follow the published buffer:
  - every one of ours above;
  - stock's mode-6 reads: four `pea 0x800053c0`, the `lea 0x800053ba` and the `0x800053c0` clear;
  - stock's task routine `0x40025350`.
  A double buffer must flip where the copy is made today (order 5), so that a reader early in the frame still sees the
  previous reply.
- **Built (2026-12-02, claude/reply2x, `reply-double-buffer.md`)**, with corrections to the list above: stock's raw
  getters `0x400cfb78..0x400cfc62` read RB0 (`0x80001a20`) directly (`0x400cfbf4` has a caller, UI code at
  `0x40070412`), and so do ours `skl_fill` (word 2) and the watchdog's resume; "the task routine `0x40025350`" is the
  mode-5 USB getter `0x400253d0`, called inside the interrupt (after order 5). Measured: -1,374 SRAM accesses and -520
  instructions a frame, no DDR line more [M-emu].

**R3 [M-emu]: the voice allocator's arrays.** Watched `0x40288000..0x40288600` and `0x4059d600..0x4059dc00`. In both
runs with the interrupt (fuzz and presettrack), the allocator (`0x4002a3b0..0x4002b26a`, its copies through
`0x40134786`) runs inside the interrupt. These words are written before any read in every interrupt that touches them,
and no pc touches them outside the interrupt:
- `0x40288244..0x40288304`: 192 B;
- `0x4059d8a8..0x4059da34` and `0x4059dafc..0x4059db04`: 404 B.

That is **596 B of frame scratch** (the study's estimate was 444 B). The words around them are state carried across
frames:
- `0x40288304 + 20 k`: also read by ours `load_poll` from the task (the DSP load meter);
- `0x4059d828..0x4059d8a8` and `0x4059da34..0x4059dafc`: stock writes them from a task too (`0x40029c88`).

**#9: the lifetime holds in these runs.** It stays high risk: ~40 stock sites to change, and one more check, a note
started from a task on the unit (on the unit as well as in the emulator).

Scratch (the peek script, the watch, the runs' JSONL, the server's folder) was removed after the numbers above were
taken.

## 10. Built: #1 and #8 (2026-12-02, `claude/sram-r2a`)

**#1, packed flags.** `pv_live[16]` (`csrc/para/one.c`) and `sl_on[16]` (`csrc/slides/slide.c`), one aligned
16-byte line each, in the HOT data (`cpage.py` PARA/SLIDE entries). `pv_final` and `sl_smooth` test the flag first and
read the 168-byte chord / 518-byte slide only when it is set. Order of the writes: a flag is set before its field is
set and cleared after it is cleared, with a compiler barrier between, so a flag is never 0 while its field is not;
the reader still checks the field. Every writer (`start`, `chord_end`, `sl_pre`, `sl_apply`, `trigger`, `sl_smooth`
ending a slide) runs inside the audio interrupt. The emulator checks that write `pv_ch` by hand write `pv_live` too.

**The sound type byte is not packed.** Stock writes `sound + 0xDE` at many sites (the machine setter `0x4004cc94`,
the project/kit load `0x400e7eb0`, whole-record copies of the sound), so a copy could not be kept in sync without
hooking all of them. Its 13 lines stay.

**#8, order 4 on K.** K = the top 512 B of F's spare, `0x800066e0..0x800068e0` (`sram_pool.h` `SP_K`): a 16-byte
guard (`'KSTP'` x 4), then 496 B of stack. `hooks.S` `mod_eval` saves the SP on K's top, copies its 7 arguments,
writes the guard, runs `mod_eval_pre`, the evaluator, `mx_eval`, `smp_lfo_fix`, checks the guard (`sp_kbad` counts a
damaged one) and returns on the saved SP. F's spare is 656 B below K (`0x80006450..0x800066e0`). Order 5's build
rewrites F, K included, before the rte, as it does for render's bytes; the `srampool` step checks that (section 7.5
rules, extended for K) and the stack's depth.

Room for the handlers that can interrupt order 4 (level 5 is masked; static bound from the 1.12 disassembly, the
exception frame's 8 B included): level 6, the USB top half (vector 209, `0x40005e10`, 64 B, + its callback
`0x4000436e`, 48 B) 120 B, the other level-6 one (221, `0x400019bc`) 28 B; level 7, power fail (66, `0x40001a10`)
20 B. A level 6 and a level 7 on top of each other: under 150 B. The `srampool` step requires 160 B left above the
guard (`K_ROOM`). None of these handlers ran in the emulator runs, so the bound is static only.

The `srampool` step on 45845784 [M-emu]: order 4's stack reached **264 B** of K's 496 in the UI fuzz (3,383
interrupts; six times the emulator raised an exception while order 4 ran, its frame on K and read back by its rte,
counted in that depth) and 196 B in the matrix's routes; 232 B left above the guard, over the 160 B kept. No byte of
K read outside order 4, by DMA, or left unwritten by the build; the guard never written but by `mod_eval`.

Measured [M-emu] (`notes` / `stopped`, 80 frames each, main b5c3c875 against 45845784):

| | main | branch | |
|---|---|---|---|
| DDR lines a frame, `notes` | 606.2 | 578.0 | -28.2 (-4.7 %) |
| DDR lines a frame, `stopped` | 513.4 | 484.2 | -29.3 (-5.7 %) |
| warm (8-frame) misses, `notes` / `stopped` | 389.7 / 272.2 | 351.1 / 210.6 | -38.6 / -61.6 |
| `pv_final` on `pv_ch` / `sl_smooth` on `sl_v` | 15 / 15 | 1 (`pv_live`) / 1 (`sl_on`) | -28 |
| order 4's own stack lines (`mx_eval`, `lfo_fast`, `lh_args`, `f2_frame`, ...) | 46 | 5 | to SRAM |
| the stack area's lines in the whole frame | 41 | 41 | 0: the lines order 4 left are filled by the other orders anyway |
| SRAM accesses a frame | 10,354 | 11,724 | +1,370 (the stack) |
| instructions a frame (accesses) | 16,260 | 16,269 | +9 (the switch) |

So the lines removed are #1's (30 lines, less the flags' 2); #8 removes none of the frame's DDR line fills in these
two states (the study's ~10 was the lines charged to order 4, not lines the frame no longer fills). What it does
change, together with #1, is the warm misses: the 8-frame figure falls by 39 (`notes`) and 62 (`stopped`) lines,
more than #1's ~28 (how the rest splits between #1 and #8 was not measured; the DN2's share neither).

Same output: the branch's and main's `one.c` and `slide.c`, compiled with the build's own flags, run side by side
in the ColdFire emulator on 80,000 random operations (PARA note-ons, joins, key-ups, slides, trigless locks, frames,
machine and voice changes, stop-all, the DSP's quiet reports): every location either side wrote held the same value
after each operation, and the whole state at each seed's end; the flags matched their fields after every operation.

**#2, the slots 14-15 side buffer: not built (an ordering problem) [D].** The interrupt picks the receive half once,
at its entry (`0x40025e50`: `fp(-56)` = the eDMA's destination `0xfc045640` below `0x4e6e8900`, alternating every
period). `smp_tdm` reads slots 14-15 of that half at order 2 (`0x40026098`); the packet builder reads slots 0-13 of
the same half at order 6 (`0x40027990`: `0x4e6e7100 + (fp(-56) << 11)`), after it, in the same interrupt. So rows
the builder kept would come too late for this frame's `smp_tdm`, and the next frame's `smp_tdm` reads the other half
(this one is being rewritten by then). "Written at order 6, read at order 2 of the next frame" (section 5, row 2;
`sram-pool.md` 3, S) would read the wrong period's words. The saving needs `smp_tdm`'s receive moved after the builder
in mode 6, which shows orders 3-5 the DSP's report a frame later than today: not the same output, the User's
decision.
the fuzz and a project load still have to run under the watch with the gate's own settings.

## 11. Built: #4, #5 and P2 cut to 12 (2026-12-02, `claude/sram-r2b`)

**The ring (the User's yes, 9.1).** Stock's Overbridge packet ring, 16 buffers of 1,012 B from `0x80008c00`, is cut to
12: the prime `0x40002f84` (`moveq #15,%d2` at `0x40002f90`) and the builder `0x40003118` (`moveq #15,%d6` at
`0x400031f6`) take `#11` (`coldfire.py` `OBRING_SITES`, guarded; `pages.py` `ob_ring12_on`, env `DN2_OB_RING12`, on by
default). Both wrap the index to 0 when index + 1 > the bound, so buffers 12..15 are never primed or built:
`0x8000bb70..0x8000cb40` (4,048 B) is free in mode 6. The brief's start `0x8000bb90` was a typo: `0x80008c00 + 12 x
1,012 = 0x8000bb70`. `linkfast` proves it (`check_stocklink.py` `obring`, and every builder check now on the ring of
12, `ob_ring_len`): main is the build with stock's bounds put back, and at the two compares a next index of 12 is shown
to main as 16, so stock's own wrap ends its ring after buffer 11; then every byte, register and peripheral write is the
same, and ours never writes or names buffers 12..15. Negative controls: either bound back to 15 is found.

**Placement.** Persistent, every mode (O and P0, `sram_pool.h`):

| data | bytes | where | how it gets there |
|---|---:|---|---|
| stock's live LFO state (`0x44640c18 + 120 v`) | 1,920 | O `0x80001210` | `sp2_home`: copied in once a load, with every interrupt masked, before the first reader (the frame's `mc_zero`, `mx_poll` or `f2_poll`, whichever is first); `lfo_fast` (`hooks.S` `LF_LIVE`) and `mx_scaled` read it there; its backup stays `0x4463fd18` |
| `mx_sp_val` | 64 | O `0x80001990` | `sp2_home` (-1, main's initializer); `spread.S` |
| the sound each live table is for (`mx sound[]`) | 64 | O `0x800019d0` | zeroed by `mx_zero`, written by the commit |
| the envelopes (`struct mx_env [16][2]`) | 384 | P0 `0x8000f990` | zeroed by `mx_zero` |
| `f2_tcell` | 476 | P0 `0x8000fb10` | `sp2_home` (zero), then `f2_poll` |
| `mx_dmask` | 256 | P0 `0x8000fcf0` | `sp2_home` (main's initializer); `hooks.S` `mods_fast` |
| `ins_cell` | 476 | P0 `0x8000fdf0` | zeroed at the first `ins_defaults` (the load) |
| `ins_moff` | | DDR | no room left (O 16 B, P0 36 B spare) |

The 16 live route tables (3,648 B, round 1's O/P0 tenants) are now copies in the mode-keyed homes (MK):

| USB mode word `0x4058f2a8` | home | from |
|---|---|---|
| 6 (Overbridge) | A `0x8000bb70..0x8000cb40` | the ring's buffers 12..15 |
| 5 (HS and usbfs' FS), 2 | B `0x8000cb40..0x8000db40` | mode 6's bulk receive ring, unused in these modes |
| anything else (before the first USB setup), or 6 with `DN2_OB_RING12=0` | none | the DDR masters `MX->tab[t][live[t]]`, as before round 1 |

A home is `+0` its token `MK_TOK(mode)`, 12 zero bytes, the tables. The frame (`mk_tabs`) uses it only when the DDR
word `mk_arm` and the token both equal `MK_TOK` of the mode word; else the masters. `mk_poll` (the UI pass) drops a
stale arm, then copies the tables in one at a time, each with every interrupt masked and only while the mode is
unchanged and its `'MKCP'` mark is intact, then arms; armed, it compares one table a pass with the master (a
difference disarms it, `mk_bad`). The commit (`mx_tcopy`) writes the armed home with the master. Nothing mutable lives
in a home: a lost home costs a copy, never state.

**Where stock's USB-area clear runs, and why a frame never uses a half-cleared home.**

- The clear [D, 1.12 disassembly]. `0x4013419c(0x80008000, 0x5b40)` over the whole USB area is called from two
  places only: `0x40003698` (mode 6's setup `0x40003608`) and `0x400036ac` (mode 5's setup `0x400040a6`; usbfs'
  setup copy keeps it). The setups are reached only through the mode entry's `+0` (`0x4058f2a4`), read at two sites,
  both in the setup-packet handler `0x40005ff6`: SET_CONFIGURATION (`0x40006282`) and the re-configure after a
  resume (`0x40006f1a`). That handler is called only from the USB bottom half `0x40006e9a` (`0x40006ff4`).
  Mode 2's setup `0x400044b8` does not clear the area. The driver's other calls of the clear are on its own buffers
  (a packet entry, a dTD's data, mode 5's rings).
- The levels [D, M]. Stock's boot code installs the bottom half at vector 134 (`0x40000218`) with INTC1 priority 4
  (`0xfc04c046`, written at `0x40006d70`), the audio interrupt at vector 191 (`0x400002fc`) with priority 5
  (`0xfc04c07f`, `0x40025584`), and the USB top half at vector 209 (`0x40000344`) with priority 6
  (`0xfc050051`). The top half only latches the status and forces the bottom half (`0xfc04c014` bit 6).
  Measured: those six words in the build's own `ui800M-v014` snapshot (what stock's boot left) are 0x40006e9a / 4,
  0x40025e36 / 5, 0x40005e10 / 6. Also measured: a host's SET_CONFIGURATION in mode 6 and in mode 5 (high speed),
  sent through the bottom half in `emu_usb_stall.py`'s rig, calls the clear once with (0x80008000, 23,360). Its
  callers on the stack are `0x400036a8` / `0x400036bc`, the mode's setup, `0x40006284`, `0x40006ff8`. Its first
  write in home A is 0x8000bb70 and in home B 0x8000cb40 (the tokens), and both tokens are 0 after it. The rig
  calls the bottom half without the CPU's interrupt mask, so the level here is the ICRs', not the rig's.
- So the clear (level 4) never runs inside a frame (level 5). A frame can land anywhere inside the clear. It then
  finds the clear stopped at some address, ascending a long at a time: below a home's token, the home is whole;
  at or past it, the token is 0 and the frame reads the DDR masters (`mk_tabs`). A mode switch (`0x40006c16`, a
  task) changes the mode word between frames. The frame then sees a token of another mode and falls back. The
  level-6 top half, which can interrupt a frame, runs the mode's teardown on a disconnect (`0x40005dcc`). The
  teardowns `0x400035ee`, `0x40004054`, `0x4000436e` write the dQHs, the controller and DDR words, not
  `0x80008000..` [D]. Nothing else to make safe: the token is the generation word, written by `mk_poll` after the
  copy and zeroed first by every clear.
- In the emulator: `srampool`'s MK rules (our code writes a home only in its mode; stock and the DMA models never
  read what our code put there; our code reads nothing of a home they wrote over but its token), and `emu_matrix`
  `mkswap`. mkswap covers whole clears and every mode switch (6, 5, 2, 3, 6), plus a frame inside a clear: stock's
  own clear stopped just below a token (home still used), just past it, in the middle of the tables, and in the
  other home. Every frame is heard the same as from the masters. Negative control: a clear modelled top-down,
  stopped above the token, is still used and is heard differently (75 cells in 5 frames).
- Not measured: the bottom half on the DN2 itself. Its ICR comes from the boot code above, which nothing of ours
  changes.

**Same output [M-emu].** `emu_insframe_ab.py` main 1bbd5f5c against the branch, the branch's own `ui800M-v014`
snapshot, seeds 1, 2, 3, 200 frames each: **the same bytes every frame** (the moved data compared by name wherever
each build keeps it; a home armed in 200 of 200 frames). FILTER 2's cells are laid out by `f2_poll` in both from zero
first (no UI pass runs in that harness). Instructions a frame of `mod_eval` (emulator counts): mean +130..+138, worst
+188 (the token check, the copies' addresses); `ins_period` mean +0..+1, worst +160.

**DDR lines a frame [M-emu]** (the round-2 study's tool, coupled ColdFire, 80 frames, `ui1200M`, main 1bbd5f5c against
the branch):

| | main | branch | |
|---|---:|---:|---|
| lines, `notes` | 580.3 | 388.9 | **-191.4 (-33 %)** |
| lines, `stopped` | 486.5 | 337.0 | **-149.5 (-31 %)** |
| warm (8 KB) misses, `notes` / `stopped` | 354.2 / 216.6 | 114.8 / 67.8 | -239 / -149 |
| `lfo_fast` / `mx_eval` / `f2_prep` / `mods_fast` lines (`notes`) | 129.5 / 80.1 / 27.0 / 21.0 | 19.5 / 42.3 / 2.0 / 5.0 | -110 / -38 / -25 / -16 |
| SRAM accesses a frame (`notes`) | 13,268 | 14,555 | +1,287 |
| instructions a frame (`notes`) | 41,083 | 41,252 | +169 |

By area (`notes`): stock's LFO state -109 lines (all of it), MX_RAM -29, `f2_tcell` -25, `mx_dmask` -16, `ins_cell`
-7, `mx_sp_val` -4; the new DDR words `mk_arm` and the like +2. The DN2's share of these lines is not measured: that
is the DN2 A/B's job (section 7).

**On the DN2 before any merge:** Overbridge recorded for clicks (the ring of 12), in mode 6 and mode 5.
