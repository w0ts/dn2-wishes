# Sample loading: where the time goes, and what 2.1.1 changes (stage 1: the findings; stage 2: the rest of the chain, the changes, the stored waveforms' design)

2026-12-25, from main b72e20cc. The User: "When I load a sample in the machine, the waveform is slow to build up. I would
not be surprised if we could speed this up one order of magnitude", then "the whole chain": project opening, the WAV into
the library, LOAD TO PROJECT, the sample in the machine and its waveform.

Tags: **[M]** measured on the DN2 (the document named), **[M-emu]** counted in the ColdFire emulator (unicorn, this
build's code, `scripts/load_speed_count.py`), **[D]** read in the code, **[E]** estimated from the others, **[?]** not
known. Milliseconds of ColdFire work are instructions / 28,000 (the rate that fitted the SysEx timings,
`sample-transfer-speed`): an estimate, so every "ms of CPU" below is [E].

## 1. The answer in one paragraph

The loader moves **about 0.25 MB/s, not the 0.7 MB/s the older documents give**. 0.7 MB/s is the TDM link's arithmetic
(124 words a period, 1,500 periods a second = 744,000 B/s [D]); the store probe timed the real path at **240-278 ms per
64 KB** (236-273 KB/s) [M, `docs/design/dsp-load/store-probe.md` §5]. The link carries a 64 KB chunk in ~90-120 ms; the
rest is the loader's **stop and wait**: one 64 KB chunk at a time, each step of it advanced once per UI pass (~30 ms), so
a chunk takes about 8 passes: read, 3-4 passes waiting for the link, one to ask VERIFY, 1-2 waiting for it, one to check
it, and only then the next read [D, and it fits the probe's 3 KB taking 117-132 ms: 4 passes for 6 packets]. The machine
page's waveform (100 columns) is built **only** from these chunks as they go to the DSP, so it grows at this pace too:
a 10 MB sample's waveform takes about 45-50 s after LOAD TO PROJECT [E]. The bytes pass through the ColdFire's RAM
seconds earlier, during the +Drive to +Drive copy, and nothing looks at them there.

## 2. Which waveform the User sees

| where | what draws it | built from | when |
|---|---|---|---|
| a machine's sample page (SAMP), the +DRIVE browser after LOAD TO PROJECT | `smp_page.c` `waveform` -> `smp_overview(k)`: 100 column peaks; none yet: a dotted line and `LOADING n%` | `overview_add`, called only in `load_poll` `L_READ` for `K_FRAMES`: every 16th frame of each 64 KB chunk **on its way to the DSP** | grows left to right during the slot's send; complete when the sample can play (its entry goes last) [D] |
| the slice editor (EDIT SLICE POINTS, CREATE SLICE GRID), TRIM's zoom | `slice.c` / `rec_dt2.c` -> `smp_hires()`: 1,024 columns + the energy envelope | `analyse_poll`: the slot's frames read again from the +Drive's image, one 64 KB chunk a UI pass, every frame | drawn only when the whole read is done (`an_state` 2) [D] |

The first is almost certainly the User's "loading a sample in the machine" [I: to confirm with the User]. Both are
covered below.

## 3. The chain, step by step

### 3.1 The WAV into the library (computer -> +Drive)

- The computer decodes the file (WAV, AIFF, anything the browser decodes), mixes or keeps stereo, converts to the DSP's
  rate and int16: the Multitone manager's `samples.js` `readAudio` [D]. The DN2 converts nothing.
- By MIDI SysEx: **0.16-0.20 MB/s** [M]; per 512-byte piece ~2.5 ms, of which 1.58 ms is receiving (stock's USB unpack and
  parser), the rest our checksum, the identity hash and the +Drive write [M, `sample-transfer-speed`].
- By our own USB mode (merged in main, e3840d5c): **6.1-6.6 MB/s** for a whole 38 MB sample, 4.7-5.5 for 5 MB; the +Drive's
  writes alone **11.0 MB/s**, the slowest 64 KB block 24 ms [M, `docs/design/system/usb-transfer-mode.md` §9]. The two mode
  switches and the list's new read add **about 10 s** a send, so the manager sends anything under 2 MB by MIDI [M].
- On the DN2, as the frames pass: the library entry's adler-32 and the sample identity (lookup3) [D, `lib.c`, `ident.c`].

### 3.2 LOAD TO PROJECT (the +Drive browser's YES)

`lp_poll` (from `smp_boot`, every UI pass) [D]:

1. **Copy**, one 64 KB chunk a UI pass: `smp_lib_read` (the library entry) into LSTAGE, `image_write` into the pool image.
   No other work on the bytes. The slot's overview is cleared at the end of the copy.
2. **Send** (`one_due` -> `slot_range` -> `load_poll`, the same path as a power-on): the frames read **again** from the
   image, sent, verified; then the slot's entry. The sample plays from then on.
3. Afterwards: the directory page saved when idle (`edits_poll`), the project's list (pools.c). The identity is looked
   up from the library entry, not hashed again [D, `sample-identity.md`].

### 3.3 One 64 KB chunk of the loader (`load_poll`, power-on, project switch, LOAD TO PROJECT's send)

| step | what | time or work | bound by |
|---|---|---|---|
| L_READ (1 pass) | `image_read` 64 KB (stock's driver, CMD18, 64 KiB pieces) | **10 ms** for 64 KB [M, store probe: "the +Drive read 10 ms of it"] | the eMMC through stock's driver |
| | `overview_add` + `slices_add` over the chunk (every slot of every bank checked) | 42,519 instructions mono, 27,629 stereo [M-emu]: ~1.5 ms | |
| L_SEND (3-4 passes) | `smp_tdm` in the audio ISR: one 124-word packet a period; the command, the inserts' packet (every 8th period), FILTER 2, the send pages ... go first | 133 packets; **178 periods** in the emulator with the inserts and the rest going (119 ms) [M-emu]; 89 ms at best [D] | the link |
| | the ISR's cost of a packet | 4,159 instructions a period against 940 idle [M-emu]: +509k a chunk (~18 ms, spread over the ISR) | |
| | then 6 periods for the last packets, seen at the next pass | ~30 ms of waiting [D] | the UI pass |
| ask VERIFY (1 pass) | `smp_command(CMD_VERIFY)`: the command goes 8 times (8 periods) | [D] | |
| L_VERIFY (1-2 passes) | the DSP sums the 64 KB: 256 words a block with voices sounding (64 blocks, 43 ms), 1,024 with none (16 blocks, 11 ms) | 16-48 ms + 5 ms [D, `program.py` verify_step] | the DSP's block; the UI pass |
| | the ColdFire's own sums (`sums`, `le32` called per word) and the slot's byte sum (`l_sa`, `l_sb`, a byte at a time) | **933,686 instructions** [M-emu]: ~33 ms in that one pass | our C |
| next L_READ | set by the verify's pass, done in the **next** pass | one pass lost [D] | the UI pass |
| **whole chunk** | | **240-278 ms** [M, store probe, from RAM and from the +Drive, silent and playing] | the passes |

The UI pass: about 30 ms (the display notes' "a UI pass about every 33 ms"; fits the probe's 3 KB taking ~4 passes) [I].
Seven checks wrong and the loader stops [D].

### 3.4 The slice editor's waveform (`analyse_poll`)

| step | work | |
|---|---|---|
| `image_read` 64 KB a pass (the third read of the same bytes) | 10 ms [M] | |
| every frame: two divides (`(x - an_lo) / an_fb`, the column), the peak, the energy | **1,613,503 instructions a 64 KB chunk** mono (49 a frame), 1,179,330 stereo [M-emu]: ~58 / 42 ms in that pass | our C |
| | about 100 ms a chunk (30 + 10 + 58) [E] | |

### 3.5 Power-on and project opening

- Power-on: the DSP's RAM check (~0.7 s [D, comment]), the tables and the installed lamps' units (K_TABLES, K_LIB:
  their bytes at the loader's rate), then every slot, the kit's first (`load_order`), each chunk as 3.3 [D].
- A project LOAD with per-project pools: the DSP's directory blanked at once; samples the DSP still holds cost nothing;
  each one missing is copied library -> image and sent, as 3.2 [D, `project-pools-research.md` §3].
- Not done on these paths: the identity hash (looked up), any conversion [D].

### 3.6 What is done more than once (LOAD TO PROJECT)

The same bytes: read from the library (1), written into the image, **read from the image again** for the send (2),
**read a third time** for the slice editor (3); summed on the ColdFire twice per chunk (words, then bytes) and on the DSP
once; the overview made from read 2, not from read 1 [D].

## 4. The chain as one timeline (mono int16; a stereo sample of the same length has twice the bytes)

1 MB = 16 chunks of 64 KB, 10 MB = 160. Per chunk 0.26 s for the send [M per chunk, E for the sum], ~46 ms for the copy
(a pass + a 10 ms read + a ~6 ms write: [E], never measured).

| step | 1 MB (11 s mono) | 10 MB (1 min 49 s mono) | tag |
|---|---|---|---|
| computer -> library | 5-6 s by MIDI | 1.6 s of data + ~10 s of mode switches = ~11.6 s (by MIDI: ~55 s) | [M] rates |
| LOAD TO PROJECT: the copy (the waveform blank, `LOADING`) | ~0.7 s | ~7.4 s | [E] |
| LOAD TO PROJECT: the send (the waveform grows) | ~4.2 s | ~42 s | [E from M] |
| **the waveform complete, and the sample plays** | **~5 s after YES** | **~49 s after YES** | [E] |
| the slice editor's waveform (opened after it) | ~1.6 s | ~16 s | [E] |
| power-on, per 100 MB of pool | ~6-7 min (the older documents say 2.5) | | [E from M] |

## 5. The ceilings

| | rate | tag |
|---|---|---|
| the TDM link, raw | 744,000 B/s (0.71 MiB/s); with today's other packets ~550 KB/s | [D], [M-emu] |
| the TDM link with 24-bit units (no tag byte) | ~1.1 MB/s raw | [E] |
| the eMMC through stock's driver, read 64 KB | ~6.5 MB/s | [M] |
| the eMMC, write 64 KB | 11.0 MB/s average | [M] |
| USB, our mode, receive only | 14.3 MB/s | [M] |
| the loader today | 0.24-0.27 MB/s | [M] |

So the loader is at a third to half of its own link; the waveform does not need the link at all.

## 6. Options, each with its expected factor

| # | change | gain [E] | risk | size |
|---|---|---|---|---|
| 1 | **The waveform during the copy**: `overview_add` on LSTAGE in `lp_poll` (clear at the copy's start, not its end); the send no longer redraws it | waveform at the copy's end: 10 MB **49 s -> ~7 s** (7x); with 2: **~2.5 s (~20x)** | low: UI RAM only, nothing the DSP gets changes. Steps: coldfire, unit, the link16 `lib` and `pools` scenarios | ~20 lines |
| 2 | **Several copy chunks a pass**, until ~15 ms of +Drive time (DTCN0) in that pass | copy 1.4 -> ~4 MB/s (3x) | low-medium: a longer UI pass while copying; the driver's lock is shared with stock's tasks | ~15 lines |
| 3 | **Coarse waveform first**: 100 single sectors spread over the sample, before the copy | a rough waveform in ~0.1 s, any size [E: the reads' fixed cost is not measured] | low | ~30 lines |
| 4 | **The verify's maths**: words read inline, the slot's byte sum four bytes a step (same results, checked against Python) | 934k -> ~150k instructions a chunk (6x): ~28 ms less in that pass; the loader ~10 % faster | low (a pure function; the same sums: the DSP's check is the guard) | ~30 lines |
| 5 | **Pass-saving transitions**: the ISR stamps the period a job ends; the pass that sees it asks VERIFY at once; the verify's pass starts the next read and job at once | ~8 -> ~5-6 passes a chunk: 0.26 -> ~0.18 s (1.4x) | medium: the loader's power-on path (boot, bootpoison, machines, engine; the RAM guard) | ~30 lines |
| 6 | **A pipelined loader**: two (three) 64 KB stages; the ISR starts chunk N+1 the period N is sent; VERIFY N runs on the DSP while N+1 is received (separate words: `tdm_rx` and `verify_step` are independent [D]); a failed N is sent again from its own stage; LOAD TO PROJECT sends each chunk from the copy's stage (no second read) | link bound: ~0.55 MB/s (**2.1-2.3x**); power-on 100 MB ~3 min; 10 MB plays ~18 s after YES | medium-high: the power-on path and the RAM guard's view of our loader; every emulator scenario that counts load passes | ~200 lines + emulator updates |
| 7 | **The analysis' maths**: no divides a frame (columns by a counter), 64-frame groups; 2-4 chunks a pass | 1.6M -> ~0.3M a chunk (5x); the slice editor's waveform 10 MB 16 s -> ~3 s (5x) | low: UI only. Steps: slicefine, rec (TRIM), unit | ~40 lines |
| 8 | **Peaks kept with the sample**: the 100 columns (and the 1,024) computed by the computer or as the frames arrive, kept with the library entry; the pool's overview from there | the waveform at once (~0.1 s) at every load, power-on included | medium: a library format addition (lib.c, the manager in Multitone, old entries fall back to 1); data, not brick risk | ~150 lines + Multitone |
| 9 | **Fewer refresh packets during a job** (the inserts' every-8th-period packet rides only when its words changed, as `lou_ride` does) | link +10-15 % | medium: the inserts' heal timing, modulation | ~20 lines |
| 10 | **24-bit units on the link** (the justification known from the magic; all 24 bits data) | link 1.5x: with 6, ~0.8-0.9 MB/s (3.3x today) | high: our DSP receiver (`tdm_rx`), the packet check, every link step; brick-risk steps and the SHARC runner | ~150 lines both cores |
| 11 | **The USB mode kept up for a batch** (no switch per send) | 10 MB import 11.6 -> ~2 s; small files by the fast path too | medium: usbxfer / usbtmp mode handling | separate task |
| 12 | RGPIO byte port into the SHARC's link port 0 (the DT2's road, `drive-library-plan.md` §8) | 10x or more | high, research | a project |

## 7. Ranked plan

1. **Batch A, the User's first priority, low risk** (one batch, one gate after): 1 + 2 + 3 (the waveform: 10 MB ~2.5 s,
   1 MB ~0.3 s after YES), 4 and 7 (the maths: smoother UI during loads, the slice editor 5x). No DSP change, no change to
   what the DSP receives.
2. **Batch B, the playing time**: 5, then 6 (the sample plays 2-2.5x sooner; power-on 2-2.5x). Brick-risk path: its own
   emulator scenarios first (power-on with a full pool, a bad chunk sent again, a LOAD in the middle), then the batch gate.
3. **Later, each on the User's word**: 8 (instant waveforms everywhere), 11 (imports), 9, then 10; 12 stays research.

## 8. The DN2 measurement plan (about 15 min; the session runs it, the User's DN2, nothing flashed)

Use a scratch project; LOAD TO PROJECT writes the pool image and the project's list (+Drive writes the feature always
makes). Tools: `scripts/load_speed_watch.py` (STATUS every 100 ms: state, bytes loaded, retries, MB/s).

1. **The loader alone** (3 min): `dn2samples.py status` (the image's bytes), then `python scripts/load_speed_watch.py --load`:
   the power-on path again, no power cycle. Once silent, once with a pattern playing (VERIFY 4x slower with voices).
2. **LOAD TO PROJECT, 1 MB and 10 MB mono** (6 min; `dn2samples.py lib-list`: ~11 s and ~1 min 49 s at 48 kHz): start the
   watcher, press YES on the +DRIVE browser at once (the watcher's 0 s). The first move of "loaded" = the copy's end; the
   last = the send's end = the waveform complete and the sample playing. A stopwatch on the screen for the waveform is a
   check of the same moment.
3. **The slice editor** (3 min): EDIT SLICE POINTS on the 10 MB slot; on a test build with the test channel, PEEK
   `an_at`, `an_lo`, `an_hi`, `an_state` every 100 ms (their addresses for that build from
   `scripts/load_speed_syms.py`); otherwise a stopwatch from the open to the waveform.
4. **Optional** (2 min): the same 10 MB LOAD TO PROJECT with a heavy pattern playing: the frame guard's counters before and
   after (`tools/dn2diag.py diag`).

Report the printed lines. Expected [E]: step 1 ~0.24-0.27 MB/s; step 2 copy ~0.7 / ~7 s, send ~4 / ~42 s.

## 9. How the counts were made

`scripts/load_speed_syms.py` (in the gate's bench container on the farm) compiles the C chunk again and keeps
every symbol, statics included; it checked that the chunk is byte for byte the committed `waverider_code.json`'s.
`scripts/load_speed_count.py` loads that build over stock 1.12 in unicorn, stubs the +Drive driver (it fills the buffer
from a Python image: the eMMC's time is the DN2's), sets one slot of 5,000,000 mono frames (or 2,500,000 stereo) and
counts: `smp_boot` with the loader in L_READ, then in L_VERIFY with the DSP's status matching, minus an idle pass;
`smp_tdm` a period with a job, against one without; `smp_boot` with the analysis running, minus one without. The idle
pass in that state cost 99,204 instructions, nearly all the identity engine hashing the unnamed test slot 4 KB a pass
(`mt_sid_feed_le`, `block`): an artefact of the test slot having no library id; a library sample is looked up [D].

# Stage 2 (2026-12-25, branch claude/load21b)

The User, on the plan: "i dont care that the waveform is slow in itself. i want the whole thing to be faster ... project
opening with samples, adding a new sample to project, loading a sample from drive+ to machine/sampler, loading sample from
project pool to machine/sampler. all that should be as fast as possible. including any sample processing we might have to
do for grids/werp/stretch etc." On stored waveforms: "that could be an idea yes. just make sure that we will never have
left over/forgotten waveform (maybe store the waveform by hash ...)". Stage 2 adds the paths stage 1 did not cover (10),
the changes built (11), what they measured (12, 13), the stored waveforms' design (14, waiting for the User's OK) and the
DN2 timing plan (15). **[M-emu]** below is `scripts/load_speed_sim.py` (16), unless said.

## 10. The paths stage 1 did not cover

| path | what runs | time | tag |
|---|---|---|---|
| a sample **already in the pool** into a machine (the pool list's LOAD TO TRK, a SAMP turned) | `smp_set_samp_g`: the machine's SAMP set; the DSP holds the frames, the page has the slot's overview from its load | at once (one UI pass) | [D] |
| a **+Drive** sample into a machine (the browser's LOAD TO TRK) | LOAD TO PROJECT (3.2) and then SAMP, set when the slot's send is done (`rec.c` `trk_pend_k`) | as LOAD TO PROJECT | [D] |
| **slice grid, transients** (CREATE SLICE GRID with TR.DET, EDIT SLICE POINTS) | `slice.c` waits for the analysis (3.4: the whole slot read again from the image, its energy steps), then `smp_onsets`; an even grid without TR.DET needs no read | the analysis' time, then nothing measurable | [D] |
| **WERP, STRETCH** (and REPITCH, BARS) | the DSP, live, from the frames as they lie (`dnfw.sampler`, `stretch.SPAN`); no table, no analysis, no pre-render on the ColdFire | nothing at load | [D] |
| **normalise** | only when a recording is saved (`save_poll`, NORM_PEAK; FLEX buffers never); never on a load | not on these paths | [D] |
| **rate and format conversion** | the computer, before the send (the manager's `samples.js` `readAudio`); the DN2 converts nothing | not on the DN2 | [D] |
| **the identity hash** | at import, as the frames pass (`lib.c`); a library sample in the pool: looked up from `DN2H` (2,048 entries a pass); only a pool slot with no library id (a recording) is hashed, 4 KB a pass while nothing else of ours runs | not on the load paths | [D] |
| the **recorder's TRIM** | starts the analysis of every saved take (3.4) | as the analysis | [D] |

So the only processing on these paths is the slice analysis, and it is the grids' (TR.DET) whole cost.

## 11. What stage 2 built (branch claude/load21b, `csrc/sampler/link.c`)

Every byte the DSP receives is the same, in the same place, as before; only when changes.

1. **A chunk ahead** (stage 1's option 6, one deep). While the DSP checks chunk N of a slot's frames, chunk N + 1 is read
   into a second 64 KB stage (the mirror's free `+0x230000`, between the slots' sums and the library's extension) and is
   on the link. A chunk whose check fails is sent again alone, the one ahead after it (it stays read); an image write
   over the chunk ahead drops it (read again later); only the very next chunk of the range still loading is ever taken.
   Directory pages, entries, tables and the rest: one at a time, as before.
2. **No pass lost between steps** (option 5, without touching the audio interrupt: `smp_tdm` is a pinned hot routine with
   no room, `cpage.HOT`). The check is asked in the pass that sees the job sent (until now 6 periods later, in a later
   pass): the command goes out after every packet of the job (one stream, written in order), and the DSP takes a command
   in the block's `recorder()`, after that block's `tdm_rx` (`dnfw.sampler.program` `run_recorder`), so its sums start
   on every word sent before it. The pass whose check passed reads the next range at once (until now: the next pass).
3. **The sums once** (option 4): the VERIFY sums and the slot's byte sums are made as the chunk is read, after its job is
   started (its packets already go), never after the check; the words read in place, the slot's sum joined from the
   chunk's own (the same values: 13).
4. **The slice analysis** (option 7): the same waveform, energy and transients (13) with ~45 % fewer instructions (runs of
   frames that share a column and an energy step, their peak and energy in registers, no divide a frame), and more than
   one chunk a pass while that pass has spent less than 30 ms on it (at most 4).
5. **LOAD TO PROJECT's copy** (option 2): up to 4 chunks a pass while that pass has spent less than 20 ms on them (on the
   DN2 a chunk's read and write take ~16 ms [M rates]: mostly two a pass).

Not built, and why:

- **The waveform during the copy** (option 1): the User wants the whole chain faster, not the waveform sooner; during the
  copy the slot is not yet the machine's.
- **The ISR's stamp** (option 5 as planned): `smp_tdm` grew 28 bytes past the next hot routine's pin; 2 does the same
  without it.
- **Sending LOAD TO PROJECT's chunks from the copy** (the rest of option 6): the copy and the send would overlap
  (10 MB: ~5 s less of ~30), but the copy, the slot's entry, the project's list and the pool switch (`lp_poll`, `one_due`,
  `bk_next`) would all change; next, if the User wants it.
- **Per-slot entries without their own check** (16 one-shots: ~1.4 s less of 4.9): an entry would reach the DSP before its
  frames' check; a behaviour change: the User's decision.
- **Fewer inserts' refresh packets during a load** (option 9, +10-15 %): the inserts' packet code is pinned hot as well.
- **24-bit units** (option 10, link x1.5) and the **RGPIO link port** (option 12): the only roads to an order of
  magnitude on the link; both change the DSP's receiver; research, the User's call.

## 12. Gains, per path [M-emu unless said]

The model's old build gives **0.247 MB/s** for a 10 MB slot's frames: the DN2's 0.24-0.27 [M, store probe], so the model's
pass and link timing fit. "voices" = VERIFY at 256 words a block (a sample voice sounding), else 1,024.

| path | old | 2.1.1 (claude/load21b) | factor |
|---|---|---|---|
| power-on / project open, 1 slot of 1 MB | 5.3 s (5.8 s voices) | 3.1 s (3.1 s voices) | 1.7-1.85x |
| power-on / project open, 1 slot of 10 MB (mono or stereo) | 43.1 s | 25.4 s (25.3 stereo) | 1.70x |
| power-on / project open, 16 one-shots of 60 KB (a kit) | 7.1 s (7.5 s voices) | 4.4 s (4.9 s voices) | 1.5-1.6x |
| the frames alone, MB/s | 0.225-0.247 | 0.38-0.42 | 1.7x |
| per 100 MB of pool at power-on | ~7.2 min | ~4.2 min | 1.7x [E from M-emu] |
| LOAD TO PROJECT 1 MB: copy + send (the sample plays) | 0.7 + 4.3 = ~5.0 s | 0.5 + 2.5 = ~3.0 s | 1.7x [E copy, M-emu send] |
| LOAD TO PROJECT 10 MB | 7.4 + 42.2 = ~49.6 s | 5.0 + 24.8 = ~29.8 s | 1.66x [E copy, M-emu send] |
| +Drive sample into a machine (LOAD TO TRK) | as LOAD TO PROJECT | as LOAD TO PROJECT | |
| pool sample into a machine | at once | at once | |
| slice analysis (grids, TR.DET, the editor), instructions a 64 KB chunk | 1.65M mono, 1.21M stereo | 0.92M, 0.94M | 1.8x / 1.3x CPU |
| slice analysis, 10 MB mono, the UI pass's time | ~15.8 s | ~11-13 s (one chunk a pass when a chunk takes over 30 ms) | 1.2-1.4x [E] |
| with 1 % of packets lost (the retries' path) | | 1 MB 5.5 s, kit 7.4 s: every byte still exact | |

The link is now the limit for long samples: 0.42 MB/s of its ~0.56 left by the other packets (5). For kits, the
remaining time is the passes between small steps: each slot's entry costs a check of its own (~0.09 s).

## 13. The checks, and what they gave

| check | what it proves | result |
|---|---|---|
| `load_speed_sim.py`, old build against new, 1 MB, 16 one-shots, 10 MB mono and stereo, VERIFY 256 and 1,024 | the model DSP's whole pool (400 MB: frames, entries, every page) byte for byte the same; the mirror's overview, slice columns, spans and slot sums the same | identical in every case |
| the same with 1 % of packets lost | the resend path (a chunk failing with one ahead in flight) | every byte exact, 11-14 retries |
| `load_speed_analysis_check.py`, five slots (mono, stereo, on and off a sector, 30k-2M frames) | the slice editor's 1,024 columns, the energy envelope, its length, the transients | identical |
| `ship_gate.py --only` (the farm, the build `NEW.syx`): see the report of this stage | | |

## 14. The stored analysis (DN2Y): decided 2026-12-25, built in 2.1

The User's decisions: store everything the DN2 computes that depends only on the sample's data; 128 transients; made
on the DN2 only, at the first analysis (no background fill); never a record made by a computer or another program; a
record that does not match its key is ignored and made again; stale records swept; the energy envelope not stored.

What it gives: the slice editor, CREATE SLICE GRID with TR.DET and TRIM's first view open at once for a sample analysed
once before (today the whole slot is read again from the image: ~11-13 s for 10 MB after 2.1's loader changes, 12).
No byte the DSP receives changes.

### 14.1 What depends on a setting (nothing in the analysis) [D]

- The analysis (`link.c` `smp_analyse`, `an_scan`) reads only the slot's frames: their number and their format (mono, or
  stereo's louder side, `st_loud`, no setting). Its outputs: the fine waveform (`HIRES`, 1,024 column peaks) and the
  energy envelope (`ENV`, one value an energy step of `an_hop` frames, `an_hop` = frames / 16,384 + 1, 64 at least).
- The transient finder (`smp_onsets(out, most)`) has fixed constants (a fourfold jump over the last four steps, a floor
  of 1/10,000 of the peak, 50 ms apart); its only input is MOST, the grid's count, and it walks the envelope in time
  order and stops at MOST: its answer for N is the first N of its answer for 128. TR.DET only chooses between it and an
  even grid (which needs no read).
- Not data-only, not stored: the slice columns (`SCOL`, from the slices), deep zoom's frames (`smp_fine`, read live).
- The energy envelope (up to 64 KB a sample, ~1 GB for a full library) is not stored: its one reader is the transient
  finder, whose exact output for every count up to 128 is.

### 14.2 A record (3 sectors, 1,536 bytes)

| at | bytes | what |
|---|---|---|
| 0 | 4 | magic `DN2Y` |
| 4 | 2, 2 | version 1; the record's sectors (3) |
| 8 | 4 | the key's identity: lookup3 of the frames (Multitone's sample identity, bit 0 set) |
| 12 | 4 | the key's PCM bytes (frames x bytes a frame) |
| 16 | 4 | the format (1 mono int16, else stereo int16) |
| 20 | 2 | transients stored (1..128) |
| 22 | 2 | the overview's state (1: the 100 columns are the slot's whole send, 0: none) |
| 24 | 4 | CRC-32 of the 1,536 bytes with this field zero |
| 28 | 4 | 0 |
| 32 | 100 | the overview (`OVW`, as a slot's send makes it) |
| 132 | 256 | the transients, as energy steps (u16: the frame is the step x `an_hop`; the first is 0) |
| 388 | 124 | 0 |
| 512 | 1,024 | the fine waveform (`HIRES`) |

### 14.3 Where it lives, and how it is found

- **`0x5F0000..0x5FC000`** (Wishes' range, owner 3; the old place of the bank lists 64..127, which v0.69.2 moved to
  `0x6F0800`): one store header at `0x5F0000` (magic `DN2Y`, the store's version 1, the buckets 16,384, the record's
  sectors 3, a CRC), then 16,384 buckets of 3 sectors. Multitone's register: `DN2Y | 3 | 0x5F0000..0x5FC000`.
- **By hash.** Bucket of an identity H: (H >> 1) mod 16,384, then the next ones, 8 at most (linear probing). The key is
  the identity, the PCM bytes and the format; a pool slot's identity is the identity engine's (`ids.c`). Only a slot
  that came from the library (it has a LIBID) gets a record: the engine keys a recording's identity by its place and
  length, not its frames, so a new take of the same length in the same slot would look like the old one.
- **The directory in RAM** (the mirror's `+0x240000`: each bucket's identity, 16,384 x 4 bytes, and at `+0x250000` its
  PCM bytes, two arrays: the ColdFire has no 8-byte scaled index) is read once a boot, only in a UI pass where no sample
  load and no analysis reads the +Drive (`link.c`'s UI pass: `smp_lstate` idle or done, `an_state` not running): 42
  buckets (63 KB) a pass, 391 passes in all; until then no record is used or made. A lookup is then RAM only, plus one 3-sector read of the record itself.

### 14.4 When it is read, made and removed

- **Read** when an analysis starts (`smp_analyse`): the slot's identity known, the directory read, a bucket with the
  same key, and its record reading back whole: magic, version, sectors, CRC, the same key as the slot's (identity, PCM
  bytes, format), the transients' count 1..128, each step under 16,384 and rising. Then the fine waveform and the
  transients are the record's, the analysis is done at once (no read of the frames), and an empty overview of the slot is
  filled from it. Anything else: the record is not used, the analysis runs as before.
- **Made** when an analysis ends (`an_state` 2) and no good record was read: its fine waveform, its first 128
  transients and the slot's overview (when the slot's send was whole), into the key's bucket (its own, else the first
  empty of its 8, else the first of them). One write of the record, then the directory in RAM. A torn write fails its
  CRC: never used, made again.
- **Only on the DN2, only by this code**: no link command writes the range (every link write path has its own range
  check: the library's, the pools', the slots'); the record's every field is checked when read; a record whose key or
  CRC does not match is never used and is written over at the next analysis of that sample.
- **Removed (the sweep):** once a boot, after the directory is read, the library's list read and every used library
  entry's identity known (the identity engine's sweep): the live set is every library entry's identity and every pool
  slot's; each bucket whose key is in no chain of a live identity has its record's first sector written with zeros, one
  a UI pass while nothing else of ours reads or writes. Again after a library entry is deleted. A sample in no library
  and in no slot of the current project (another project's recording) loses its record: made again at its next
  analysis.
- **Never written:** until the bank lists' move is done (the move record's DM_BLB bit: a DN2 whose lists were never moved
  still has them at `0x5F0000`); while an erase runs (`smp_er_lock`); when the store header is not ours (another magic,
  an unknown version, a bad CRC, anything but all zeros or all ones for a fresh one): the store is then absent this boot
  and its range left alone (Multitone's data rule).

### 14.5 ERASE, Multitone, old firmware

- ERASE THIS FIRMWARE'S DATA erases the range (its header first, `erase.c` job 5); after it the records are made again.
- Multitone's part: the register's line (a branch of the Multitone repository, not pushed), and the two identity
  helpers the store asks (`mt_ids_pool_hash`, `mt_ids_lib_hash` in the kit's `ids.c`, Wishes' own copy linked: SV_OWN).
- An older Wishes never reads the range; stock never does.

## 15. The DN2 measurement plan (about 15 min; 2.1 rc2 against a load21b test build; nothing flashed)

Before it: the load21b build passes the guest quick checks (preflight, rebuild, coldfire, boot from reset: 13) and is
installed into a free test slot (20 or above; rc2 stays in slot 22). Same scratch project for both, holding a 10 MB mono
sample, a 1 MB one and a 16-one-shot kit; no pattern playing unless said. `scripts/load_speed_watch.py` prints state,
bytes loaded, retries and MB/s every 100 ms.

| # | what | on rc2 (slot 22) | on load21b | expected [M-emu] |
|---|---|---|---|---|
| 1 | boot the slot, open the project: `load_speed_watch.py --load` from the YES of the project LOAD to idle (2 min each) | time, MB/s, retries | the same | 10 MB slot 43 -> 25 s; 0.24 -> 0.42 MB/s; retries 0 |
| 2 | the kit project opened (1 min each) | time | | 7.1 -> 4.4 s |
| 3 | LOAD TO PROJECT of the 1 MB sample, then of the 10 MB one (the watcher from YES; 3 min each) | copy end, send end | | 1 MB 5.0 -> 3.0 s; 10 MB 49.6 -> 29.8 s |
| 4 | EDIT SLICE POINTS on the 10 MB slot (a stopwatch from the open to the waveform; 1 min each) | | | ~16 -> ~11-13 s |
| 5 | 3 again with a pattern playing (the VERIFY's slow case; the frame guard's counters before and after, `tools/dn2diag.py diag`) | | | no frame lost; times as 3 or a little slower |

Pass on the load21b build: every step at least as fast as rc2, retries 0 (or the same as rc2), the samples play, the
frame guard's counters unchanged. Any retry seen only on load21b: stop and report.

## 16. How stage 2 measured

`scripts/load_speed_sim.py` loads a build's own C chunk (compiled again with every symbol, `scripts/load_speed_syms.py`)
over stock 1.12 in unicorn, runs `smp_boot` as the UI pass and `smp_tdm` as the audio interrupt: the interrupt runs for
the periods each pass's work took (instructions / 28,000 a ms plus the +Drive's measured 10 ms a 64 KB read and 5.8 ms a
64 KB write), at the pass's own +Drive calls, jobs and commands, so the order the two see each other in is the DN2's; then
45 periods for the UI's own work. The model DSP decodes each period's packet as `dnfw.sampler.program`'s `tdm_rx`
(tag, magic, checksum), writes it into a 400 MB model pool, takes CMD_VERIFY and sums `verify_words` a block as
`verify_step`, and answers through the status words. `--loss` drops packets at random. Each case prints its time, the
passes, the retries and the sha-256 of the whole model pool and of the mirror's pages (overview, slice columns, spans, slot
sums). `scripts/load_speed_analysis_check.py` runs `smp_analyse` to its end on five slots and prints the sha-256 of the fine
waveform and the envelope, the transients and the instructions.
