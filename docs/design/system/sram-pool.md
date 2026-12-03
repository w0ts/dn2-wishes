# On-chip SRAM: who uses it, when, and a pool for the hot data (2026-12-02)

The User's idea (2026-12-02): "use a shared block of RAM, shared across phases/stages/tasks as they run one after the
other ... not for usb/overbridge, but anything that can use it! that would in turn free memory for other tasks." Every
user of fast memory that needs its bytes during one stage only shares one pooled block, and the room this frees goes to
the hot data that today lives in slow DDR and misses the 8 KB data cache every frame (DN2-measured: ~16 % of the CPU
waits on memory, `worktrees/cpuhot-scratch/hotspots.md`).

**Section 7.5's plan is built (claude/sram-p0, merged on claude/sram-main; section 7.7 gives the layout as built,
`csrc/include/sram_pool.h`); the rest of this note is the study that led to it. Section 7 ran stock 1.12 in the
emulator.** Tags: [M] measured (DN2 sample counts of the hotspots
note: 1 % of the CPU = 398.7 samples; or an emulator snapshot, named), [D] read in our code, in `waverider_code.json` or
in stock 1.12's disassembly (`scratch/dup-study/stock112.dis`), [I] inferred from code reading, [E] estimate, [O] open.

This replaces the first version of this note (5555048d), which looked only at the frame's working rows and took
`0x80009700..0x8000cb40` as free in Overbridge mode. **That was wrong** (section 2.2): mode 6 keeps its 16 packet
buffers there.

## 0. Short answer

- **Our code owns almost no SRAM.** None of our chunks or data is placed in SRAM (every `layout` symbol of
  `waverider_code.json` is in DDR, `0x4670c000..0x476e5000`) [D]. The only SRAM bytes that are ours are usbfs' rings and
  descriptors (mode 5 at full speed only, live under USB DMA). Every other SRAM access of ours is a hook reading or
  writing **stock's** persistent state in place (the smoother, the mirror rows, MOD SETUP, the DSP frame and link
  buffers): those bytes cannot be pooled, and they are in SRAM already. So there is nothing of ours to squeeze; the pool
  is about **where new hot blocks go**.
- **Stock already pools the one big area by USB mode.** `0x80008000..0x8000db40` (23,360 B) is cleared at every USB
  setup and then used by whichever USB mode runs: mode 6 (Overbridge) fills `0x80008c00..0x8000db40` with 16 packet
  buffers of 1,012 B and 16 bulk buffers of 256 B; mode 5 (USB audio) uses only `0x80008000..0x80009700`; usbfs adds
  `0x80009700..0x8000c948` [D]. This is exactly the User's idea, done by stock for the USB.
- **Three pools follow from the lifetimes** (section 3):
  1. **P0, the tail `0x8000f980..0x80010000` (1,664 B), every mode, never cleared by stock after reset**: the packed
     `env_out` (persistent, 512 B), the hot knob cells of ENV2, FILTER 2 and SPREAD (rebuilt every frame, 768 B) and the
     Overbridge slots-14..15 side buffer (256 B). **E -2.4..-3.1 % of the CPU in every mode** (+ -0.6..-0.8 % with
     Overbridge from the side buffer). No mode logic, no epoch, no DMA.
  2. **P1, the USB area's spare bytes, keyed by the USB mode**: 17,472 B in mode 5 at high speed, mode 2 or no USB;
     4,600 B in mode 5 at full speed; **0 B in mode 6**. Receives the route tables (7.5 KB, persistent; a DDR master copy
     stays, so a USB clear costs nothing but a fallback). **E -1.5..-1.9 %**, modes with room only.
  3. **P2, mode 6 only, if the User accepts a stock USB change**: stock's Overbridge ring cut from 16 to 8 packet buffers
     frees 8,096 B in mode 6; it then takes the Overbridge receive copy (2 KB, eDMA, **E -2.5..-3.5 %**) and P1's route
     tables. Needs a DN2 measurement of how many packet buffers are ever in flight (check C1) and the User's decision.
- **A frame-stage pool (bytes shared by two stages of the same frame) saves at most 768 B**, because the only
  frame-local block is P0's knob cells; it is described (section 3.4) but not needed while P0 fits.
- **v3 (section 7, stock's SRAM by lifetime, measured in the emulator):** stock's tasks keep no scratch in SRAM, so
  no task-lifetime block exists to borrow. Two blocks of stock's pass the "stock cannot be inside its use when a frame
  runs" rule: **O**, the link's overflow buffer `0x80001000..0x80001a20` (2,592 B, dead in 1.12, every mode,
  persistent) and **F**, the DSP frame `0x80005e60..0x800068e0` (sent at the interrupt's entry, rebuilt whole at
  order 5: render's scratch at orders 1-4, 2,464 B above the header words). Borrowable: 6,720 B in mode 6,
  11,320 in mode 5 FS, 24,192 in mode 5 HS / 2. Best plan (7.5): F takes the order-4 cells, O + the tail take
  `env_out` and the live route tables, **E -3.9..-5.0 % of the CPU in every mode**, mode 6 included, with no stock
  USB change.
- **Safety**: one owner per byte range per mode and per stage, written down in one header and checked on the host; a
  canary at the lowest address of every block in a clearable area (stock's clear runs upwards [D]); poison + check in
  debug builds; a new blocking emulator step `srampool`: an SRAM write map with an allow-list per range, mode and stage
  (section 4).

## 1. Inventory: every SRAM user

### 1.1 Stock's map (the background)

The SRAM is `0x80000000..0x80010000` (64 KB, MCF54415 at 250 MHz [D: hardware.md]); stock's reset code fills it from
the image (`0x40000464..0x400004ac`): `0x80000000..0x8000f980` from `0x402fd000..`, then clears the tail
`0x8000f980..0x80010000` [D]. In 1.12 the whole initializer is zero (the 62,848 bytes at `0x402fd000..` in
`scratch/sec112/section_3_MAIN_OS.bin` are all 0) [M, file]: SRAM is stock's BSS. The stack is DDR (`0x48000000`) [D].

| range | stock's use | written when / by | lifetime |
|---|---|---|---|
| `0x80000000..0x80000200` | USB dQHs | USB setup (level 4), the controller (DMA) | (a) persistent, DMA |
| `0x80000200..0x80000ab8` | shared dTDs, stock's small variables | USB, tasks | (a) |
| `0x80001a20..0x800024dc` | DSPI reply (2,748 B), eDMA ch 28 | DMA during the link transfer; copied to `0x800053a4` at the next frame's order 5 | (a): live from one frame's send to the next frame's copy, no idle window |
| `0x80002510..0x80003a88` | DSPI staging (1,374 PUSHR longs), eDMA ch 29 | `skl_fill` at order 5; DMA reads it; **the link watchdog resumes a stalled frame from it** (stocklink `skl_wd_*`) | (a): must survive a stall, so not poolable |
| `0x80003af0..0x80005218` | MOD SETUP sources and voice copies (`0x8000487c + 153 v`), stock's tables | audio ISR (`mods_fast`), UI | (a) |
| `0x800052a0..0x800053e0` | kit pointer, voice sounds `0x800052a8`, slot tracks `0x80005308`, the DSP control block, ISR-to-main word `0x80005374` | ISR and UI | (a) |
| `0x800053a4..0x80005e60` | the previous reply's copy (2,748 B) | order 5 | (a): read by the UI and the ISR until the next copy |
| `0x80005e60..0x800068e0` | the DSP frame (2,688 B + padding); frame words written by the UI (`0x80006878` xdly, `0x80006888` fdn8) | ISR order 5; UI | (a) |
| `0x800068e4..0x80008000` | mirror rows (16 x 202 B), the block copy `0x80007670..` | `sm_fast`, stock | (a) |
| `0x80008000..0x8000db40` | **the USB area**, cleared by both USB setups (`0x40003698`, `0x400036ac`: `memclr 0x80008000, 0x5b40`) | per mode, section 2.2 | (a) within a mode; cleared at each setup |
| `0x8000db40..0x8000dd40` | real-time dTDs (cleared `0x40005816`, 512 B) | USB | (a) |
| `0x8000dd40..0x8000f8fc` | stock's live variables: VEL, PB/MW/BC/AT, KEY, the smoother cells `0x8000de60`, per-voice smoother state `0x8000dea4 + 202 v` | ISR, UI | (a). The emulator's UI snapshot (`ui800M-v014.snap`) has non-zero bytes up to `0x8000f8fc` [M, emulator]; the smoother state runs on to `0x8000f978` (section 7.2) |
| `0x8000f980..0x80010000` | **nothing** (static scan: no constant; zero in the UI snapshot) | only the reset clear | free |

### 1.2 Our code's SRAM accesses (all chunks, `waverider_code.json` 2026-12-02 + the `edits`)

Scanned: every absolute long in `chunk`, `c_chunk`, `machines_chunk`, `flt_chunk` and the 1,178 edits that lands in
SRAM, by the function that holds it [D; script in this session's scratch, `sram_field_map.classify`]. Pointer-relative
accesses (a base `lea`'d once, then offsets) are listed under the base.

| ours | SRAM touched | access | when (level / stage) | owner | class |
|---|---|---|---|---|---|
| usbfs (`usbfs_setup`, `usbfs_in_slot`, `usbfs_out_slot`, `usbfs_in_prime`) | dQHs `0x80000140/180/1c0`; IN ring `0x80009700..0x8000af80`, OUT ring `..0x8000c800`, descriptors `0x8000c800..0x8000c948` | write; the controller's DMA | level 4 (setup), ISR order 7 (IN fill), DMA always | ours, mode 5 FS | (a) for the mode's lifetime |
| stocklink (`skl_fill`, `skl_rcopy`, `skl_rxclr`, `skl_wd_*`, `skl_usbout`, `skl_mode5`) | staging `0x80002510..`, reply `0x80001a20..`, its copy `0x800053a4`, `0x800053c0`/`0x80005414` (84 B clear), mode bytes `0x80005362..68` | write (staging, copy, clear), read | ISR order 5; order 6-7 | stock's | (a) |
| modulation (`sm_fast`, `mods_fast`, `sm_snap`, `capture`, `mod_eval_pre`, `mod_wb_cell`) | mirror rows `0x800068e4..`, block copy `0x80007670..`, smoother `0x8000de60..`, `0x8000dea4 + 202 v`, MOD SETUP `0x80003af0..`, `0x8000487c..` | read-modify-write | ISR order 4-5; `sm_snap` at a note | stock's | (a) |
| matrix (`mx_eval`, `f2_prep`, `mxa_commit`, `mxa_moved`, `mx_e2_knob`, `mx_poll`, `spread.S`) | routes add into mirror-row cells (`OUT_B = 0x800068e4`), reads `0x800052a8`, `0x80005308`, `0x8000dd40..` | read-modify-write | ISR order 4; UI (commit with the interrupt off) | stock's | (a) |
| slides, sampler link (`sl_*`, `smp_mod_apply`, `smp_lfo_fix`, `smp_status`, `ms_frame`, `rt_*`) | `0x80003af0..`, `0x8000de60`, `0x8000695c`, `0x800075fc`, frame words `0x80005e82/84`, `0x80005f38` | read-modify-write | ISR order 4-5; UI | stock's | (a) |
| cue (`cue_frame`) | `0x80005374` (ISR-to-main word), reads `0x800052a0/a8`, mirror cells | write | ISR (inside `smp_mod_apply`) | stock's | (a) |
| fxswap / fdn8 / xdly UI (`dlu`, `dlt_poll`, `rvu`, `rvt_poll`, `fxs_frame`) | frame words `0x80006878`, `0x80006888`; reads `0x800069c4`, `0x80007664` | write | UI task; ISR | stock's | (a) |
| wishes (`wish_post_copy`, `wish_poll`, `wish_init`) | `0x80006868..0x800068b0` (stock's copy loop's registers), reads | write | UI | stock's | (a) |
| livectl, meter, macros, popups, presets, scope, telemetry | reads only (`0x800053a4` link copy, `0x80005308`, `0x80005e60`) or none | read | UI, ISR | stock's | — |
| Multitone stage 1 / guest | its constants `0x800001f6`, `0x80001276`, ... are the **bootstrap's** code addresses (comments and cache values); stage 1 runs before the OS's reset code, which then re-clears SRAM | — | power-on only | — | (d), never concurrent with the OS |
| SHARC `.asm` hits on `0x80000000` | SHARC address space, not ColdFire | — | — | — | — |

Our own blocks that are **hot and in DDR** (the candidates to move; MX_RAM and `.data`, sizes at `LFO_N` 3, 16 routes):

| block | size | written | read | class |
|---|---:|---|---|---|
| `env_out` (16 x 120 B; 8 live longs a voice) | 1,920 (256 live) | `mx_eval` (ENV levels, `W_X1`), `lfo_fast` (`W_OUT`, held at half rate) | `mx_eval` routes, `lfo_fast` next frame, the UI (`mx_route_level`) | (a) |
| `e2row` (16 x 101 cells; 37 used: ENV2 0-7, inserts 8-21, FILTER 2 22-35, SPREAD 36) | 3,232 (1,184 live) | every frame from SET, then the routes add | `env_step`, `mx_ins_group`, `f2_frame`, the UI's "heard" | (b) (+ the UI's 8 ENV2 cells) |
| `scratch` (the unused routes' sink, 16 x 202) | 3,232 | every unused route adds 0 | nothing | (b) garbage |
| `f2_vrow` (16 x 28) | 448 | `f2_prep`, start of `mx_eval` | the voice loop | (b) |
| route tables `tab[16][2]` + `none` (228 B each) | 7,524 (3,648 read a frame) | the UI's layout pass | every frame | (a) |
| `f2_tcell`, `ins_cell` (17 x 28 each) | 952 | UI | every frame (not in the hot list) | (a) |
| Overbridge RX half (stock's, uncached DDR `0x4E6E7100 + h << 11`) | 2,048 a period | SSI0 RX DMA | `smp_tdm` (order 2, slots 14-15), `obf_build_pair` (order 6, slots 0-13) | (b) |

## 2. Free SRAM, by mode

### 2.1 The audio frame (order of the calls in the interrupt, [D] addresses, [I] straight-line order)

| order | site | what runs | ours |
|---:|---|---|---|
| 1 | `0x40025e36..` | entry, the TX fills (mode 6: the Overbridge input) | `obf_in_loop` |
| 2 | `0x40026098` | the link hook | `smp_tdm` (RX slots 14-15) |
| 3 | `0x40027196` | MIDI performance modulators | |
| 4 | `0x400272d4` | `mod_eval`: `lfo_fast`, `mx_eval` (`f2_prep` .. `mx_ins_group`, `f2_frame`), `smp_lfo_fix` | the matrix |
| 5 | `0x400274ba`, `0x400cf7be` | the DSP frame built and sent (DSPI ch 28/29) | `skl_fill`, `skl_rcopy`, `sm_fast`, `mods_fast` |
| 6 | `0x40027998`, `0x40027a44` | mode 6's packet builder `0x40003118` | `obf_build_pair` |
| 7 | `0x400279ac..` | mode 5's USB fill | usbfs |
| 8 | `0x40027b82` | the frame count | |

The audio interrupt is level 5 (ICR 5 at `0x40025582`); the USB bottom half is level 4 (`0x40006d6e`), the USB top half
level 6 (latches USBSTS only) [D]. A level-4 clear can be interrupted by a frame; a frame is never interrupted by it.

### 2.2 The USB area per mode (corrects the first version)

[D], from the drivers' address arithmetic, not only from constants:

| range | mode 6 (Overbridge) | mode 5 HS (USB audio) | mode 5 FS (`usbfs_on`) | mode 2 / no USB |
|---|---|---|---|---|
| `0x80008000..0x80008800` | dTD pool 32 x 64 (`0x40002c7c`, counter `0x4030603c`) | dTD pool (`0x400036c0`, counter `0x4058eea4`) | same | — |
| `0x80008800..0x80008c00` | 16 dTDs (`0x40002ec2`) | 16 OUT dTDs (`0x400038ae`) | same | — |
| `0x80008c00..0x8000cb40` | **16 packet buffers x 1,012 B**: `0x400031f0..0x4000321e` in the packet builder `0x40003118` (called by the ISR at `0x40027998`, `0x40027a44`) and `0x40002f84`; counter `0x40306038` wraps at 16 | feedback 16 x 64 to `0x80009000` (`0x4000397e`); IN ring `0x80009000`, OUT ring `0x80009380` (16 x 56 each) to `0x80009700` | as HS + usbfs rings `0x80009700..0x8000c800`, descriptors to `0x8000c948` | — |
| `0x8000cb40..0x8000db40` | 16 bulk buffers x 256 B (`0x40002f14`, counter `0x40306030`) | no user [static] | no user [static] | — |
| **free** | **none** | `0x80009700..0x8000db40` = **17,472 B** | `0x8000c948..0x8000db40` = **4,600 B** | `0x80008000..0x8000db40` = 23,360 B until a setup |

16 x 1,012 = 16,192 = `0x3f40`: the ring ends exactly at `0x8000cb40` [D]. The first version's static scan counted only
literal constants and missed this computed range; the emulator's usbfs SRAM watch never ran mode 6. hotspots.md 1a and 2a
inherit the same mistake (they need "`0x80009700..` free in mode 6").

Not cleared by any USB setup: `0x8000f980..0x80010000` (1,664 B; the tail). `0x8000f8fc..0x8000f980` is **not**
free: stock's smoother state runs to `0x8000f978` (section 7.2, [M]). Why the snapshot read zeros from `0x8000f900`:
those are the smoother's cells 1704..1733 (`0x8000de60 + 4 x 1704 = 0x8000f900`), non-voice cells, zero unless
their targets are (the 0x8000f900 question, answered 2026-12-02 by the main session's reading of the smoother).

## 3. The plan

### 3.1 The ownership rule

A byte range has **one owner at a time**. "Time" has three keys:

1. **the USB mode epoch** (P1, P2): the mode and `usbfs_on`, both changed only at level 4, read once by the frame at its
   start; every stock setup clears the USB area (upwards from `0x80008000`, `0x4013419c` is an ascending `clrl (a0)+`
   loop [D]);
2. **the frame stage** (P0's transient part, section 3.4): only between calls of the same audio interrupt;
3. **never across levels**: a level-4 or task-level user cannot share bytes with a level-5 user, since the frame can
   land anywhere inside it. Event-time users (load, install, transfer) run at task level, so they share nothing with the
   frame either. This is why the UI's and the events' scratch cannot join a frame pool.

The table of owners lives in one header (`csrc/include/sram_pool.h`: range, owner, mode set, stage set, level); a host
test checks that no two owners with overlapping keys overlap in bytes, and the gate step (section 4.3) checks the
running code against the same table.

### 3.2 P0: the tail, every mode (1,664 B, no clear, no DMA)

| block | address | bytes | lifetime | E (DN2 sample share) |
|---|---|---:|---|---|
| guard + canary | `0x8000f980` | 16 | — | — |
| **A** `env_out` packed: per voice ENV1, ENV2, `W_OUT(0..2)`, `W_X1(0..2)` | `0x8000f990` | 512 | (a), all frames | 597 samples = 1.50 % -> **-1.2..-1.4 %** |
| **B** knob cells, stride 48: per voice ENV2 0-7, FILTER 2 8-21, SPREAD 22, sink 23 | `0x8000fb90` | 768 | (b), order 4 only | ENV2 0.85 % + F2 SET copy 1.09 % -> **-1.2..-1.7 %** |
| **S** Overbridge slots 14-15 side buffer (hotspots 1b) | `0x8000fe90` | 256 | written order 6, read order 2 of the next frame | 0.94 % -> -0.6..-0.8 % (mode 6) |
| UI "heard" copy of the routes popup's voice (8 cells) | `0x8000ff90` | 16 | (a) | — |
| guard | `0x8000ffa0` | 16 | — | — |
| spare | `0x8000ffb0..0x80010000` | 80 | | |

Total **A + B: E -2.4..-3.1 % in every mode**; with S, -3.0..-3.9 % in mode 6. Copy cost: none. A is laid out there
permanently (no DDR shadow, no per-frame copy: the 12-01 lesson); B is rebuilt every frame from the same sources as today
(the tables' `e2w`, `f2_vrow` or the cells directly), so it only replaces cold DDR stores with SRAM stores.

What each needs in the code [I, from matrix.c]:

- **A**: the routes read their source relative to the voice's 32-byte `eo` row (`MX_SRCB eo`, as `DN2_ROUTE8` already
  does); `lfo_fast` keeps a row pointer in place of `movea.l mx_kof,%fp` (+2 instructions an LFO step, 48 a frame,
  ~0.01 % [E]); `mx_kof` and `src_of`'s `LFO_OUT(0)` dependency go; `mxlayout.py` and the host tests learn the layout;
  `mx_zero`'s keep of `W_OUT` moves with it. Trusted only after `mx_loaded` (the tail, like MX_RAM, outlives a restart).
- **B**: today a route's cell is one offset from the voice's **mirror row** (stride 202), so ENV2/insert/FILTER 2 cells
  must share that stride, which does not fit the tail (16 x 202 = 3,232 B). So each table's routes are sorted into two
  groups, stock destinations first, then ours, with one base switch between them (`a3 = OUT_B + 202 v` then
  `a3 = B + 48 v`): one instruction a table, not a route (the per-route cost is what sank `DN2_ROUTE8`). The insert cells
  (8-21 today) stay in DDR at the same stride 48 (a 768-byte DDR row block, same offsets from the B base, since addresses
  wrap modulo 2^32): they are written for 2 voices a frame and not in the hot list. `none_cell` becomes cell 23 of the
  voice's own B row; MX_RAM's 3,232-byte `scratch` and the 3,232-byte `e2row` go (6.3 KB of DDR freed).
  `f2_prep` writes cells 8-21 of B directly, so the 7 copies a voice from `f2_vrow` go too (`f2_vrow` itself goes).
- **S**: hotspots 1b (the builder reads slots 8-15 in its second movem and keeps 14-15; `smp_tdm` uses the buffer for the
  rows the builder covered, by a row mask). Same output; checked by `check_stocklink.py` obbuild plus a link test.
- All three keep their output bit for bit: host (`test_matrix_c.py`), emulator frame A/B (`emu_modframe_ab.py`-style),
  `stockout` unchanged (no SHARC change).

### 3.3 P1: the USB area's spare bytes, keyed by mode (route tables)

| mode | P1 range | bytes | gets |
|---|---|---:|---|
| 5 HS, 2, no USB | `0x80009700..0x8000db40` | 17,472 | route tables `tab[16][2]` + `none` (7,524 B) at `0x80009710` |
| 5 FS (`usbfs_on`) | `0x8000c948..0x8000db40` | 4,600 | nothing (the tables do not fit) |
| 6 | — | 0 | nothing (P2 if the User accepts it) |

- **The DDR tables stay the master** (the UI's layout pass writes them as today) and the UI also writes the SRAM copy;
  the frame reads `tabs = (canary armed && the mode allows P1) ? SRAM : DDR`, one load and one compare at the frame's
  start. Copy cost: at a layout (rare, already a UI-pass event) and once after each USB setup (7.5 KB, ~10-20 us [E]),
  never per frame. A clear never pauses the modulation: the frame just reads DDR until the copy is re-armed.
- **Arming without a race** (the copy runs at task level, a level-4 setup can clear in the middle of it): the UI first
  writes a "copying" marker at the block's lowest word, copies, then with the interrupt off (`mx_irq_off`, which masks
  level 4 too) checks that the marker is still there and replaces it with the armed magic. A clear runs upwards, so a
  clear during the copy has zeroed the marker; a clear after arming zeroes the magic before anything else [D for the
  clear's direction, I for the rest].
- **usbfs' own setup clears only `0x80008000..0x80009700`**: usbfs must disarm P1 (zero the magic) at level 4 when it
  sets `usbfs_on`, before priming its rings. One store in `fs_speed`.
- The tables hold no address of their own; their cell offsets are relative to the mirror rows and B (both fixed), so a
  move between homes needs no relocation and no epoch.
- E: 823 samples = 2.06 % today -> **-1.5..-1.9 %** where P1 has room; 0 in modes 5 FS and 6.

### 3.4 The frame-stage pool (only if P0 overflows)

Inside one audio interrupt, B is live at order 4 only, S from order 6 to the next frame's order 2, C (the receive copy,
P2) from its DMA start to order 6. B can share bytes with C if C's DMA is started after `mx_eval` (C then loses
`smp_tdm`'s share, which S covers instead). Saving: 768 B. P0 fits A + B + S, so this pool is not needed; it is the
fallback if a later block (for example the inserts' cells) wants the tail. Rule: no DMA outlives the interrupt that
started it (the reader waits for DONE; a DONE check at the frame count when there is no reader).

Rejected pool partners, with the reason:
- the DSPI staging (5.5 KB, idle between the transfer's end and the next `skl_fill` in the normal case): the link
  watchdog resumes a stalled frame from it, so it must survive a frame; and its reader is a DMA;
- the DSPI reply: live from one send to the next frame's copy;
- the USB rings: DMA for the mode's whole lifetime (they are the mode pool already);
- UI-pass and event scratch: task level (section 3.1, key 3).

### 3.5 P2: Overbridge mode (the User decides)

Mode 6 has no spare byte in the USB area, because stock's ring has 16 packet buffers of 1,012 B (one is filled per
period, so a buffer is reused after 16 periods = 10.7 ms). If at most a few are ever primed at once (check C1), the ring
can be cut to 8 (two immediates: `moveq #15` at `0x40002f90` and `0x400031f6`, the counter `0x40306038`; the completion
side must be read first [O]), which frees `0x8000ab20..0x8000cb40` (8,096 B) in mode 6. That holds C (the receive half
copied by eDMA, 2,048 B: hotspots 1a, **E -2.5..-3.5 %**) and P1's route tables (7,524 B does not fit beside C: either C
+ the live half of the tables, 3,648 B, by publishing the live table into SRAM at each flip, or the tables alone).
Risk: a stock USB change (a buffer reused while the controller still reads it = clicks in the Overbridge stream, not a
brick [I]), and C adds a DMA channel the harness has no model for. **Not recommended before P0 and P1 are measured.**

### 3.6 Freed bytes, summary

| | today | with P0 + P1 |
|---|---|---|
| SRAM used by our hot data | 0 | P0 1,584 of 1,664 B (all modes); P1 7,524 of 17,472 B (modes 5 HS / 2) |
| DDR freed | — | `scratch` 3,232 + `e2row` 3,232 - insert rows 768 + `f2_vrow` 448 + `env_out` 1,920 = **~8.0 KB of MX_RAM/.data** |
| expected CPU (E) | — | every mode -2.4..-3.1 %; mode 6 another -0.6..-0.8 % (S); modes 5 HS / 2 another -1.5..-1.9 % (P1) |
| mode 6 worst case (the profiled one) | 88 % | **E ~ -3.0..-3.9 %** with P0 + S; -5.5..-7.4 % more would need P2 |

## 4. Safety

### 4.1 Interrupt nesting

- P0 is written only by the audio interrupt (level 5: A, B, S) and by the UI with the interrupt off (`mxa_commit`'s
  existing window, for A's first-route words after a layout). No level-6/7 handler of ours touches SRAM (`prof_isr`'s
  buffers are DDR) [I]. No DMA points into the tail [D static; O runtime, check C2].
- P1 is written by the UI (copy, then arm with the interrupt off) and cleared by stock's setups and usbfs (level 4);
  read by the frame only when armed. The frame reads the mode and the magic once at its start; level 4 cannot change
  them during the frame.
- The open point from the first version stays for usbfs: that no primed OUT dTD can still land in a ring slot after
  `usbfs_on` drops (the bus reset handler `0x40006dba` flushes every endpoint [D]); P1's magic is zeroed when `usbfs_on`
  is set, so P1 is not in use while the rings are, but the reverse switch (FS -> HS) must also find the rings flushed
  before the UI re-arms. The re-arm waits for a stock setup's clear (it follows every mode entry), which comes after the
  flush [I, O].

### 4.2 Debug guard (`DN2_SRAM_GUARD=1`, test builds only)

- Guard words at both ends of P0 and P1 (a magic each, 16 B), checked once a UI pass; a mismatch counts in a telemetry
  word and freezes the block's use (the frame falls back to DDR for P1; for P0 a counter only).
- Poison for the transient B: at the end of order 4 the frame fills B with `0xDEAD` cells; at the start of the next
  order 4 it checks they are still poison before rebuilding. Anything that wrote B between two frames is counted, with
  the first bad address. Cost ~192 stores a frame (~0.1 % [E]), test builds only.
- P1: the copy's checksum is kept with the magic; the UI pass checks it at low rate (one table a pass).

### 4.3 Gate step `srampool` (proposal; blocking, not a feature step)

`rammap` and the RAM guard do not cover SRAM. The step runs the emulator's existing walks (boot from reset, `machines`,
`engine`, the UI fuzz, the usbfs mode-5 FS stream of `emu_usb_fs.py`, and mode 6 under the `overbridge` harness where it
streams) with a write hook on `0x80008000..0x8000db40` and `0x8000f980..0x80010000` (all write widths, the CPU and the
eDMA model), recording `(pc, address, width, mode, usbfs_on, audio-ISR order, interrupt level)`. Allowed:

| range | writer (pc range or symbol) | when |
|---|---|---|
| the whole USB area (driver pc ranges below approximate [I]) | reset copy/clear `0x4000047c..0x400004ac`; stock's clear `0x4013419c` called from `0x40003698`, `0x400036ac` | any |
| `0x80008000..0x8000cb40` + bulk | mode 6 driver `0x40002c7c..0x40003300` | mode 6 |
| `0x80008000..0x80009700` | mode 5 driver `0x400036c0..0x40003e00` | mode 5 |
| `0x80009700..0x8000c948` | usbfs (`usbfs_*`) | `usbfs_on` |
| P1 | the UI's table copier, the arm (interrupt off), usbfs' disarm | mode allows P1 / disarm any |
| P0 A | `mx_eval`, `lfo_fast` (order 4), `mxa_commit` (interrupt off), `mx_zero` | — |
| P0 B | `mx_eval`, `f2_prep`, `mx_ins_cells` (order 4 only) | — |
| P0 S | `obf_build_pair` (order 6) | mode 6 |

Anything else fails the step with its pc and address. A second check: a read of B in a frame before its first write in
that frame (a stale read) fails too. The exact pc ranges come from the symbol map at build time, not by hand. The usbfs
SRAM watch in `emu_usb_fs.py` is the template; C needs the eDMA model `cpu-dma.md` describes before it can be gated.

## 5. Order of work

1. DN2 checks C0-C6 (read-only, below). The emulator's `srampool` step written first (it gates everything after).
2. P0: A, then B (with the two-group table), then S. Host and emulator bit-identity, then one DN2 profile A/B (mode 6 and
   mode 5 HS).
3. P1 (route tables) with the arm protocol; DN2 A/B in mode 5 HS.
4. P2 only if the User wants more in mode 6 and C1 shows the ring can be cut.

## 6. Read-only DN2 checks (the coordinator runs them; PEEK only, nothing written)

PEEK reads `0x80000000..0x80010000` (148 B a read, 8 reads a request; `dn2test shell -c "peek ADDR LEN"` or
`TestChannel.peek_any`). "Zero" is evidence, not proof (a writer of zeros or a rare writer is not seen).

| id | state | read | proves / decides |
|---|---|---|---|
| C0 | every check | mode word `0x4058f2a8`, entry `0x4058f2a4`, `usbfs_on` (address from the build's `waverider_code.json`) | which mode a sweep belongs to |
| C1 | **mode 6, Overbridge streaming** (DAW playing, plugin open, a pattern with LFOs) | the first byte of each packet buffer `0x80008c00 + 1012 n` (n 0..15; expected 7); the 48 dTDs `0x80008000..0x80008c00` (3 KB, 21 reads) 20 times over ~1 min: per sweep, how many dTDs that point into `0x80008c00..0x8000cb40` are active (token bit 7); `0x40306038`, `0x4030603c` (the counters) | that mode 6 uses the ring (corrects the first version on the DN2), and **the most packet buffers ever in flight: decides P2** |
| C2 | mode 6 streaming; mode 5 HS streaming; mode 5 FS (jank) streaming; mode 2; USB unplugged; after a +Drive sample load, a project load, a sample record | `0x8000f8fc..0x80010000` (1,796 B, 13 reads) | **P0's home in all modes** (expected zero); whether the 132 B below `0x8000f980` are free too |
| C3 | mode 5 HS streaming | `0x80009700..0x8000db40` (17,472 B, 119 reads) | **P1's home in mode 5 HS** (expected zero) |
| C4 | mode 5 FS (jank) streaming | `0x8000c948..0x8000db40` and the usbfs rings' bounds | P1's room in FS (expected zero above `0x8000c948`) |
| C5 | transitions: mode 6 -> plug jank (5 FS) -> unplug -> plug the computer (5 HS) | C0, then `0x80009700..0x8000db40` after each step | the order of mode, `usbfs_on` and the clears that 3.3 and 4.1 assume |
| C6 | mode 6 streaming | `0x8000cb40..0x8000db40` (bulk ring) twice | whether all 16 bulk buffers are used (a second P2 candidate, 4 KB) |

Not readable by PEEK: the interrupt levels (from the disassembly, section 2.1) and the eDMA TCDs (peripherals are
refused). Whether `smp_tdm` and the builder read the same RX half in one period (`fp@(-56)`) is a code/emulator question.

## 7. Stock SRAM by lifetime (2026-12-02, v3)

The User's question: "identify all fast RAM that is only used for the duration of the task and that can be reused" by
the audio render. Sections 1-6 classified our users, the USB area and the tail; this section classifies **all of stock
1.12's SRAM** by who touches it, at which level, and for how long, and re-plans the pools from it.

### 7.1 How it was measured

- **[D] static**: every SRAM constant (absolute operand or immediate `0x8000xxxx`) in `scratch/dup-study/stock112.dis`,
  by function (nearest direct-call target) and by reachability from the audio interrupt `0x40025e36` through direct
  calls: 652 references, 479 functions reachable from the interrupt. Computed ranges were read in the code (memcpy,
  loops); listed in 7.2 with the sites.
- **[M] emulator**: stock 1.12 (no build installed) under a read **and** write watch of `0x80000000..0x80010000` (a
  `sitecustomize` over Unicorn, the template of `scripts/emulib/writemap.py`): every access tagged with its context
  (inside the audio interrupt = between `0x40025e36` and its `rte` at `0x40027bc6`; otherwise the CPU's interrupt mask:
  T0 task, T7 task with interrupts masked; D = the emulator's DMA models) and its frame number. Per byte it keeps who
  wrote it last and in which frame, so every read is classed: a task value read in a later frame (**TT**: a task's
  value lived across a frame), the interrupt's own value from an earlier frame (**AA**: persistent) or from the same
  frame (**AAs**: frame-local), task-to-interrupt (**TA**) and back (**AT**). Per byte also: in how many frames it was
  written (a buffer rebuilt every frame is written in every frame). Runs on the farm (1 CPU each, peak 2.2 GiB, nice
  19), from the stock-booted `ui1200M` with the interrupt at its rate (one frame every 75,000 instructions):
  **idle** 813 frames; **play** (PLAY, three TRIG notes held 5 M each, STOP) 1,086 frames, twice; **walk** (the
  `stock_ram_map.py` random walk, seed 3, 40 steps: pages, YES/NO, FUNC menus, trigs, PLAY, KEYBOARD, encoders)
  4,048 frames, the DSP link active in 2,548 of them; **boot** from reset (`emu_boot_check.py`, 700 M instructions,
  no audio frame in that harness).
- **Not reached by the emulator** (so [D] only): the DSPI transfer itself (the emulator's DSPI status bit 28 reads 0,
  so stock skips the staging fill and the DMA; the reply copy did run in the walk), USB streaming in any mode (the
  USB rig of `emu_usb_stall.py` sets up but does not stream; the USB area stays as section 2.2 read it), project and
  sample loads (`emu_project_load.py` calls the deserialiser on DDR only; the +Drive bounce buffer is DDR), OS upgrade
  (the updater is another section; the OS's reset code clears SRAM again afterwards). Our build was not run under the
  watch (no built image of `main` at hand); our own accesses are section 1.2's [D].

**The main finding [M]: stock's tasks barely touch SRAM.** Over the walk, the only task-level (T0/T7) accesses are
the kit/sound sync writing smoother targets (`0x4002585a`, `0x400258da`, in `0x80003ae0..0x800047c0`) and the
control words `0x80005200..0x800053c0` (kit pointer, ISR-to-main words, the DSP command words at `0x80005380..a0`,
`0x400d806a` with interrupts masked). Everything else is the audio interrupt's own state, the DSP link's DMA buffers,
or USB. **There is no stock "task scratch" in SRAM** (no decode, file, display or SysEx buffer lives there; those are
DDR): the User's idea finds no task-lifetime block. What it does find is one **dead** buffer and one **frame-stage**
buffer of the interrupt itself (7.3).

### 7.2 The map

Lifetime: (a) persistent; (b) scratch of one frame (rebuilt each frame); (c) only during an event (boot, USB setup);
(d) dead (no user in 1.12). "Borrowable" = render (order 4, level 5) may use it.

| range | size | owner (sites) | level | lifetime | borrowable | tag |
|---|---:|---|---|---|---|---|
| `0x80000000..0x80000200` | 512 | USB dQHs; set up at boot and each USB setup (`0x4000558c`, clear `0x4013419c`); the controller's DMA | T0, L4, DMA | (a) while USB | no | D, M boot |
| `0x80000200..0x80000b00` | 2,304 | shared dTDs (`0x40005560`; 4 x 64 B at `0x80000a00` by `0x400054fa`) | T0, L4, DMA | (a) while USB | no | D, M boot |
| `0x80000b00..0x80000c00` | 256 | no reference; never written after reset (boot, idle, play, walk) | — | (d)? | small; only after check D4 | D, M |
| `0x80000c00..0x80001000` | 1,024 | a 1 KB USB send ring (`0x400053d4`, index `0x403062a0`, sent by `0x40005354` while ENDPTCTRL2 is on; callers `0x400ce144`, `0x400ce304`) | task, L4, DMA | (a) while USB | no | D |
| **`0x80001000..0x80001a20`** | **2,592** | the link send's **overflow** source (DSPI0, eDMA ch 15: `0x400cf7f8`, called only at `0x400cf980` when the frame is longer than 2,800 B; both callers pass 2,688 (`0x40025e9a`, `0x400d1146`), the boot 2,748) | — | **(d) dead in 1.12** | **yes, persistent, every mode** | D; M: never written after reset in all four runs |
| `0x80001a20..0x800024dc` | 2,748 | the DSP reply (eDMA ch 28 during the transfer); copied at the next interrupt entry (`0x400cf956`); read by `0x400cfbf4` (task) | DMA, ISR entry | (a) send to next copy | no | D; M walk (copy reads) |
| `0x800024dc..0x80002510` | 52 | no reference, untouched | — | (d)? | too small | D, M |
| `0x80002510..0x80003a88` | 5,496 | DSPI staging (PUSHR longs, eDMA ch 29), filled from the frame at the interrupt's entry; the link watchdog resumes from it | ISR entry, DMA | (a) | no (section 3.4) | D |
| `0x80003a88..0x80003ae0` | 88 | no reference, untouched | — | (d)? | too small | D, M |
| `0x80003ae0..0x80005200` | 5,920 | the smoother's targets (1,734 words read by `0x400db28e` every frame, then 2,448 B copied from `+3,468`) = MOD SETUP sources and voice copies (`0x8000487c + 153 v`) | written T0 (kit/sound sync) and ISR (note-on copies `0x40134770`); read ISR every frame | (a) | no | M (AA, TA) |
| `0x80005200..0x800053a4` | 420 | control words: kit pointer `0x800052a0`, voice sounds `0x800052a8`, slot tracks `0x80005308`, USB-in flags `0x80005362..68`, ISR-to-main `0x80005374/78`, DSP command words `0x80005380..a0` | T0, T7, ISR | (a) | no | M |
| `0x800053a4..0x80005e60` | 2,748 | the reply's copy: written at each interrupt entry; read by stock's `0x40025350` (task, rare) and our UI (livectl, meter, telemetry) | ISR entry; tasks | (a) entry to next entry | no (task readers) | M (walk: written every linked frame, no stock read seen) |
| **`0x80005e60..0x800068e0`** | **2,688** | **the DSP frame**: built at order 5 (`0x4002748a..0x4002767c` + memcpy), **every byte written in every frame except the word `0x80005e8a`** (never written: 0 since reset); read only by the **send at the next interrupt's entry** (`0x40025e9e` -> `0x400cf922` copies it into the staging; DMA reads the staging, not the frame) | ISR order 5 (write), ISR entry (read) | **(b)**: dead from the send to the next build | **yes: render's scratch at orders 1-4, every mode** (7.3) | M play2 (2,686 of 2,688 B written in all 1,086 frames; no task access in any run); D (reader) |
| `0x800068e0..0x80008000` | 5,920 | the mirror rows: rebuilt every frame by stock's smoother (`0x4002717e` -> `0x400db28e`: 1,734 words to `0x800068e4..`, then 2,448 B to `0x80007670..`), read at order 3 (`0x400db390`), 4 (`mod_eval`) and 5 (the build) | ISR only | (b), live orders 3-5 | no (render's own output; our matrix adds into it) | M (every byte written every frame; AAs) |
| `0x80008000..0x8000db40` | 23,360 | the USB area, per mode (section 2.2) | L4 setup + clear, ISR order 6-7, DMA | (c)+(a): cleared at each setup, then per mode | per mode (P1, P2) | D (section 2.2); M: untouched without USB |
| `0x8000db40..0x8000dd40` | 512 | real-time dTDs (cleared `0x40005816`) | L4, DMA | (a) while USB | no | D, M boot |
| `0x8000dd40..0x8000de60` | 288 | per-track live MIDI values (VEL, PB/MW/BC/AT, KEY), written by the MIDI handlers (`0x40025bf6..0x40025d7c`, task), read by the interrupt (`0x400db390`) | task, ISR | (a) | no | D, M |
| `0x8000de60..0x8000f978` | 6,936 | the smoother's state, 1,734 x 4 B (`0x400db28e`, `0x400daffc`) | ISR only | (a) every frame (AA) | no | M |
| `0x8000f978..0x8000f980` | 8 | untouched | — | — | (pad) | M |
| `0x8000f980..0x80010000` | 1,664 | nothing after the reset clear | — | free | yes (P0) | D, M |

Corrections to sections 1-6:
- **`0x8000f8fc..0x8000f980` is stock's** (the smoother state runs to `0x8000f978`, written and read every frame)
  [M]. The UI snapshot showed zeros there because the smoothed values were zero. Check C2's second question is
  answered: not free.
- The mirror rows are not "persistent": they are rebuilt from the targets every frame [M]. Nothing changes for us
  (render writes them inside the same frame).
- The previous reply's copy is read by stock's tasks only rarely (`0x40025350`; no read in the walk) [M]; our UI
  reads it, so it stays (a).

Totals of stock's SRAM by class (bytes, of 65,536): persistent interrupt and control state 13,564 (smoother state,
targets, control words, live MIDI); link DMA buffers 10,992 (reply, its copy, staging); frame-stage 8,608 (DSP frame
2,688 + mirror rows 5,920); USB 27,712 (the area 23,360, dQH and dTDs 2,816, the ring 1,024, RT dTDs 512; per mode, section
2.2); dead 2,592 (+ 396 B in three gaps); free tail 1,664.

### 7.3 What render can borrow, by the rule "stock cannot be inside its use when a frame runs"

The audio interrupt preempts every task at any instruction, so a task-level user can never share with render. In
stock there is no such user to share with (7.1). Two blocks pass the rule besides section 3's:

**O, the overflow buffer, `0x80001000..0x80001a20` (2,592 B, every mode, persistent).** Its only writer, `0x400cf7f8`,
runs only for a link frame longer than 2,800 B; stock sends 2,688 (the interrupt and the service push) and 2,748 (the
boot) [D]. No write after the reset clear in any run [M]. No code of ours names it (grep of `csrc`, `src/dnfw`,
`scripts`: only the bootstrap's and the SHARC's address spaces use `0x80001xxx` constants) [D]. It is not in the USB
area, so no USB setup clears it, and no DMA points there unless `0x400cf7f8` runs. Render can keep **persistent**
data there, like the tail. Risk: a future upstream frame longer than 2,800 B would make the link DMA read it (then the
frame's tail would carry our bytes to the SHARC). Guard: a host check in the build that the two `pea 0xa80` at
`0x40025e9a`/`0x400d1146` are unchanged and every call of `0x400cf922` passes at most 2,800, plus a canary.

**F, the DSP frame, `0x80005e60..0x800068e0` (2,688 B, every mode, frame-stage).** Order of one interrupt [D]: entry
`0x40025e9e` sends the frame the previous interrupt built (CPU copy into the staging) -> order 3 smoother -> **order 4
`mod_eval` (render)** -> **order 5 build: every byte rewritten** (`0x4002748a..0x4002767c`) -> `rte`. So between the
send and the build the frame holds nothing anyone needs, and render at order 4 can use it as scratch. Why tasks are
safe: a task never sees the scratch, because the interrupt never returns before order 5 has rewritten every byte; a
UI write of a frame word between interrupts (our xdly/fdn8 type words) is sent at the next entry, before render
touches the frame, exactly as today. A skipped push (DSPI busy) loses that frame, as stock does. Conditions:
1. **Word `0x80005e8a`** is never written by the build (it is 0 from reset) [M, D]: render must leave it 0, or start
   its scratch above it.
2. **Our interrupt code that reads the frame between order 4 and the build** (slides' TEMPO, word 108 =
   `0x80005f38`, `slide.c`; the sampler's track words 1..16, `slice.c` `CTL_FRAME[1 + v]`; `rectrig.c`; `fxs_frame`)
   would read render's scratch. Simplest: the scratch is **`0x80005f40..0x800068e0` (2,464 B)**, above the header
   words 0..111 that these read [D for the words named; I that there are no others: the gate step proves it].
   As built, render's rows start at **`0x80005f50`**: the `srampool` step found that the build does not rewrite
   the word `0x80005f40` in most frames [M, emulator], so render leaves it alone (section 7.7).
3. Level 6/7 handlers of ours do not touch the frame [I] (`prof_isr` is DDR).
4. `stockout` and the link tests are untouched: the bytes sent are the build's, unchanged [I].

Not borrowable, with the reason: the mirror rows (live orders 3-5, render's own output), the staging and the reply
(DMA during the transfer; the watchdog resumes from the staging), the reply copy (our UI reads it between frames),
the smoother state and targets (persistent, every frame), the USB dQH/dTDs/ring (DMA while USB), the gaps of 52 and
88 B (too small to be worth a canary), `0x80000b00..0x80000c00` (256 B inside the USB block: only after check D4).

### 7.4 Bytes render can borrow, per mode

| mode | persistent: tail P0 + O | frame-stage F (orders 1-4) | mode-keyed P1 (section 3.3) | total |
|---|---:|---:|---:|---:|
| 6 (Overbridge) | 1,664 + 2,592 = 4,256 | 2,464 | 0 | **6,720** |
| 5 FS (`usbfs_on`) | 4,256 | 2,464 | 4,600 | **11,320** |
| 5 HS, 2, no USB | 4,256 | 2,464 | 17,472 | **24,192** |

(P2, the cut Overbridge ring, would add 8,096 in mode 6; the User decides, section 3.5.)

### 7.5 The best plan (replaces section 3.2's B placement and section 3.3's mode limit)

Hot DDR data, ranked by the DN2 sample share (`worktrees/cpuhot-scratch/hotspots.md`, 1 % = 398.7 samples), placed
by lifetime:

| block | bytes | lifetime | goes to | E saving (sample share) |
|---|---:|---|---|---|
| route tables, the live half (16 x 228) | 3,648 | (a), rewritten at a layout | **O** (9 tables, 2,052) + **P0** (7 tables, 1,596) | 2.06 % today -> **-1.5..-1.9 %, now in every mode** (mode 6 included) |
| ENV2 / FILTER 2 / SPREAD knob cells B (stride 48) + the insert cells (8-21, stride 48) | 768 + 768 | (b), order 4 | **F** | ENV2 0.85 + F2 SET 1.09 -> **-1.2..-1.7 %** |
| `f2_vrow` | 448 | (b), order 4 | **F** | inside the line above |
| `env_out` packed (A) | 512 | (a) | **O** | 1.50 % -> **-1.2..-1.4 %** |
| Overbridge slots 14-15 side buffer (S) | 256 | written order 6, read order 2 next frame | no room left in P0/O; stays DDR (or P1 where it exists) | (-0.6..-0.8 %, mode 6, deferred) |
| Overbridge receive copy (C, eDMA) | 2,048 | entry to order 6 | not F (live at order 5-6); O only instead of the tables; or P2 | (-2.5..-3.5 %, mode 6, deferred: DMA) |

Layout: O = guard 16 + A 512 + 9 tables 2,052 = 2,580 of 2,592; P0 = guard 16 + 7 tables 1,596 + guard 16 = 1,628
of 1,664 (36 spare); F = `0x80005f40`: B 768 + insert cells 768 + `f2_vrow` 448 = 1,984 of 2,464 (480 spare). A table
pointer per voice (`tab_of[v]`) picks O or P0, so the tables need not be contiguous; the UI's layout pass writes the
inactive DDR half as today, then, with the interrupt off (`mxa_commit`'s window), copies the 16 new tables into
O/P0 (3,648 B, ~4-8 us [E]) and flips. **E for mode 6: -3.9..-5.0 % of the CPU** (A + B + tables), against
-3.0..-3.9 % for section 3's P0 + S; every mode gets the same, and P1 (modes 5 HS / 2) is then free for other data.
The order of work stays section 5's, with F replacing P0's B and the tables moving from P1 to O + P0.

Safety additions to section 4: the `srampool` step's allow-list gains O (render, the UI's copier with the interrupt
off) and F (render only, orders 1-4 of the interrupt; **any read of F between render's first write and the build
by any other code fails**, which proves condition 2 above on our real code; any write to F outside orders 1-5 fails;
word `0x80005e8a` must read 0 at the build). Debug builds poison F at the end of order 4 and the build overwrites it,
so a stale-scratch reader shows as a `stockout` difference at once.

### 7.6 Read-only DN2 checks for this section (PEEK only)

| id | state | read | proves |
|---|---|---|---|
| D1 | mode 6 streaming; mode 5 HS and FS streaming; after a project load, a sample load, a sample record; right after power-on | `0x80001000..0x80001a20` (2,592 B, 18 reads) | O is never written on the unit (expected all 0) |
| D2 | the same states | `0x80005e8a` (2 B) | the frame word the build never writes is 0 everywhere |
| D3 | mode 6 streaming | `0x8000f960..0x80010000` | the smoother's last words (`..0x8000f978`) non-zero while voices play, the tail zero (with C2) |
| D4 | the same states as D1 | `0x80000b00..0x80000c00`, `0x800024dc..0x80002510`, `0x80003a88..0x80003ae0` | the three gaps are unused (expected 0) |
| D5 | mode 6 streaming, 20 sweeps | `0x80005e60..0x800068e0` twice in one request | sanity only: the frame is a built frame whenever a task reads it (expected consistent header words); the scratch window itself cannot be seen by PEEK |

Scratch of this study (the watch module, the runs' JSONL, on the farm) was removed
after the numbers above were taken.

### 7.7 As built (2026-12-02, claude/sram-p0 code 4863a85d; `csrc/include/sram_pool.h`)

Section 7.5's plan with two changes: F starts at `0x80005f50`, not `0x80005f40`, and `f2_vrow` is gone (FILTER 2's SET
is written straight into each voice's knob row by `f2_prep`, the routes then added there).

| block | where | bytes | holds |
|---|---|---:|---|
| O guard | `0x80001000` | 16 | `SP_GUARD` ('SRMP') x 4 |
| O env_out | `0x80001010` | 512 | 16 voices x 32 B (two cache lines a voice): ENV1, ENV2, each LFO's W_OUT and W_X1 |
| O live tables | `0x80001210` | 2,052 | tracks 0..8, 9 x 228 B (`struct mx_tab`, 12-byte routes) |
| O spare | `0x80001a1c..0x80001a20` | 4 | |
| P0 guard | `0x8000f980` | 16 | `SP_GUARD` x 4 |
| P0 live tables | `0x8000f990` | 1,596 | tracks 9..15, 7 x 228 B |
| P0 spare, guard, spare | `0x8000ffcc`, `0x8000ffd0`, `0x8000ffe0` | 4 + 16 + 32 | the second guard at `0x8000ffd0` |
| F word left alone | `0x80005f40..0x80005f50` | 16 | stock's build does not rewrite `0x80005f40` in every frame (the `srampool` step) |
| F knob rows (B) | `0x80005f50..0x80006450` | 1,280 | 16 voices x 80 B (40 cells): ENV2's knobs 0..7, the inserts' 8..21, FILTER 2's 22..35, SPREAD 36, the unused routes' sink 37, 2 spare |
| F spare | `0x80006450..0x800068e0` | 1,168 | |

- O and P0 are persistent and ours alone; the master route tables stay in DDR (`struct mx_state`), the commit window
  (every interrupt masked) copies a track's table to its SRAM slot as it makes it live. Both are trusted only once
  this load's first UI pass laid them out (`mx_loaded`).
- F's rows are the frame's scratch: written by `mx_eval` (order 4) and `f2_prep` / `f2_frame`, rewritten by stock's
  build (order 5) before the interrupt returns. Nobody else may read them: the UI gets ENV2's cells of the voice it
  watches through a copy the frame leaves (`mx_e2_knob` names the voice, `mx_hv`; the frame copies its 8 cells into
  `mx_heard`, `mx_heard_v`). A route's cell into a knob row is its byte offset in the row - `SP_BK0` (0x400:
  negative), so the frame tells it from a mirror-row cell by the sign.
- The emulator harnesses read the rows where they are valid: `emu_f2_seq.py` copies them at each `f2_frame` entry,
  `emu_insframe_ab.py` / `emu_route8_ab.py` / `emu_mx_lines.py` after a `mod_eval` call (no interrupt, so no build
  over them), `emu_line_redraw.py` through `mx_heard` (`scripts/emulib/mxlayout.py` `KROW_SRAM`, `KROW_CELLS`).
- Checked by the gate's `srampool` step (`scripts/emu_srampool.py`, `scripts/emulib/srampool.py`: O and P0 touched by
  our code and stock's reset copy only; F scratch never read outside render and rewritten before the `rte`) and the
  build's `scripts/check_sram_pool.py` (the two `pea 0xa80` sites and every caller of the link send).
- Measured on the DN2 (2026-12-02, Overbridge mode, `worktrees/sramab/NOTE.md`): -10.95 % of the CPU (busy 90.55 ->
  79.60, A-to-A noise 0.10) against main 2a222cde.
