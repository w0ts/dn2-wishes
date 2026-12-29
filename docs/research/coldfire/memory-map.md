# The MAIN OS memory map

Where the code, its constants, and its runtime state live in the ColdFire V4e
address space, reconstructed from the startup routine and the cross-references.
A visual explorer of this is an Artifact with a version selector (link in the
project notes); this is the written record.

**Two builds are mapped: 1.11 (the target — what the device runs) and 1.10E
(kept for comparison).** Every address moves on a relink, so nothing is shared
between them: each column below was measured from its own image. Never carry an
address from one release to another — the parameter table alone moved ~90 KB.

## The image versus runtime RAM — the distinction that matters

The MAIN OS section is loaded at `0x40000400` and holds **code, read-only data,
and the initializers for RAM** — it is not where the running firmware keeps its
mutable state. The startup code makes this explicit: it copies a region of the
image to external SDRAM and clears BSS there before entering `main`.

**There are two runtime data regions, not one.** An earlier version of this
document said "runtime data lives at `0x80000000`, not in the image". That is
true of the initialized `.data` — about 64 KB — and wrong about everything else.
`0x4000053e` calls the copy routine and *then* the BSS clear, and the BSS clear
covers **~100 MB immediately after the image**, in the same `0x40000000` SDRAM
space:

```
400004ba:  moveal #0x402fc000,%a0    ; BSS start  (1.10E: 0x402e2000)
400004c0:  movel  #0x466b74d0,%d1    ; BSS end    (1.10E: 0x464f47d0)
400004c6:  subl   %a0,%d1 ; asrl #4,%d1
400004d2:  moveml %d4-%d7,%a0@       ; zero 16 B at a time, d4-d7 cleared
```

| Build | BSS start | BSS end | Size |
|---|---|---|---|
| 1.10E | `0x402e2000` | `0x464f47d0` | 102,836,176 B |
| 1.11 | `0x402fc000` | `0x466b74d0` | 104,576,208 B |

BSS starts at exactly the address this map calls the ".data initializer block 1"
— not a contradiction, but an ordering: the copy routine consumes that image tail
into `0x80000000` first, and the clear routine then recycles it as the first
bytes of BSS. A second, independent reason those trailing bytes are not free cave
space.

**The top of SDRAM is `0x48000000`, and 25.3 MB above BSS is unclaimed.**
Measured 2026-09-12, answering the gating question in `docs/plans/ideas-backlog.md`
§6. The C runtime's first instruction sets the stack pointer:

```
400004f2:  moveal #0x48000000,%sp     ; before the .data copy and BSS clear
```

Stacks descend on ColdFire, so that pins the top of usable RAM: SDRAM spans
`0x40000000`–`0x48000000`, **128 MB**. BSS ends at `0x466b74d0`, leaving
**26,512,176 bytes (25.3 MB)** between the two.

That window is genuinely unclaimed, by three independent measurements:

| Evidence | Result |
|---|---|
| Immediates naming an address in `[BSS start, top of RAM)` | **7,043** — BSS is densely named |
| The highest of them | `0x466b7420`, `0x466b7456`, `0x466b748c` — **within 68 bytes of the BSS end** |
| Immediates naming anything **above** the BSS end | **none** |

The four values the scan returns above `0x466b74d0` are not addresses:
`0x466b74d0` itself is the clear loop's own bound, `0x474e5543` is the ASCII
`"GNUC"`, and `0x47efffff` (twice) is a float constant. Statics climb to within
68 bytes of the BSS end and then stop dead — which is what a linker-computed
`_end` looks like, and means **the heap is a static arena inside BSS, not a
region above it.** That is also why BSS is 100 MB: it is globals *plus* the
pool.

So the window's only occupant is the stack, descending from `0x48000000`. Its
depth is unmeasured. **The safe end of the window is therefore the bottom** —
just above `0x466b74d0`, where the stack would have to descend 25 MB to reach
it — not the top, which is where the stack already is.

**Use the BSS span as a validity filter.** An absolute long decoded out of the
image is only plausibly a data reference if it lands inside it. Scanning 1.11 for
`lea`/`pea` of absolutes above the image end yields apparent targets at
`0x4e541300` and `0x5a2967c1`; both fall outside BSS and are opcode bytes
masquerading as addresses. The `0x42c6xxxx` and `0x4464xxxx` clusters fall
inside, and `docs/research/parameters/parameter-set-tables.md` identifies what they hold.

## 1.11 — the build target (build 40059, MAIN OS 3,192,192 B)

The startup routine at `0x4000045c` runs **two** copy loops, where 1.10E ran
one, and clears twice as much BSS:

```
0x4000045c  lea 0x402fc000,%a2 ; lea 0x80000000,%a1   ; copy .data block 1
            movel %a2@+,%a1@ ... cmpal #0x40304000    ; until 0x40304000
            clrl %a0@+ ... cmpal #0x80008000          ; clear BSS to 0x80008000
0x40000486  lea 0x40304000,%a2 ; lea 0x80008000,%a1   ; copy .data block 2
            movel %a2@+,%a1@ ... cmpal #0x4030b980    ; until section end
            clrl %a0@+ ... cmpal #0x80010000          ; clear BSS to 0x80010000
```

| Range | What | Notes |
|---|---|---|
| `0x40000400`–`~0x40000600` | reset vector + C runtime bring-up | writes `0xfc080000` (memory controller); two copy loops |
| `~0x40000600`–`~0x401d0000` | **program code** (~1.95 MB) | grew ~104 KB over 1.10E, pushing everything below it later |
| `~0x401d0000`–`~0x40287000` | **read-only data**: parameter tables, vtables, RTTI, strings | the DN2 parameter table is **`0x401f7fc4`** |
| `~0x40287000`–`0x402fc000` | packed data records + **unreferenced padding runs** | the only free space: 41 runs ≥256 B, **~29 KB**, largest ~1 KB (`dnfw cave scan`) |
| `0x402fc000`–`0x40304000` | **.data/BSS initializer block 1** | copied to `0x80000000` — **not free space** |
| `0x40304000`–`0x4030b980` | **.data/BSS initializer block 2** | copied to `0x80008000` — **not free space** |
| `0x4030b980` | end of the loaded MAIN OS section | exactly where copy loop 2 stops |
| `0x402fc000`–`0x466b74d0` | **main BSS, ~100 MB** | cleared at `0x400004b2`; recycles the initializer tail. Holds the `ParameterSet` slot tables at `0x42c6xxxx` (`docs/research/parameters/parameter-set-tables.md`) |
| `0x80000000`–`0x80010000` | **fast SRAM**: the copied `.data` + its own small BSS | cleared to `0x80010000` — double 1.10E. **Section 4 (the *updater*, not DSP) loads at `0x80000400`**; this is not the main heap |
| inside the per-track object (`~+0x4f2e0`) | **engine modulation state** | measured on 1.10E; **re-anchor pending on 1.11** |
| ELE3 dest `0x02010000` | **bootstrap** (recovery receiver) | 1.10E used `0x02000000` |
| ELE3 section id **8** | **new in 1.11** — 103,416 → 159,948 B, dest 0 | ships with Outbox-8 support; see below |
| `0xfc000000`–`0xfc0fffff` | **ColdFire peripherals** (MBAR) | startup writes `0xfc080000` |

**The parameter table, verified.** `0x401f7fc4` is the origin whose record+0 is
a short-name pointer: `record[id] = 0x401f7fc4 + id*60`, and indexing it returns
`SPD MULT FADE DEST WAVE SLEW SPH MODE DEP MULT` at ids 75–84 (LFO1) and again
at 95–104 (LFO3), exactly as 1.10E's `0x401e29d0` does. An earlier note recorded
`0x401f7fc8`; that was **four bytes into this origin** — the same field-offset
confusion `docs/research/parameters/parameter-table-consumer.md` records for 1.10E. Use `0x401f7fc4`.

**Function-level RE is not yet re-anchored on 1.11.** The page renderer, the
`is_lfo_param_modulatable` 3-LFO gate, the LFO-speed handler and the bootstrap
functions were all located on 1.10E. Their 1.11 addresses are unknown and must
be re-found, not extrapolated.

## 1.10E — kept for comparison (build 40050, MAIN OS 3,085,696 B)

One copy loop: `lea 0x402e2000,%a2; lea 0x80000000,%a1; copy…; clrl (BSS)`.

| Range | What | Notes |
|---|---|---|
| `~0x40000600`–`~0x401bxxxx` | program code (~1.9 MB) | Gate-F cleared |
| `~0x401bae00`–`~0x40260000` | read-only data | parameter table `0x401e29d0`; `LfoPageView` vtable `0x401ecf7c` |
| `~0x4026e000`–`0x402e2000` | padding runs | `LFO4` label written at `0x4026eff6` |
| `0x402e2000`–`0x40300000` | .data/BSS initializer | copied to `0x80000000` |
| `0x402f1980` | end of the loaded section | |
| `0x402e2000`–`0x464f47d0` | **main BSS, ~98 MB** | cleared at `0x400004b2`; sound slot table at `0x42aa6914` |
| `0x80000000`–`~0x8001e000` | fast SRAM (`.data` + small BSS) | cleared to `0x80008000` |
| `0x800003fc` | bootstrap runtime address | ELE3 dest `0x02000000` |

Located on 1.10E: `parameter_page_renderer` `0x40016f38`,
`is_lfo_param_modulatable` `0x400de34e` (hardcodes group ∈ {26,27,28}),
LFO-speed handler `0x40035f32`, `recovery_receive_loop` `0x80003e5a`,
`verify_and_flash_container` `0x80003c9c`.

## What the map settles

**Code caves are scarce, and the obvious space is a trap.** The trailing zeros
before the section end read as free but are the **.data/BSS initializer**,
copied to SDRAM at boot — overwriting them changes the program's initial RAM
state. The only safe space is the **unreferenced padding inside the constants
region**: ~29 KB on 1.11 in runs of ~1 KB. `dnfw cave scan` finds them per
image; `docs/design/system/code-caves.md` is the mechanism for using them.

**A new container section is not a route to more code space.** 1.11 added
section id 8 for the Outbox, which shows Elektron growing the *container* — but
a section with `dest 0` is loaded **data**, not code at a virtual address, and
the behavior that uses it lives in the recompiled MAIN OS. We cannot recompile
MAIN OS, so new behavior must be spliced into section 3 with code caves. Adding
or deleting container sections changes flash and file size, **not** the virtual
address space a fourth LFO needs. See `docs/plans/ideas-backlog.md` for the variant of
this idea that *does* pay off (repurposing dead code inside section 3).

**The engine's state is in SDRAM, so the generator is too.** A parameter's live,
modulated value is read from `~+0x4f2e0` inside the per-track engine object in
SDRAM. Nothing in the image holds it. The LFO generator writes it on the
real-time modulation tick — the write-side code that remains the make-or-break
for a fourth LFO, and the reason it cannot be found by reading the image's data.

## Method note

The address-reference histogram over the raw image is **noisy** — scanning every
2-byte offset catches ColdFire opcode bytes (`0x4e`, `0x2f`, `0x48`…) as false
"addresses". The reliable sources are the **startup routine** (which names the
copy and clear boundaries outright) and **targeted cross-reference counts** for a
specific address, not a blind histogram. The parameter table was re-found on
1.11 the reliable way: locate the `SPD` string, find the pointer to it, and
subtract `id*60`.

## Where each mod lives — measured 2026-09-17

`scripts/memory_map.py` diffs every current build against stock 1.11 and
attributes each changed run to a cave, an in-place edit, the appended area, or
(from the build scripts' constants) RAM above BSS. Output
`out/memory-map/map.json`; published as a visual map for the owner.

| | |
|---|---|
| zero runs ≥32 B in `0x4026e000`–`0x402e2000` | 217 runs, 33,125 B |
| **clean** runs (pass the stride and reference checks) | **70 runs, 7,065 B**; only three are large: `0x402cf52c`, `0x402d0664`, `0x402dfa1c`, 896 B each |
| RAM above BSS (`0x466b74d0`–`0x48000000`) | 25.3 MB, mods use 49 KB — 26 KB of it step 4b's relocated parameter table |

**RAM above BSS from `0x47000000`, 1.12 (2026-11-11).** Every claim up here has its row; a new one takes a range
between them, adds its row and an `assert` against its neighbours in `dnfw.waverider.pages`. Measured free map:
`scratch/memory/free-memory-2026-11-11.md` (stack depth from `0x48000000` read small, not bounded).

| Range | Owner | What |
|---|---|---|
| `0x47000000` .. `0x4700d110` | `dnfw.mods.waverider._tables` | the DSP's tables, sent at power-on by the sample link (53,520 B) |
| `0x47070000` .. `0x47280000` | PROJECT RAM banks, `csrc/sampler/link.c`, `pools.c` (`sampler.machines.BANK_RAM`, v0.65; v0.65.1: here, the tables' chunk capped at 448 KB, `TABLE_RAM_MAX`) | banks B..D's pages, their slots' overviews, slice columns and sums, the bank lists' staging and reserved extents (2,162,688 B) |
| `0x47280000` .. `0x476E4200` | the wishes record, `csrc/wishes` (`pages.WISH_RAM`, `docs/design/system/wishes-record.md`) | index, free stack, hash cache, queue, carry scratch, 8,192 entries of 512 B (4,604,416 B) |
| `0x476E5000` .. `0x476F0000` | the frame record ring, `csrc/stocklink` `skl_frring` (`pages.FR_RAM`, `FR_BYTES`, `docs/design/system/frame-ring.md`, 2026-11-28) | the last 160 frames the ColdFire pushed with a trigger mask: header 64 B + 160 x 272 B (43,584 B of the 45,056); PEEKable |
| `0x476F0000` .. `0x476F8000` | the matrix, `csrc/matrix` (`pages.MX_RAM`, `docs/design/modulation/matrix.md`) | each track's routes and envelope times laid out twice for the audio frame, the voices' envelopes, the scratch row (32 KB) |
| `0x476F8000` .. `0x47700000` | SAFE MODE, `csrc/safemode` (`pages.SM_RAM`, `docs/design/system/safe-mode.md`, 2026-11-21) | the RAM mark (32 B of a reserved 256 B; read and wiped by the kernel at every boot, written through the uncached alias `0x4F6F8000` before our soft reset), then the kernel CODE chunk at `0x476F8100` (code, then the unpatch table; about 10 KB) |
| `0x47700000` .. `0x47800000` | remoteui, `csrc/devtest/prof.c` (`pages.PROF_RAM`, `PROF_BYTES`) | the CPU profiler's state and sample ring; at `0x47100000` until v0.65.1. At power-on, until the DSP has them, the ring (`0x47700100`, 786,432 B) holds the lamps' DSP units (`pages.LAMP_LIB_RAM`, `csrc/sampler/lamps.c`, 2026-12-19). `0x477C0200`: the fault record; `0x477C1000`..`0x477C5000`: the monitor |
| `0x47800000` | (bound) | the claims above stay under it; the stack descends from `0x48000000` |

| mod | caves | in-place edits | appended | RAM |
|---|---|---|---|---|
| `lfo4-tick6a` | 210 B at `0x402dfa1c` | 137 B, 33 sites | — | 12,288 B at `0x46808000` (`0x46700000` until 2026-11-17: under stock 1.12's +Drive bounce buffer) |
| `lfo-waveshapes8` | 668 B `0x402cf52c` + 746 B `0x402d0664` | 83 B, 26 sites | — | 8,192 B NOI state + 336 B glyph tiles |
| `lfo-wavetable4` | 676 B + 560 B, same two caves | 80 B, 25 sites | — | glyph tile |
| `arp-on-midi2` | — | 4 B, 1 site | — | — |
| `bootscreen-bang` | 200 B at `0x402dfa1c` | 15 B, 2 sites | 2,092 B | 2,056 B at `0x46710000` |
| `c-hello` (LFO4 step 0) | loader 132 B at `0x4028da70` (cave `0x4028da6e`, 138 B) | 16 B, 2 sites (startup calls, `memcpy` entry) | 164 B `CODE` chunk | 156 B at `0x46800000` -- **LFO4's code region** |
| `lfo4-ext` (LFO4 step 1) | the same loader, 132 B at `0x4028da70` | 24 B, 3 sites (startup calls, `memcpy` and `memset` entries) | 1,564 B `CODE` chunk | 7,732 B at `0x46800000` — 1,548 B of code, then the 5,120-byte table and its counters |
| `lfo4-bridge` (step 3) | 376 B: the loader plus 246 B of engine stubs at `0x402dfa1c` | 174 B, 38 sites | 2,304 B `CODE` chunk | at `0x46800000` |
| `lfo4-slots` (step 4a) | the same 376 B | 180 B, 39 sites | 2,304 B | at `0x46800000` |
| `lfo4-table` (step 4b, part 1) | the same 376 B | **457 B, 148 sites** — 109 of them the relocated table's 56 bases and 53 bounds | 22,140 B in **two** `CODE` chunks | 26,464 B: 6,656 B at `0x46800000` (the C, the extension table, the per-track rows) and 19,808 B at `0x46900000` (the 330 parameter records and the `LFO4` label) |
| `lfo4-page` (step 4b, part 2) | the same 376 B | 469 B, 150 sites | 22,484 B | the same, plus the page record and its name in BSS |
| `lfo4-value` (steps 4c-4e) | the same 376 B | 493 B, 153 sites | 22,836 B | the same again — the read divert, the companion divert and the fourth waveform block are six, ten and eight bytes plus stubs |
| `waverider-m0` (2026-09-26) | as `build_lfo4_tlm --persist` | as `build_lfo4_tlm --persist` | 40,848 B: the C chunk grows 4,164 -> 20,972 B, of which 16,384 B is the baked wavetable (`const`, `wr_table` at `0x468011e4`) | the C chunk (image + 7,016 B BSS) ends at `0x46806d54`, **1,020,588 B** below the relocated parameter table at `0x46900000` |
| `intro-tunnel` | — | 2 B, 2 sites | — | — |
| `intro-stamp` | 184 B at `0x402dfa1c` | 8 B, 1 site | — | — |

**Conflicts today:** the two LFO waveform builds share both caves and every hook;
`lfo4-tick6a`, `bootscreen-bang` and `intro-stamp` share `0x402dfa1c`. **Clean
caves are the scarce resource; the appended area (proven by `intro-bang`) and
RAM above BSS are not.** The mix-and-match registry (backlog §11) must allocate
caves and RAM, not just check hooks.


## The DN2 mod's RAM above BSS, OS 1.12 — 2026-11-12

The RAM the waverider build's loader fills, read from a NOBOOT 1.12 build (`platform.runtime`,
build `4f848d9a`), plus the RAM it uses without carrying bytes for it (`dnfw.mods.waverider.ram()`
declares all of them). 1.12's BSS ends at `0x466b84d0`.

| Range | Size | What | Constant |
|---|---|---|---|
| `0x4670c000`..`0x4670d1e4` | 4,580 B | the pages assembly | `pages.LOAD` |
| `0x4670f000`..`0x4670fba0` | 1,352 B | the A2 filters' ColdFire tables | `a2f.coldfire` |
| `0x46710000`..`0x46710054` | 84 B | the platform runtime's header | `pages.C_END` |
| `0x46800000`..`0x46880000` | 512 KB room; 199,288 B image + 32,220 B BSS on 2026-12-27 | **the C link's cold half** (cfcold, layer A): the UI task's objects (`cpage.COLD`), linked with the renderer, a CODE chunk of its own, its BSS zeroed by the platform loader like the renderer's. No PC of the audio interrupt or the sequencer lies here (gate step `isrcold`) | `pages.C_COLD_LOAD`, `pages.C_COLD_ROOM` (docs/design/system/cf-pool.md) |
| `0x46880000`..`0x46900000` | 512 KB | **the ColdFire lamps' module pool** (kind 3): every lamp's ColdFire part, placed by the lamp loader at power-on. Kept free so the pool can grow: `0x467b8684`..`0x46800000` and `0x46900000`..`0x46960000` | `pages.CF_POOL`, `pages.CF_POOL_BYTES` |
| `0x46960000`..`0x46961aab` | 6,827 B (room 8 KB) | the Machinedrum's screen graphics (data, cold: read when an MD page draws) | `pages.MDUI_LOAD`, `pages.MDUI_ROOM` (2026-12-27, ROOM211: moved from right after the C span, so the span reaches modulation's state; the User: graphics never beside the audio interrupt's data. No claim, no stock write and no script names 0x46920000..0x4697ffff; the harnesses' scratch starts at 0x46980000) |
| `0x469f0000`..`0x46a40000` | — | **emulator harnesses only** (most of them; older ones use `0x467cf000`/`0x467d0000`): their call stack (down from `0x46a00000`/`0x46a20000`) and scratch, never in a build | `emulib.machine.SCRATCH_END` |
| `0x46a40000`..`0x46af8000` | 753,664 B span | **the C page renderer** (`csrc/waverider` and what it links), 195,108 B on 2026-11-12, 743,972 B on 2026-12-27; since 2026-12-27 (cfcold) its image (code, constants, initialised data) 635,592 B, then its BSS 108,196 B; with the cold half split out (layer A, the same day) 435,960 B + 75,984 B BSS, 241,720 B free (the zero state: not in the image, zeroed by the platform loader at every boot, `c_bss_start`..`c_bss_end`) | `pages.C_LOAD`, `pages.C_SPAN` (since 2026-12-27, ROOM211: it ends at modulation's state whatever the stereo switch; it grew from 0x46af0000 by the STEREO, XFER and READY rooms, each taken from the MD graphics' room) |
| `0x46af8000`..`0x46af8800` | 2 KB | modulation's state | `pages.MOD_RAM` |
| `0x46aff000`..`0x46aff100` | 256 B | the system meter's state | `pages.METER_RAM` |
| `0x46b00000`..`0x47000000` | 5 MB | the sample link's mirror of the pool; in it, for the loader's chunk ahead (2.1.1, `csrc/sampler/link.c` STAGE_B): `+0x230000` 64 KB; the stored analysis (2.1, `csrc/sampler/peaks.c`): `+0x240000` its directory 128 KB, `+0x260000` a 63 KB read buffer, `+0x270000` the sweep's bits 2 KB, `+0x271000` a record 1.5 KB; for USB TRANSFER (2026-12-25, `csrc/usbfs/usbxfer.c`): `+0x124000` 64 KB (`lib.c` LSTAGE, shared), `+0x448000` 64 KB, `+0x458000` its task's stack 8 KB, `+0x45a000` a header's 32 B; for USED IN (`csrc/sampler/usedin.c`): `+0x498000` 385 KB: a bit a sample for each project, the identities looked for | `sampler.machines.MIRROR` |
| `0x47000000`..`0x47013428` | 78,888 B (up to 512 KB) | the DSP's tables | `sampler.machines.TABLE_LOAD` |
| `0x47070000`..`0x47280000` | 2,162,688 B | PROJECT RAM banks (v0.65) | `sampler.machines.BANK_RAM` |
| `0x47700000`.. | 1 MB | the CPU profiler, while PROFILE runs (`0x47100000` until v0.65.1) | `pages.PROF_RAM` |

**A restart that keeps the RAM (2026-11-18).** These blocks are not cleared by a load, and a restart that keeps the
RAM (measured on the DN2: one after a flash kept it, a 20-minute power-off did not) leaves the last run's words in them,
magic included, while stock's BSS (the frame clock `0x4058F8D4`, the panel tick) starts again at 0 and our C's data
(`.data`, part of the loaded image) is loaded again. So a block of ours is trusted only once this load has cleared
it: a word of code data, 0 after every load, beside its magic (wishes' `wish_ready`, `mv_loaded`, `mc_loaded`,
`mtr_loaded`, `mx_loaded`, `prof_mine`). Measured before it: the moving lines' deadline (MOD_RAM) stood 2 h 17 min
ahead of the new clock, and the lines moved once a second for that long (`scratch/env2-mod.md`). Gate: `lineonly`
(`restart`). A deadline kept in a block must never be compared with a restarting clock before that.

**The renderer moved down on 2026-11-12** (the User's ruling): from `0x46ac0000` with a
0x30000 span (v0.29..v0.40 0x20000), where it had 1.5 KB left, to `0x46a40000` with 0xB0000,
up to the MD graphics. The harnesses' scratch had grown into the new range (emu_fxdest at
`0x46a40000`, emu_slides and emu_bouncegone allocating from `0x46a30000`); it now stays below
`SCRATCH_END`, which `Machine.alloc` enforces and a test ties to `pages.C_LOAD`.


## The +Drive (eMMC) — whose sectors are whose (2026-11-01)

Not RAM, but the same question: who may write where. The stock store reads and writes
nothing above 2,224 MiB (`docs/research/storage/drive-storage-research.md`); everything of ours is above it,
each region checked against its bounds before the stock block driver (`0x4012c59a` read,
`0x4012c780` write) is called.

| sectors (512 B) | owner | what |
|---|---|---|
| below `0x458000` | stock | projects, sounds, samples: never written by the mod |
| `0x458000` .. `0x5D7FFF` | stock | the factory buffer: never written by the mod |
| **ours, below `0x600000` (where upstream names nothing)** | | |
| `0x5D8000` .. `0x5EE7FF` | the wishes record (`csrc/wishes/store.c`, `docs/design/system/wishes-record.md`); since 2026-11-25 Multitone's shared records (format `DN2W`, owner the kernel, registry line 1; Wishes implements it) | 92,160 cells of one sector (`DN2W`), each a record filed under its hash (byte 19: 2 for an envelope); v0.69.2: here (59,392 at `0x6F0800` until v0.69.1, filed again once by `csrc/sampler/dmove.c`) |
| `0x5EE800` .. `0x5EF000` | stock 1.12's DSP program for SAFE MODE (`csrc/safemode/stock7.h`, `docs/design/system/safe-mode-stock-dsp.md`; claude/dualboot) | header (`DN7S`, written last), then stock's section 7 as Elektron stores it (602,076 B, 1,176 sectors); 1 + 2,048 sectors reserved. Never assigned before (old bank lists A end at `0x5EE7FF`) |
| `0x5EF001` .. `0x5EF0FF` | free | |
| `0x5EF100` .. `0x5EF1FF` | the library's sample identities (`DN2H`, registry formats line 23; `csrc/sampler/ident.c`, `docs/design/sampling/sample-identity.md`; 2026-12-10, claude/sidecar2) | 16,384 hashes (`0x5EF100`..`0x5EF17F`), then their ties (`0x5EF180`..`0x5EF1FF`), big-endian u32, one per `DN2L` entry; the hash's sector written first, the tie's last |
| `0x5EF200` .. `0x5EFA01` | a recalled project in no slot (`DN2R`; `csrc/recall/unsaved.c`, `docs/design/system/recall-records.md`; 2026-12-18, claude/recallrec) | two copies of one header sector (version, sequence, the project's id, tuning, PERFORM, the sections' bytes, CRC and place), then two places of 1,024 sectors for other firmwares' sections. ERASE takes it (region RCL) |
| `0x5EFA02` .. `0x5EFFFF` | free | |
| `0x5F0000` .. `0x5FC000` | the stored sample analysis (`DN2Y`; `csrc/sampler/peaks.c`, `docs/design/sampling/load-speed.md` 14; 2.1) | a header sector, then 16,384 buckets of 3 sectors (overview, fine waveform, 128 transients, by the sample's identity). The old bank lists B `0x5F0000..0x5FE7FF` until v0.69.1, read once by the move: peaks.c writes only once the move record's DM_BLB bit is set. ERASE takes it (job 5, header first) |
| `0x5FC001` .. `0x5FEFFF` | free | |
| `0x5FF000` .. `0x5FF101` | the inserts (`csrc/inserts/store.c`, `docs/design/effects/inserts.md`; here since v0.69.1) | 129 records x 2 copies (`DN2I`) |
| `0x5FF102` | the inserts' move (v0.69.1) | the mark (`DN2M`): the records were copied from `0x6E0400..0x6E0501` once; never erased |
| `0x5FF200` .. `0x5FFA00` | the DSP program's copy (`csrc/waverider/lzma7cache.c`, `docs/design/system/lzma7.md`; here since v0.69.2) | header (`DN7C`, written last), then the program decoded from section 7 (up to 1 MiB); moved from `0x6E8000` at the first boot (the upload) |
| `0x5FFB00` | SAFE MODE's boot record (`csrc/safemode/normal.c`, `docs/design/system/safe-mode.md`; here since v0.69.2) | one sector (`DN2B`): pending, safe_tries, the build id, a CRC-32; moved from `0x6E0300` at the first boot (the eMMC-ready point) |
| `0x5FFC00` | the move record (`csrc/include/dmove.h`, v0.69.2) | `DN2V`, its complement, six bits (SAFE, DSP, tunings, bank lists A, wishes, bank lists B: each moved), a check; never erased |
| `0x5FFD00` | Wishes' own settings (`csrc/jump/jump.c` `WSET`, 2026-11-25) | `WSET`, version, flags (bit 1 REMOTE CONTROL OFF, 2 LIVE SELECT OFF, 3 VOICE BUDGET OFF, 4..10 the scope's gain and span, 11 AUTO-PREVIEW on (2026-12-02; WSET only, never moved from DN2S)), the check; words 6..9 the slots whose project came from dn2mk2 (2026-12-26, `docs/design/system/dn2mk2-projects.md`); moved once from `DN2S` (one sector, one owner: Multitone's `spec/data-rule.md`) |
| **upstream's** | | |
| `0x600000` | the sample link (`csrc/sampler/link.c`) | the pool image's header (`DN2Q`) |
| `0x600001` .. `0x6C8000` | the sample link | the pool image (400 MB, `POOL_BYTES`) |
| `0x6D0000`, `0x6D0001` | the per-project sample pools (`csrc/sampler/pools.c`, `docs/design/sampling/project-pools.md`) | the superblock (`DN2J`), two copies: owner, generation, a switch's intent |
| `0x6D0100` .. `0x6E02FF` | the per-project sample pools | 129 lists (128 projects + the legacy list) x 2 copies x 256 sectors (`DN2K` header, sums, directory page, meta block, slice area) |
| `0x6E0400` .. `0x6E04FF` | microtuning (`csrc/sampler/tune.c`, `docs/design/ui/microtuning.md`), upstream's place | 128 records x 2 copies (`DN2T`); v0.69.2: here (ours at `0x6E0600` until v0.69.1, copied once); erased by ERASE THIS FIRMWARE'S DATA since 2026-12-10 |
| `0x6E0500` .. `0x6E05FF` | PERFORM (`csrc/sampler/perf.c`, v0.69), upstream's place | 128 records x 2 copies (`DN2P`); erased by ERASE THIS FIRMWARE'S DATA since 2026-12-10 |
| `0x6E0600` .. `0x6EEDFF` | PROJECT RAM banks (`csrc/sampler/pools.c`, v0.65, `docs/design/system/banks.md`), upstream's place | projects 0..63's bank lists (B..D), 2 copies x 464 sectors (`DN2B` header last); v0.69.2: here again (at `0x5E0000` v0.65.1..v0.69.1, copied once) |
| `0x6F0000` .. `0x6F0700` | the +Drive library's extension (`csrc/sampler/lib.c` `LIB_X_AT`) | entries 2,048..16,383 |
| `0x6F0800` .. `0x6FEFFF` | PROJECT RAM banks, upstream's place | projects 64..127's bank lists; v0.69.2: here again (at `0x5F0000` until v0.69.1, copied once) |
| `0x6FF000` | DIRECT JUMP (`csrc/jump/jump.c`, `docs/design/ui/jump.md`) | upstream's settings sector (`DN2S`, version, flags, check); bit 0: DIRECT JUMP; bit 1 upstream v0.80's AUTO-PREVIEW (not read here: ours is WSET's bit 11); bits 11.. kept as read. Since 2026-11-25 Wishes' bits 1..10 live in `WSET` (`0x5FFD00`); a `DN2S` written by an earlier Wishes may still carry them, read once (the move) |
| `0x700000` .. the ceiling | the +Drive library (`csrc/sampler/lib.c`) | superblock (`DN2L`), index, folders, then the samples' frames; new samples only below the **ceiling** (2026-11-25, `smp_lib_ceil`: the device's sectors less 1 GiB, rounded down to 1 MiB; `0x2C1A000` on a 48,340,992-sector unit). The top above it: Multitone's registered ranges, from the end down |

Free between them: `0x5EF001..0x5EF0FF`, `0x5EFA02..0x5FEFFF`, `0x5FF103..0x5FF1FF`, `0x5FFA01..0x5FFAFF`, `0x5FFB01..0x5FFBFF`,
`0x5FFC01..0x5FFCFF`, `0x5FFD01..0x5FFFFF` (ours to take); `0x6C8001..0x6CFFFF`, `0x6D0002..0x6D00FF`, `0x6E0300..0x6E03FF`,
`0x6EEE00..0x6EFFFF`, `0x6F0701..0x6F07FF` (gaps between upstream's: not ours). A new region of ours takes a range
below `0x600000`, adds its row here and a `_Static_assert` against its neighbours in its C.

**Rule (the User, 2026-11-22): our +Drive data lives in ranges upstream does not use.** Upstream
(De-Pattern/dn2mk2-firmware) names `0x600000..0x6C8000` (the pool image), `0x6D0000..0x6E02FF` (the lists),
`0x6E0400..0x6E04FF` (its tunings), `0x6E0500..0x6E05FF` (PERFORM), `0x6E0600..0x6EEDFF` and `0x6F0800..0x6FEFFF`
(its bank lists), `0x6F0000..0x6F0700` (the library's extension), `0x6FF000` (settings), `0x6FF800..` and `0x700000..`
(the library); below `0x600000` it names nothing (v0.69, `erase.c`). A region of ours goes **below `0x600000`** (past
the factory buffer, `0x5D8000`), never into a range upstream names or is likely to grow into; an upstream feature we
take keeps upstream's place (so its data is the same on both firmwares); when an upstream release takes a range we
hold, ours moves with a one-time copy on the unit. Since v0.69.2 (`csrc/sampler/dmove.c`, `csrc/include/dmove.h`)
every region of ours is below `0x600000` and every upstream feature sits at upstream's place.

**dn2mk2's own records (2026-12-26).** A move copies ours and never clears a record at a new place
(`docs/design/system/dn2mk2-projects.md`): the tunings and bank lists of a +Drive only dn2mk2 used stay.

**The moves (v0.69.2).** Once, in an order where each frees the place the next takes: SAFE MODE's record (at the
eMMC-ready point, `normal.c`) and the DSP program's copy (at the upload, `lzma7cache.c`) at the boot itself; then, at
the first ask in the UI (`dm_ok`, before the pools read their bank lists, the tunings and the wishes record wait for
it): the inserts' own move first (`0x6E0400..` is the tunings' new place), our tunings to `0x6E0400`, bank lists A to
`0x6E0600`, the wishes record filed again into its 92,160 cells at `0x5D8000`, bank lists B to `0x6F0800`. Each copies
the old place's whole records (until 2.0.1 a record at the new place with nothing copied over it was cleared: dn2mk2's), sets
its bit in the move record, and never writes an old place. Gate steps `drivemove`, `insmove`, `safeboot` (part m) and
`test_lzma7cache.py`.

**v0.39, ERASE MOD DATA; since 2026-12-10 ERASE THIS FIRMWARE'S DATA** (`csrc/sampler/erase.c`,
`docs/design/system/erase-mod-data.md`) TRIMs Wishes' records in the table above: the pool image, the lists, the
settings sectors (`DN2S`, `WSET`), the tunings and PERFORM (2026-12-10), the inserts' records, the DSP program's copy,
the wishes record's cells (kept when one holds another firmware's section), the bank lists, SAFE MODE's record, stock's
DSP program for SAFE MODE. Never the sample library, its extension and folders (`DN2L`, `DN2X`, `DN2F`: shared; since
2026-11-28 only Multitone's ERASE SAMPLES names them), the inserts' mark or the move record, and nothing below
`0x5D8000` (`ER_FLOOR`). `test/test_erase_regions.py` ties its jobs to the registry. A new region must be added to its job table and
`er_inside`, or it survives an erase.

## The DSP (SHARC): where its map lives, and recent claims

Not the ColdFire's RAM, but the same rule: one owner per range. The DSP's map is
`src/dnfw/waverider/dsp.py` (every L1, L2 and DDR span ours, checked against the stock stream by
`test_waverider_dsp`); a new span is added there, not here. Claims made on 2026-11-12 (opt-samples,
the sample reader, `docs/design/dsp-load/dsp-cost.md`):

| range | what | constant |
|---|---|---|
| L2 `0x200a0000..0x200a4000` | free (`0x200a0000..0x200a1800` held the DT2 reader's 256 x 6 interpolator rows until 2026-12-24: L1 `0x300000..0x301800` now, `SMP_TABLES_DM`) | - |
| L1 `0x2e0080..0x2e0094` | the reader's decimator coefficients and LEV make-up gain | `SMP_DTAB_DM` |
| L1 `0x2df7f4..0x2df7fc` | the recorder's GAIN index and factor (v0.50; at 0x2e0080 until the v0.52 merge): the sample machines' scratch words `rgain`, `rgfac` | `sampler.machines.REC_GAIN` |
| L1 `0x2ddff0..0x2ddffc` | the guard's later insert words (INS_DLP, INS_BUSEND, REST_OUT; v0.52 merge: v0.49's words filled the block at 0x2de000), after PERC's scratch (to 0x2ddfe8) | `perc.guard.INS_LO` |
| L1 `0x2e0098..0x2e0100` | the taps' line: its switch, its tag, then 24 words (to `sampler.program.RELATCH`) | `SMP_LINE_DM` |
| DDR `0x81218000..0x81219824` | freed (the reader's coefficients until 2026-11-12) | `SMP_TABLES_DDR` |
| DDR `0x81216000..0x81216804` | freed (2026-11-20, DRUM's room: PERC's DDR exp2 no longer loaded; the program and the sample machines read its L1 copy `PERC_EXP2_DM` since 2026-11-12) | `PERC_TABLES_DDR` |

## DSP optimisation claims 2026-11-12 (SHARC L1 / L2)

Arbiter: juno-engine (for main, 2026-11-12). One row per claim, built on `dnfw.waverider.dsp`'s real layout (spans,
run-time areas) and the stock boot stream (DN2 1.11 = 1.12 section 7, sha256 336e340a...). A claim is a range nobody
else takes; the owner adds it to `dsp.py` (a span or a constant) in its own commit, and a span check there.

**What is where (measured from the boot stream and `dsp.spans()` / `l2_spans()`, byte addresses):**

| region | stock | ours | free |
|---|---|---|---|
| L1 block 0, `0x240000..0x270000` | loaded to `0x26F000` | the frame lookup only | `0x26F000..0x270000` (4 KB, untested) |
| L1 block 1, `0x2C0000..0x2F0000` | loaded to `0x2DD52C`; DM cache `0x2EC000..` | REGION `0x2DD600..0x2EB000`, packed | holes F1 F2 F3 below (padding today); `0x2EB000..0x2EC000` kept as the cache's safety gap |
| L1 block 2, `0x300000..0x320000` | nothing loaded; PM cache `0x31C000..` (startup decode, docs/waverider-dsp-silence.md) | nothing | `0x300000..0x31C000` (112 KB): only `0x30B000..0x30C0A0` ever ran on the unit (ONESHOT 2026-09); the runner has no cache model |
| L1 block 3, `0x380000..0x3A0000` | loaded to `0x39BFFC`; I-cache `0x39C000..` | nothing | none |
| L2 `0x20000000..0x20100000` | image to `0x2008823C`; non-cacheable window `0x200FA000..0x200FDFFF` | `0x200A4000..0x200EA000` (spans, PERC after the move) | `0x2009823C..0x200A4000` inside dsp.py's floor (image + 64 KB); `0x20088400..0x2009823C` below that floor (complex-ping's mods ran there on units); `0x200EA000..0x200FA000` the User's 64 KB margin above PERC; small gaps between spans (3.5 KB at `0x200A9200`, 3.2 KB at `0x200BD050`, 2.7 KB at `0x200AF542`, 2 KB at `0x200B5800`, 1.5 KB at `0x200B1210`) |

PERC's tan table stays in DDR (opt-synths ed672287: read once per SVF coefficient set; L2 would save ~25-35 a voice).
The checks: `test/test_dsp_claims.py` holds these claims as data (every claim disjoint, every L1 / L2 address constant of
`dnfw` inside its owner's claim, every span starting in a claim that takes spans).

Holes inside REGION (a padded span's zeros; real sizes from `dsp.objects()` and the state constants):
F1 `0x2E0640..0x2E1000` (2,496 B: after ping.asm's 182 B and its 128 B tail), F2 `0x2E1200..0x2E1C00` (2,560 B: after
trackbuf.asm's 342 B), ~~F3~~ `0x2E4080..0x2E5400` is **not free**: the bus FDN8 instances' stores live there at run time
(`inserts.bus.FD_L1` `0x2E4050..0x2E53D0`, 8 x 624 B, since day1). Corrected 2026-11-12: the first scan grepped for
addresses inside each hole and missed an area starting 48 B below it; now every module-level L1 constant of `dnfw` is
listed (`scratch/juno-engine/l1consts.py`) and F1, F2 re-checked against them (RELATCH ends `0x2E0200`, ping's code
`0x2E05B6`, trackbuf's `0x2E1156`).

| range | bytes | owner | what | measured gain (per block) | status |
|---|---|---|---|---|---|
| L2 `0x200A0000..0x200A1800` | 6,144 | STRETCH (2026-12-25; the sample reader's rows until 2026-12-24) | smpsr.asm (5,026 bytes; 5,356 with stereo), then its search's 140 words from `0x200A15C0` | - | `dnfw.sampler.stretch` |
| L1 `0x2E0080..0x2E0100` | 128 | opt-samples | (their claim) | (theirs) | taken |
| L1 F2 `0x2E1200..0x2E1700` | 1,280 | DPRO speed (v0.52) | DPRO's interp table (`dsp.MNM_INTERP_DM`; trackbuf's span cut to `0x2E1200`) | measured on v0.52's engines (dsp_cost.py, engine): DPRO-DDRW -2,560 a voice (12,444 -> 9,884), DPRO-DENS -1,280 (5,735 -> 4,455) | used (re-allotted 2026-11-13) |
| L1 F2 `0x2E1700..0x2E1750` | 80 | opt-host | the inserts' refusal telemetry (round 13): per-type skip counts (`guard.INS_TSKIP`, 16 words) and each insert pass's least room (`guard.INS_ROOM`, 4 words); a span (`dsp.INS_TSKIP_DM`) | (telemetry, not a saving) | used (claude/instel; the arbiter allotted 0x2E1700..0x2E1980, the rest given back) |
| L1 F1 `0x2E0640..0x2E0E44` | 2,052 | opt-synths | PERC's exp2 table | SOPHIE -2.2..3.9k a voice (with tan), MD too | allotted |
| L1 F1 `0x2E0E44..0x2E0F40` | 252 | plaits16 (main, the arbiter, 2026-11-15); one voice 2026-11-16 (F1's tail) | ANALOG 2's PARA chords (`engines.analog2.para`: HELD, CUR[16], MEM[16], ROLE[16]; `dsp.PARA_DM`), live across blocks; zeros in the upload, so clear after every DSP load | (a feature: a 4-note ANALOG 2 chord ~12k cycles against ~27k as four voices, the study's) | used (claude/para) |
| L1 F1 `0x2E0F40..0x2E1000` | 192 | the cue output (2026-12-21, the cue screen's OUT = HP MIX) | the cue output's words (`sampler.machines.CUEOUT_DM`, `CUEOUT_WORDS`: 9 words, wr_pvmix's `cue_out`), live across blocks; zeros in the upload = idle | (the analog outputs play the headphone mix in Overbridge cue mode) | used (claude/tabroom) |
| L1 `0x2E5200..0x2E5384` | 388 | the machine lookup (2026-12-18) | the [-1] guard and 96 words, types 0..95 (`dsp.LOOKUP16_DM` = `WIDE_LOOKUP_DM` + 4); it was 64 words at 0x2DEE00 | (a feature) | used (claude/mt120) |
| L1 `0x2E4050..0x2E4C70` (to `0x2E53D0` until the stores shrank; FDN8's block buffers follow to `0x2E5170`) | 3,104 | inserts (bus) | the bus FDN8 instances' stores (`inserts.bus.FD_L1`), live across blocks | (perf 2026-11-11) | used |
| L1 `0x2E68EC..0x2E6DEC` (FDN8 state's tail) | 1,280, **transient: FDN8 block only, written before read** | insfx (main, 2026-11-14) | FDN8's staged tank's block buffers X, S, F0..F7 (`fdn8.stages.bufs`); XDLY's x / xb borrow them while XDLY runs (`xdly.program._xx`) | FDN8 25.1k -> 16.0k an instance, bit-identical | used |
| L1 `0x2E6F00..0x2E7000` (XDLY state's unused tail) | 256, **transient: FDN8 block only, written before read** | insfx (main, 2026-11-14) | FDN8's L / R sums (`fdn8.stages.lr_bufs`) | (with the row above) | used |
| L1 `0x300000..0x301A80` | 6,784 | **SHARC runner harness only** (opt-host, 2026-11-14) | the frame the runner hands sw 0x1c2712 as R12: two 2,688 B pages 0x1000 apart (`sharc_waverider_m4.RX_BASE`, `RX_STRIDE`); never in a build. Until 2026-11-14 the harness used the codec DAC page `0x2C0478`, whose frame tail overlapped the TDM TX ring (mainrec blocks 16-17) | (harness) | harness-only |
| L1 `0x2E5400..0x2E5600` (MNM render IN) | 512, transient | opt-inserts | the post-insert pass's per-voice copy of the JUNO/CHOR ring span; only during the pass (IN is per-render scratch, dead after the voices) | bit-identical | allotted |
| L1 `0x25D980..0x25DD84` (stock's) | 0 new | opt-synths (reads) | stock's own L1 sine S1, now SOPHIE's / AMD's sine (rounding only: 26 of 257 words 1 ulp; never written in the runner) | SHFT.sin's 1,288 B L1 copy not needed | used (457f79a4, after 12:00) |
| L2 `0x20088400..0x20089E00` (`..0x20089400` until 2026-11-26) | 6,656 | FILTER 2 (the User, 2026-11-23; grown 2026-11-26 for Elektron's types, claude/f2full) | f2cap.asm + f2.asm, each with 128 B of zeros after it, below dsp.py's floor (`dsp.L2_LOW`, FILTER 2's code alone); moved out of L1 block 2 (its PM data cache: no code there) | - | built |
| L2 `0x20098400..0x2009B400` | 12,288 | opt-stock | the send FX' hot state: the stock chorus's state at `0x20098400..0x20099744` (4,932 B, `dsp.CHORUS_DM`, `_check_l2`); the rest reserved for the delay's control words (~600 B) and the reverb's hot words | -69k (L2); block 2 another ~-21k | used in part (L2, the User 2026-11-12); L1 block 2: **pending unit test** when the User is back |
| L2 `0x200A1800..0x200A2800` | 4,096 | juno-chorus | jsend.asm, the chorus send's JUNO (1,976 B code, sw `0xBD0C00`) | (a feature, not a saving) | allotted (3b3b1aae / 6e982a5c) |
| L2 `0x2009B400..0x200A0000` | 19,456 | perc-layout | PERC's event-only code: host bodies (18,074) + trx_coefs / md_idiv (754) | PERC's span -24.3 KB with 2b (0 instructions changed) | used: perc2a 18,828 B (628 B spare); dsp.py pairwise L2 overlap check (round 11) |
| L2 `0x200A2800..0x200A3C00` | 5,120 | perc-layout | 2b: init bodies (4,788) + vo6_bqx (648) | (with 2a) | used: perc2b 5,480 B (664 B spare). Cut to 0x1400 on 2026-12-15 (claude/lamp-rift): perc2b measured 3,868 B + the 128 B tail. **Since 2026-12-19: perc2b `0x200A2800..0x200A3100` (1,536 B of code), XDLY's host `0x200A3100..0x200A3500` (652 B; 0x500 higher from 2026-12-18, 0x300 until the asks by machine, 0x200 until JUNCTION's ask by its panel).** |
| L2 `0x200A3500..0x200A4000` (`0x200A3C00..`, `0x200A3B80..`, `0x200A3A00..`, `0x200A3800..`, then `0x200A3700..` until 2026-12-19) | 2,816 | lamp-rift (2026-12-15, allotted by the core agent); its table also has the wide machines' runtime slots 64..95 since 2026-12-18 | rift.asm, the RIFT walk (`dnfw.rift.walk`, `dsp.RIFT_L2_LOAD`): 2,554 B code (with the guard's asks by machine and by JUNCTION's panel, its steal rule, PERC's fades and the newest strike's cost) + the 128 B tail | (a feature, not a saving) | claude/lamp-rift, not in a build on a unit |
| L2 `0x200A6FC0..0x200A7000` (MNM scratch +0x2FC0) | 64 | opt-host | the budget sums (`perc.program.CUM_OFF`, 16 words) | (the host cut, bf2639fd) | used |
| L2 `0x200A73BC..0x200A73C0` (MNM scratch +0x33BC) | 4 | drum (2026-11-20) | `CLOCK_OFF`: PERC's block clock, one added at PERC's entry every block (DRUM built); DRUM's choke reads it (`dnfw.perc.program`); zero in the upload | (a feature) | used (claude/drum) |
| L2 `0x200A73C0..0x200A7400` (MNM scratch +0x33C0) | 64 | drum (2026-11-20) | `CHOKE_OFF`: DRUM's hat chokes, a word a track (16 words): every CLOSED hit writes the block clock into its track's (the track from the stock's slot map `ROUTE` 0x257898); an OPEN voice keeps the word and the clock at its hit and falls in 3 ms when the word moves, or (a CLOSED hit earlier in its own block) once that block is over (`dnfw.engines.drum.hats`); zeros in the upload | (a feature) | used (claude/drum) |
| L2 `0x200A7400..0x200A7440` (MNM scratch +0x3400) | 64 | clicks | `VEL_OFF`: per-slot velocity (16 words; plus frame slot 62 of our voices, types 5..31) | - | allotted (claude/velocity) |
| L2 `0x200A4000..0x200A6550` (MNM scratch +0x0000) | 9,552 | lever 5 (opt-inserts) | the FDN8 diffusers of the send and of bus 0 (`fdn8.program.DIFF_SEND_L2`, `DIFF_BUS0_L2`; 0x200A4000..0x200A6000 used, to 0x200A6550 allotted): **persistent** delay state | (lever 5) | used (r5; its own claim in test_dsp_claims.py since 2026-11-14) |
| L2 `0x200A9200..0x200A9C88` | 2,696 | opt-md | PI-RS's strike table (`PIRS_TAB`), copied once from the decoded tables when they become whole (`md.core.tables_in_l2`, `dsp.PIRS_TAB_L2`) | PI-RS -624 a voice (with the curve) | used (main as arbiter, 2026-11-14; claude/md16-r5) |
| L2 `0x200B5800..0x200B6000` | 2,048 | opt-md | the P-I modes' curve table (`PI_CURVE_142949`; `dsp.PI_CURVE_L2`), copied the same way: the gap between a2f.asm's span and smp.asm's (ANALOG 2's filter state left it for L1, 2026-11-11) | PI-SD/RS/BD/MT/ML a little each block | used (main as arbiter, 2026-11-14; claude/md16-r5) |
| L1 block 2 `0x302000..0x31A000` | 98,304 | MD 14k (the User's option A, 2026-11-16) | **since 2026-12-18 an area of MACHINEDRUM's lamp and the L1 lamp pool's second block (`loader.md_areas`, `lou.L1_POOL`); VO-6's rings are at L1 `0x2EB000..0x2EC000` (`dsp.VO6_RING_DM`).** The P-I delay lines and (until then) VO-6's ring, 16 slots x 6 KB (`dsp.MD_DELAY_L1`, `md.core.PI_LINES_STRIDE`; their block scratch is in L1 already), zeros in the upload; above the SHARC runner harness's frame (`0x300000..0x301A80`), below the PM cache (`0x31C000`); never used on the DN2 at this size before | PI-SD 14,616 -> 12,698, PI-RS 13,732 -> 11,814, PI-BD 12,969 -> 11,051, PI-MT 12,858 -> 10,940 (dsp_cost.py, steady) | claude/pi-lines-l1, not in a build; DN2 check last |
| L1 block 2 `0x31B000..0x31B8A0` | 2,208 | FILTER 2 (claude/f2full, 2026-11-26) | `dnfw.filter2.design` STATE..DATA_END: 16 slots x 12 words (envelope, TYPE tag, comb clear count), X, scratch, the save area, then (2026-11-26) the ANALOG types' state, 16 x 64 B (`A2_STATE`, a2f's slot layout) and the slot's record floats (`REC_SH`, record +0x1c8..+0x208); zeros at boot (a fill block); inside `0x31B000..0x31BC2C`, what ran on units (`design.RUN_END`) | - | built |
| L1 block 2 `0x31B8A8..0x31BAD4` | 556 | FILTER 2 on a stereo voice or two mono ones at once (2026-12-24) | `dnfw.filter2.sides` DRY: runtime scratch, zeros at boot (the same fill block); with `DN2_CHAIN` (on by default); ends below `design.RUN_END` | - | in no release |
| DDR `0x81EFE000..0x81F80000` | 532,480 | FILTER 2's right sides (2026-12-24) | `dnfw.filter2.sides` DDR: 16 voices' histories, PAR inputs, ANALOG states, comb delays; zeros at boot; the lamps' DDR pool ends below it; with `DN2_CHAIN` and `DN2_STEREO` (on by default) | - | in no release |
| L2 `0x200B1800..0x200B2400` | 3,072 | todo-items (2026-11-16) | inspost.asm's span grows `0x1C00 -> 0x1F00` (to `0x200B1B00`; 7,034 of 7,040 B were used); the side blocks (DRONE's BEAT, ANALOG 2's WDTH, 0x900 B) move up from `0x200B1800` to `0x200B1B00..0x200B2400` (the free `0x200B2100..0x200B2400` ate the move; they now end at a2f.asm's start) | (room, not a saving) | allotted (claude/post-room) |
| L2 `0x200AD800..0x200ADA00` | 512 | fx-opt2 (main, 2026-11-21) | inserts.asm's span grows `0x2300 -> 0x2500` downward (`dsp.INS_L2_LOAD` 0x200ADA00 -> 0x200AD800, `INS_SW` 0xBD6C00, `design.INS_ONE_SW` 0xBD6C03), taken from the end of XDLY's span (now `0x200AC400..0x200AD800`, 5,120 B: xdly.asm 4,882 B, 238 B over its code, 110 B over the 128-B tail `dsp.L2_TAIL`) | (room for TAPE / the shapers' multifunction loops) | used (claude/fx-opt2) |
| L1 block 2 `0x31A8C0..0x31A940` | 128 | fix5auto (2026-12-07) | the inserts' fresh-pass scratch (`dnfw.inserts.program.XBUF`, 32 floats): a fresh instance's first block runs once over a copy first; runtime scratch, not in the upload, after PRE_TAB, inside the free `0x31A000..0x31B000` | (room, not a saving) | claude/fix5auto, not in a build on a unit |
| L2 `0x200AD600..0x200AD800` | 512 | fix5auto (2026-12-07) | inserts.asm's span grows `0x2690 -> 0x2890` downward (`dsp.INS_L2_LOAD` 0x200AD800 -> 0x200AD600, `INS_SW` 0xBD6B00, `design.INS_ONE_SW` 0xBD6B03 + 9), taken from the end of FDN8's span (now `0x200AA000..0x200AD600`, 13,824 B: fdn8.asm 10,316 B, 3,508 B over its code): a fresh instance's first pass | (room, not a saving) | claude/fix5auto, not in a build on a unit |
| L2 `0x200ACC80..0x200AD600` | 2,432 | fx-ports (2026-12-12) | inserts.asm's span grows `0x2890 -> 0x2E80` downward (`dsp.INS_L2_LOAD` 0x200AD600 -> 0x200ACC80, `INS_SW` 0xBD6640, `design.INS_ONE_SW` 0xBD6643 + 9), taken from the end of FDN8's span (now `0x200AA000..0x200ACC80`, 11,392 B: fdn8.asm 10,204 B, 1,188 B over its code): RECT, FLNG, FILT and the type decode (inserts.asm 11,678 B) | (room, not a saving) | claude/fx-ports, not in a build on a unit |
| L2 `0x200AFB00..0x200AFE90` | 912 | fx-ports (2026-12-12) | inspost.asm's span grows `0x1C70 -> 0x2000` downward (`dsp.POST_L2_LOAD` 0x200AFE90 -> 0x200AFB00, `POST_SW` 0xBD7D80), the end unchanged: WIDE's AP mode (inspost.asm 7,626 B) | (room, not a saving) | claude/fx-ports, not in a build on a unit |
| L1 `0x2E3A40..0x2E3A80` | 64 | fx-ports (2026-12-12) | the pre pass's L1 claim ends at `design.PRE_CLAIM_END` 0x2E3A80 (RECT's word, COST_TAB's three more types: K2_TAB ends 0x2E3A4C); the post pass's claim (`dsp.POST_STATE_DM`) starts there, `0x2E3A80..0x2E4050`; inside it WIDE AP's 18 coefficients (`post.WD_TAB`, 72 B, ending 0x2E3EE0) | (room, not a saving) | claude/fx-ports, not in a build on a unit |
| L2 `0x200EE000..0x200F5000` | 28,672 | fx-fast (the User, 2026-11-21: "use 28 KB of the reserve") | **since 2026-12-18 in the lamp pool's block D `0x200EA000..0x200F9000` (`dsp.POOL_D`), an area of FDN8's lamp.** The bus FDN8 instances 1..7's diffusers, a 1,024-word ring each (`fdn8.program.DIFF_BUSK_L2`, instance k at + 4 KB (k - 1)), as lever 5's for the send and instance 0: **persistent** delay state, zeroed by the engine's switch when an instance starts | bus FDN8 instances 1..7 each about -1.4k a block (lever 5's measure; this session's in docs/design/dsp-load/dsp-perf.md) | used (claude/fx-fast) |
| L2 128 KB, place open | 131,072 | opt-md | DSP2's sine table (no exact smaller form: no symmetry) | EFM-CY -2.5k a voice, FM / TRX | **decision**: no 128 KB contiguous anywhere today; see below |
| L1 block 0 `0x26FC00..0x26FD10` | 272 | RIFT walk (claude/lamp-rift; allotted by the core agent for the main session, 2026-12-15) | the RIFT genie walk in smp.asm: 4 scalars (index, slot, return, FRESH) at 0x26FC00..0x26FC10, then 4 x 16 per-slot words (COST, LASTTYPE, STRIKES, STOLEN) at 0x26FC10..0x26FD10; after the loader's L1 part room (`loader.X_DM` 0x26F800 + `X_BYTES` 0x400), below its words (`loader.LDS` 0x26FF00); not the L1 area pool (`lou.L1_POOL` 0x31A940..0x31B000); since 2026-12-18 (claude/rift10, stage 3) `0x26FD10..0x26FE98` too (`dnfw.rift.walk` FX_OWN_CONTACT..DL_END, 392 B: CONTACT's and CHORUS's five words a slot, JUNCTION's last block a slot, SILT's two words); `0x26FE98..0x26FF00` (104 B) stays free [D: every 0x26Fxxx constant in src/dnfw and scripts] | (room, not a saving) | claude/lamp-rift, not in a build |

Left free: F1 none (PARA's chords use `0x2E0E44..0x2E0F34`, `dsp.PARA_DM`, its claim to `0x2E0F40`; corrected
2026-11-20; the cue output's words from `0x2E0F40`, 2026-12-21), F2 none, **F2 is full** (main, 2026-11-21: dist-onset's FZ_COPY was refused there, the loop reads its buffer again): the bus XDLY stores take `0x2E1750..0x2E1980` since 2026-11-13, PERC's constant pool `0x2E1980..0x2E1B40` (112 words) since 2026-11-21, `dsp.PERC_POOL_DM`, `dnfw.perc.cpool`, and AMP ON/OFF's data `0x2E1B40..0x2E1C00`, `dsp.AMPSW_DATA_DM`; F3: none (FDN8 stores),
L2 `0x2009B400..0x200A0000` (19,456 B) and `0x200A2800..0x200A4000` (6,144 B), both taken by perc-layout: with them,
nothing is left inside dsp.py's L2 floor but the small gaps between spans.

The Monomachine L2 scratch (`0x200A4000..0x200A8000`, one span): `+0x0000..+0x2FC0` unused since v0.43 (the render scratch
went to L1), then **lever 5's FDN8 diffusers at `+0x0000..+0x2550`** (persistent; a 2026-11-14 note here still said
"unused" and opt-md's P-I tables nearly landed on them); free `+0x2550..+0x2FC0` (2,672 B, main allots it); `+0x2FC0` opt-host's sums; `+0x3000..+0x31C4` the voices'
bookkeeping (keys, costs, rests, strikes, bounds, SLOT_N); `+0x3200..+0x33A8` free since 2026-11-21 (ANALOG 2's mix tables, 106 words, were here: ANALOG 2 and JUNO now read the
A2 filter pass's own L1 copy, `analog2.tables_at` = `a2f program.TABLES`, in the L1 span at `0x2DD600`; -436 B of section 7);
`+0x33BC` PERC's block clock (CLOCK_OFF, 2026-11-20); `+0x33C0..+0x3400` DRUM's hat chokes (CHOKE_OFF, 2026-11-20); `+0x3400..+0x3440` clicks' VEL_OFF; `+0x3440..+0x3660` the post
inserts' aux and gate words (`inserts.design.POST_AUX_L2`); free `+0x3200..+0x33BC` and `+0x3660..+0x4000` (corrected
2026-11-20: this note had `+0x3440..` free). `dsp.regions()` lists every one of these as a sub-area since 2026-11-20,
the diffusers included.

2026-12-12 (2.0 load probe, branch `claude/dsp-ondemand` only, `dnfw.waverider.ldprobe`,
`docs/design/dsp-load/on-demand.md`): PERC's span ends 4 KB lower (`0x2AE00`, its code 168,358 B); `0x200E9000..0x200EA000`
holds the probe's L2 stub and sled (`0x200E9000..0x200E9900`) and its gate ldboot.asm (`0x200E9A00`); L1 block 0's top
2 KB above stock's circular software stack (B7 `0x26F000`, L7 `0x1FD` words, so `0x26F000..0x26F7F4`) takes the shipped
main at `0x26F800`, its test line at `0x26FE80`, results at `0x26FF00` and saves at `0x26FFC0` (run time only, no
stream span); state words `0x2DE168`/`0x2DE16C` in the save block; DDR `0x80A00000..0x80A00900` (the VISA code window)
its DDR stub and sled.

**2026-12-18: `0x200EA000..0x200F9000` is the lamp pool's block D (`dsp.POOL_D`, `docs/design/dsp-load/dsp-room-2026-12-17.md` 10): PARA's
32 shadows are an area of ANALOG 2's and JUNO's lamps, the bus FDN8 diffusers of FDN8's; only `0x200F9000..0x200FA000` is the
User's reserve.** Before that:
2026-11-16 (PARA as one voice, `dnfw.engines.analog2.para`): the shadow pool, 16 x 1 KB in L2 at `0x200EA000..0x200EE000`
(the User's Q5, 2026-11-16: "16 KB pool in L2": **taken from the User's 64 KB reserve** above PERC; 48 KB of it left,
`0x200EE000..0x200FA000`, then 2026-11-21 28 KB of that to the bus FDN8 diffusers (`0x200EE000..0x200F5000`): **20 KB
left, `0x200F5000..0x200FA000`**; `dsp.PARA_POOL_L2`, in `dsp.regions()` and `test/test_dsp_claims.py`); the chord rows in DDR, the pool's `PV_TABLE`
(`dnfw.sampler.machines`, the slice area's unused tail, 384 B; zeroed by the DSP's first block after a load).

DDR (no fast-memory cost; listed so nobody lands on another): FILTER 2 with Elektron's types (claude/f2full, 2026-11-26, `dnfw.filter2.design` DDR_LO..DDR_HI) `0x82C00000..0x82C82800`: 16 comb rings of 32 KB (`0x82C00000..0x82C80000`, cleared 512 words a block when a slot takes a comb, then stock's comb init without its clear), the slots' stock filter states (16 x 0x130), PAR's input (moved out of L1 block 2); its 64 slot words in the pool at `PV_TABLE + 0x200`. juno-chorus `0x82550000..0x82551050` (the send's state +
a 1,024-float ring with 3 mirror words, zeros at power-on), right after the moved TAPE's rings (`0x82540000..0x82550000`);
the post rings `0x82510000 + 32 x 4,112 B` end at `0x82530200`; PLAITS' `0x82600000..`. The word `0x84000EFC` (the
fxpage block's 12th word, link.c FXP_OFFSET `0xED0` + 44): the chorus TYPE, juno-chorus.

**Open, for main / the User:** (1) opt-md's 128 KB table has no contiguous place: below the floor `0x20088400..0x200A0000`
is 96 KB; it reaches 128 KB (`0x20088400..0x200A8400`) only with dsp.py's floor lowered (complex-ping's mods used it on
units; a runtime scan of stock should come first) AND opt-samples' 6 KB and the Monomachine scratch, DPRO tables and main
tap (`0x200A4000..0x200A9200`, 20.5 KB) moved elsewhere (e.g. into `0x200EA000..`, the User's margin above PERC). (2) L1 block 2 (112 KB, 1-cycle) would
serve opt-stock's -115k and opt-md's table best, but only 4 KB of it has run on the unit and the runner cannot see
the PM cache: it needs a hardware check by the User before anyone's state goes there.

## The DSP's write windows and the ghost audit (2026-11-20)

The User heard a ghost delay long after playing, the DN2 idle, and asked whether DSP memory areas overlap. The audit
(main 2449656b and claude/v0626; its notes, scripts and farm logs in the main checkout's `scratch/dsp-overlap-audit*`):

- **No overlap.** Every area of `dsp.regions()`, the areas it then left out, stock's known DDR areas
  (`0x80000018..0x80530BE8`: the reverb line, the delay's 4 MB sample area, the chorus state, the track buffers) and
  every literal address in the 17 built SHARC objects: no two overlap but a sub-area inside its container. The RAM
  check's two 256 KB areas (`0x8CF00000`, `0x9CF00000`) are in the pool's user part, far from every delay line (ours
  `0x82000000..0x83FFFFFF`).
- **No stray writer, no stale read** (the SHARC runner, `scripts/sharc_ghost_step.py`): a write watch on every DSP
  write saw no write into a delay line, ring or FX state by anyone but its owner, and none outside the map; with the
  areas the DSP's load never clears (the bus FDN8 rings, the bus XDLY lines, the moved inserts' rings, PLAITS' big
  buffers, the PARA pool) filled with noise first, as a unit's memory is after a DSP restart, every output word was
  bit-identical to a run on zeroed memory. The ghost itself was not found; the runner reaches 0.8 s of audio, not
  minutes, and cannot model the stock send FX (G15).
- **Closed: the fast link's write window had no lower bound.** `sampler.program.tdm_rx` wrote a packet whose word
  offset was negative ("wholly before the command block") below the pool: 64 MB below is stock's reverb and delay,
  16 MB below the bus XDLY lines. Now a negative offset writes nothing (`test/test_link_window.py`).
- **Closed: the map's gaps.** `regions()` now holds PARA_DM, PIRS_TAB_L2, PI_CURVE_L2, `l1b2_spans()` (the P-I lines
  in L1 block 2), the FDN8 diffusers (sub-area of the Monomachine scratch) and the pool's inner areas (recordings,
  shipped tables, READY / TPG / LV_WANT, slice tables, the RAM check's areas). `test/test_dsp_map_complete.py` holds
  every literal address of the built assembly inside the map.
- **Gate:** `sharc:ghost-z` (no input, zeroed vs stale memory), `sharc:ghost-d` (hits, zeroed vs stale), `sharc:ghost-h`
  (hits, the RAM check and the levels pass on, 600 blocks: no output back after 192 silent blocks, more than the
  longest onset of an engine with no early path, FDN8 LONG's ~186 blocks). Each under the write watch.

Run-time areas (not in the boot stream) keep what the last program left across a DSP restart: a new state area there
must be safe stale, or cleared by its owner before it is read (juno-engine's READY word, 2026-11-12).
