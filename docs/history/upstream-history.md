# Upstream's version history (De-Pattern/dn2mk2-firmware)

One section per upstream version, newest first: its date, tag or source commit, the published firmware's sha256 (FIRMWARE.md), the room it leaves in the OS's 2 MiB USB upgrade buffer (measured on the published `.syx` with that tag's `dnfw.safety.usb_upgrade_bytes`), what it brought (FIRMWARE.md's table, its own words), and what it changed for our series. Each new upstream release adds its section here.

## v1.06 · OWNCOST

- **Released:** 2026-12-16
- **Commit:** tag `v1.06` = `08c1af9c` (source `1df2edcd`, branch `stab/ownrecord`)
- **Firmware:** `DN2mod_v1.06_OWNCOST_OS1.11.syx`, sha256 `4f2b98ce1470dad3f3447b59b5d954bb01ae1ac0c9ff075c256e1bdf024b4db7` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Each PERC and Monomachine machine's worst block, measured in the emulator (`dnfw.perc.costs`, 160 words at DDR 0x81218000: PERC by its TYPE knob, a Monomachine machine at 128 + its type), as the floor of the load guard's expectation from a machine's first note (audit F27, F29); a block bringing another machine is expected at its worst x 1.25 + RESET_COST (36,000)
  - Each slot's own record of what its machine cost (audit F31, trial B), falling 1/64 a block: the table is the first guess, not a ceiling, so a heavy machine (TRX-CY, DPRO-DENS, VO-6) beside ringing samples is not locked out
  - A machine change left out keeps its key with PENDING and an eased expectation, so a PERC/Monomachine track whose machine changed while 6+ ONESHOT voices ring plays again within a few blocks (audit F29)
  - Gate parts `lockout` (F29/F31) and `lateguard` (F30); the audit scripts `audit_locked_out.py`, `audit_late_guard.py`; an `announce.yml` workflow for non-release posts
- **Release note** (`releases/v1.06.md`)
- **For us:** Merged in up106, for Wishes 1.1.1 (first built as the test build 1.1.2; the release is 1.1.1). The guard's v1.06 floor went into our `_expect_floor` (GKEYS/GPEAKS/GKEY_NOW names); in Wishes only PERC slots read it: our Monomachine-style machines (the MONOMACHINE type, FM+, ANALOG 2, DRONE, SOPHIE, TB303, PLAITS, DRUM, JUNO) keep PLAITS' start-bound path, which never reads the table. The record (GRECS) sits at +0x2DC0 of the Monomachine scratch, under GKEYS (`guard.RECS_OFF` -0x40; upstream's +0x100 is our TYPES_OFF). The table at upstream's DDR address (free here since 2026-11-12) as a DDR span; `costs.table` gives our own machines and the types past it FLOOR, as before (one MONOMACHINE type carries SID, the DIGIPROs and VO-6 by ENGN: its word is SID's). `lockout` and `lateguard` joined `gate_sharc.py` and the m5 runner. It takes 1,112 B of the DSP upload (2,183 B left; 458 B of it PERC's code). `announce.yml` runs only in De-Pattern/dn2mk2-firmware, as `discord-release.yml`. Upstream's FIRMWARE.md and VERSION not taken.

## v1.05 · PAGEFLIP

- **Released:** 2026-12-15
- **Commit:** tag `v1.05` = `f6b09b40` (source `e542d8e7`, branch `stab/pirun`)
- **Firmware:** `DN2mod_v1.05_PAGEFLIP_OS1.11.syx`, sha256 `d96eebb7dd8f7e3bc33e928da04f98ca6837a694cd51e9cabcb7479929ae1a1a` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Page flip (audit F28): stock's audio task, on a skipped pass, never flipped its output page word (DM 0x268a38), so every later block wrote the page being played until a power cycle. `page_slip.asm` (at sw 0x16f6c0) flips it on the skipped pass and counts it in SLIPS (guard + 0x34); the SHARC runner's `pageslip` step (`scripts/sharc_page_slip.py`) checks stock slips and the build does not
  - The sample voices' output guard (`sampler.program.out_guard`, Q-D-28): every sample held to +-OUT_LIMIT, a non-finite one zeroes the block, ends the voice and is recorded in BLOWN
  - The load guard ignores a frame length that is not a normal block's (audit F30); a voice's peak cost starts at FLOOR at a machine change, not 0 (audit F27)
- **Release note** (`releases/v1.05.md`)
- **For us:** Merged in up105, for Wishes 1.1.1. `page_slip.asm` moved to 0x2deb80 (sw 0x16f5c0, in idle_load.asm's padding): upstream's 0x2ded80 is inside our entry_mark.asm (144 B, to 0x2ded90) and no 64 B of NOPs would follow it before the lookup; SLIPS stays at guard + 0x34 (free in ours); its span, objects and section-7 patch joined our `dsp.py`; `pageslip` added to our `gate_sharc.py` parts and the m5 runner's steps. out_guard, F27 and F30 auto-merged (F27 under our GKEYS/GPEAKS names).

## v1.04 · PREVIEW

- **Released:** 2026-12-15
- **Commit:** tag `v1.04` = `5a2e7a9a` (source `cf43c3c9`, branch `stab/q28`)
- **Firmware:** `DN2mod_v1.04_PREVIEW_OS1.11.syx`, sha256 `98d3d9dbff4fb91a9a2f4131958eac72fac3a82d6d84e40de54505b363010db8` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Sample preview from banks B, C and D (Q-D-28, audit F26): the recorder's preview read bank A's slot 127 for any slot past 127; now the slot's own bank page (its magic checked) and `entry_check`, so a bad entry previews nothing
- **Release note** (`releases/v1.04.md`)
- **For us:** Merged in up105. Our preview has no rate (upstream's `pvstep`/`pvpos` words are not in ours): the page's magic is held in R9 instead of `pvpos`, the rest as upstream; `test_sampler.py`'s v1.04 case comes in.

## v1.03 · OWEDLIFE

- **Released:** 2026-12-14
- **Commit:** tag `v1.03` = `12909417` (source `decfc194`, branch `stab/f24`)
- **Firmware:** sha256 `e261c372d15794a84f2724a761e2c1c79ca2192ee2d0deb1c42c3c81bb957c7e` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - A carried note (v1.02) waits at most OWED_LIFE = 8 blocks (about 5 ms), then is dropped as before v1.02 (audit F24; OWED_AGES, a word a slot)
- **Release note** (`releases/v1.03.md`)
- **For us:** Merged in up105, with v1.02's words (below).

## v1.02 · OWED

- **Released:** 2026-12-14
- **Commit:** tag `v1.02` = `238a6692` (source `be5f6f37`, branch `stab/f21`)
- **Firmware:** sha256 `87d794ac544a84a13004af295ee799eace73f58a353355a871394c94039c2bb3` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - A PERC or Monomachine note left out on its strike block is owed to the next block (audit F21): TRIG_EFF = the frame's trigger word | OWED, built at PERC's entry; `guard.around` sets OWED for a voice it leaves out on a block its trigger is set
  - PERFORM switched off (`perf.c` PF_ON 0, `pf_off`): [MOD] + [FX] opens nothing of ours, no macro offset reaches a sound; the macros records are still read and written. The gate's perform and performrec steps check the off state
  - GUARDW: a window heard in the same period reads age 0, not 0xFFFFFFFF (audit F22, `link.c`)
- **Release note** (`releases/v1.02.md`)
- **For us:** Merged in up105. Upstream's TRIG_EFF, OWED and OWED_AGES words (0x32D0..0x3320 of the Monomachine scratch) fall inside our frame guard's words (`perc.fresh`): ours are at 0x2E90, 0x2E94 and 0x2EA0..0x2EE0, the free head between GKEY_NOW and LASTS. TRIG_EFF is built by `perc.program.trig_eff`, mnm_ages' first act (upstream builds it in `program()`), so every model that runs mnm_ages builds it once. Besides upstream's readers, our `pairs.py` partner check reads TRIG_EFF (an owed note is a trigger); PARA's prepass keeps the frame's word. **PERFORM off is taken as upstream's** (the User's ruling, 2026-12-18; our MACROS does not use PERFORM); `pf_off` joined our link entries and symbols. The GUARDW fix is not taken (no GUARDW in ours); upstream's fastpaths control is not taken (`test_interrupt_fastpaths.py` stays deleted since v0.79.1).

## v1.01 · RELATCH

- **Released:** 2026-12-14
- **Commit:** tag `v1.01` = `455c52bd` (source `99ecc6e4`, branch `stab/qd23`)
- **Firmware:** `DN2mod_v1.01_RELATCH_OS1.11.syx`, sha256 `cefb2fc1640e5c9661a65775c250ecf2fc8112fabfa47d9213fd574b7b9a7902` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - GRID and SLICE (Q-D-23): a change of SLICE SELECT in a note's first 24 blocks still takes the note again (a step lock arriving a block late plays the locked slice), but the window stays the note's first: an LFO on SLICE SELECT no longer restarts the note every block for as long as it runs (`sampler/program.py` `relatch`; `test_sampler_relatch.py`'s modulated-SLCE case)
  - GUARDW (`dn2diag.py guard`): the reply copies a window again if the audio interrupt refreshed it during the copy (`link.c`, audit pass 4)
  - `scripts/audit_reserve.py`: `--tracks heavy`, `--tracks sweep` and the `storm` scene, overruns and recovery reported (audit F12)
- **Release note** (`releases/v1.01.md`)
- **For us:** Merged in up101. The re-latch fix auto-merged into our `relatch` (same structure as upstream's); `smp.asm`/`smp.json`, `sharc_code.json` and `waverider_code.json` regenerated with our generators (`DNFW_MOD_DATE=2026-12-14`). **The GUARDW copy fix is not taken:** our `link.c` has no GUARDW (`smp_gwin`, not taken in v0.97), so it has nothing to apply to. `audit_reserve.py` comes in as is. VERSION and FIRMWARE.md stay ours.

## v1.00 · HARDENING

- **Released:** 2026-12-13
- **Commit:** tag `v1.00` = `dc6946ba` (source `e16353c7`, branch `stab/f17`)
- **Firmware:** `DN2mod_v1.00_HARDENING_OS1.11.syx`, sha256 `e4f543da30c3fd19281a255b3d23e1ce1117db95475655225134038789721f0d` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - DPRO-WAVE, DPRO-DDRW and DPRO-DENS (stability audit F17): a wavetable-build cursor whose sample index is inside v0.98's range check but past its own pass's length (N = 1024 >> max(l - 1, 0)) restarts the build, so the build never writes outside its table; bit-exact to v0.99 from a clean start. `test_dpro_cursor.py` gains the in-range sweep
  - Unit test `test/test_zero_at_load.py` (audit F18) in the gate: every DSP word the firmware assumes is 0 at power-on lies in a span the DSP image loads, as zeros (the DIGIPRO cursor, the table fill, the guard's words, the slots' rests/strikes/fades/peaks, the fast link's packet)
  - `guard.around`'s note (audit pass 5): a call with the per-slot keys must also give rests or struck; `tools/dn2diag.py guard` asks a window again when its age reads 0xFFFFFFFF (audit F22)
- **Release note** (`releases/v1.00.md`)
- **For us:** Merged in up099; arrives in the next Wishes release (after 1.1.0). The DIGIPRO bound auto-merged as is (PERC's DSP objects regenerated). `test_zero_at_load.py` ported to our layout and kept in the unit step (blocking): our Monomachine-scratch tables are not in upstream's order (LASTS/AT/RUN at +0x2F00, GKEYS/GPEAKS/GKEY_NOW at +0x2E00), so each is listed by its own size; it also checks the words our own code documents as zero at load (PARA's area with INIT and FREE, PERC's block clock and the hats' choke words, the velocity attenuations, the recorder's GAIN words, the inserts' skip counts, the debug monitor's staging block). `guard.around`'s note is written with our names (`gkeys`; our `keys` stays PLAITS' start bounds). `dn2diag.py`'s retry comes in, but `dn2diag.py guard` still does not work on Wishes (GUARDW not taken, v0.97). VERSION stays ours.

## v0.99 · CHORDS

- **Released:** 2026-12-13
- **Commit:** tag `v0.99` = `24a79357` (source `9e8a3d21`, branch `stab/f3`)
- **Firmware:** `DN2mod_v0.99_CHORDS_OS1.11.syx`, sha256 `e816672c04a88b568a11f0839284baf79e65b11ceeb67cc34b524aa3696fec8d` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The frame guard plans each voice at its own cost (stability audit F3, F19): a PERC or Monomachine voice is expected at the most its machine has cost in that slot x 1.25 (at least 12,000; FLOOR while the slot's peak is unknown or a note brings another machine), not a flat 60,000; the slot's peak falls by 1/1024 a block it runs and by a quarter a block it is left out. A sample voice struck while it still rings reserves x 2.125 of its last cost, a ringing one x 1.25 at most SMP_FLOOR. In upstream's chord test the dropped voices fell from about 8 every 8 blocks to under 0.5
  - New SHARC part `slotedge`: every machine-page slot at its edge words (0, 0x7F00, 0x8000, 0xFFFF), as MIDI CCs can leave them: finite, bounded, clean after the defaults, and every word past a slot's top plays as the top
  - `scripts/audit_reserve.py` (the guard's reserve over a long scene, `--poke` for F19's forced peak); the memory map's footprint grows by the guard's new words
- **Release note** (`releases/v0.99.md`)
- **For us:** Merged in up099; arrives in the next Wishes release (after 1.1.0). Upstream's per-slot machine key and peak (GKEYS, GPEAKS, the key now) sit at +0x3240..+0x32C4 of the Monomachine L2 scratch, inside our frame guard's words (`perc.fresh`, +0x3200..+0x3324): here at +0x2E00..+0x2E84, in the free head under LASTS. `guard.around` keeps both behaviours: its `keys` stays PLAITS' start bounds (ours), upstream's arguments are named `gkeys`, `gpeaks`, `gkey_word`. A slot whose start bound is 0 (PERC) takes upstream's expected floor; every Monomachine-style machine keeps our PLAITS path (1.25 x its measured cost, at least PLAITS_FLOOR, the start bound in a note's first blocks: vo6poly, 2026-12-06), which already planned those voices at their own cost. The slot's key and peak are written for every slot, as upstream's. The sample voices' x 2.125 / at most SMP_FLOOR merged as is. `slotedge` joins our SHARC parts.

## v0.98 · CURSOR

- **Released:** 2026-12-12
- **Commit:** tag `v0.98` = `31b46a32` (source `165147fa`, branch `stab/f15`)
- **Firmware:** `DN2mod_v0.98_CURSOR_OS1.11.syx`, sha256 `aca63f5183f2553e059a8c4218566d777e4f3ebbd1d8d6dd2b0e9c298dff6594` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - DPRO-WAVE, DPRO-DDRW and DPRO-DENS: a wavetable-build cursor that makes no sense (wave past 0..32, pass past 0..9, sample past 0..2047, copy flag not 0/1) restarts the build from the beginning, and the machines play only at exactly "done" (stability audit F15; `dnfw.mnm.dpro.build`/`ready`)
  - Unit test `test/test_dpro_cursor.py` (a cursor of all ones rebuilds inside the bank, to the same words); the runner's `persist` gains controls (`DNFW_PERSIST_ONLYSTOCK`, track 0 silent during the load)
  - v0.99's note corrects it: on a unit the DSP load clears the cursor at every power-on, so no earlier version wrote outside its table at power-on
- **Release note** (`releases/v0.98.md`)
- **For us:** Merged in up099; arrives in the next Wishes release (after 1.1.0) as is (`dpro.py` auto-merged); `test_dpro_cursor.py` joins the gate's unit tests.

## v0.97 · GUARDW

- **Released:** 2026-12-12
- **Commit:** tag `v0.97` = `c6d23acf` (source `68ff9510`, branch `stab/guardw`)
- **Firmware:** `DN2mod_v0.97_GUARDW_OS1.11.syx`, sha256 `0548ba57df2b44f33558d09e3ef1389d29cb1e1ad11d19ab3589248cf744edb9` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - A read-only load readout: the DSP sends its frame guard's 80 words in five windows of 16 in the idle packet's units 23..55, the ColdFire keeps the latest and answers SysEx 37 GUARDW (link 11); `tools/dn2diag.py guard` reads it (`tools/anymidi.py`: macOS and Linux)
  - Gate step `memmap`: every SHARC part runs under `scripts/sharc_memmap.py`, a recorder of DSP data accesses; the build fails if our code shares memory with stock outside `docs/memmap.json`'s reviewed shares, or an object touches memory outside its spans in `docs/memmap-footprint.json`
  - The runner's `persist` measured at each voice's own output; `costsweep` (each machine's cost over knob settings, a measurement)
- **Release note** (`releases/v0.97.md`)
- **For us:** Merged in up099; arrives in the next Wishes release (after 1.1.0). **GUARDW not taken** (main's decision, 2026-12-13): on our line the idle packet's units 23..62 already carry our telemetry (insert skips, each slot's cost, the A2 filter counts, the inserts' skips, steals, insert room, TAIL), SysEx 37 lies in our test channel (33..43), and the link has no free word. `tools/dn2diag.py` comes in unchanged, but **`dn2diag.py guard` does not work on Wishes**: SysEx 32 (our telemetry frame) gives the same data (each slot's cost, TAIL, the steals). link.c, the sampler's idle packet, `cpage.py` and `sampler/live.py` stay ours; the runner's `tdm` GUARDW check is left out. **`memmap` taken as a blocking step**: every SHARC part writes its record (`out/memmap/`, also in `--only` and `gate_parallel.py` runs, which copy each passed part's record back to the tree); the step merges them outside the runner's block, so a full run whose parts were reused still checks them, and refuses a record not made on this tree's DSP objects (`--same-code`, `sharc_code.json`'s sha256). `docs/memmap*.json` are the step's inputs only (a part records without reading them). Upstream's footprint reviews only its six objects: ours is to be written from the batch's per-step records (`sharc_memmap.py --merge ... --draft DIR`: the draft footprint and every NEW range and clash for review) and committed before the batch's one full gate.

## v0.96 · RECCLEAR

- **Released:** 2026-12-11
- **Commit:** tag `v0.96` = `5a0ecbc4`
- **Firmware:** `DN2mod_v0.96_RECCLEAR_OS1.11.syx`, sha256 `d33c2b106fb23c5a296ec052e0968ae0e1abffe589fbcdfe9534a6fc0f8c25ff` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The Monomachine machines (SID 6581, DPRO-WAVE/DDRW/DENS, VO-6, FM+STAT/PAR/DYN) follow SETTINGS > SYSTEM > MASTER TUNE like the Digitone's own (PERC's program; runner steps `mtune`, `tunewords`, `persist`)
  - Live recording clears each recorded step with one call to stock's flag setter instead of five (Ericxgao, PR #6 item 1; `csrc/sampler/recclear.S`, `docs/record-clear.md`); gate step `recclear`, the same live take with and without it compared byte for byte
  - Gate step `fastpaths`: PR #6's compiled checks of v0.79's lock scan and PERFORM / tuning idle paths; `scripts/sharc_memmap.py`, a trace of which DSP words stock and upstream's code touch
- **Release note** (`releases/v0.96.md`)
- **For us:** Merged into series 1.1.0 (cuebus, 2026-12-11). The step clear's stock sites are where 1.12 holds the same bytes (`port_os112.py`: 15 same); `emu_recclear.py`'s RAM window covers 1.12's patterns (+0x1000). MASTER TUNE taken with the DSP objects regenerated; `mtune` in our runner's steps. `fastpaths` and its test not taken: PERFORM's and tuning's idle paths were dropped in our v0.79.1 merge (the User's rule: only the worst-case frame counts).

## v0.95 · SPEED

- **Released:** 2026-12-10
- **Commit:** tag `v0.95` = `6565976a`
- **Firmware:** `DN2mod_v0.95_SPEED_OS1.11.syx`, sha256 `b0586f57f9c3bc51ae829b2a7e08816de682e422c92e54852664eb7a8a12b1ea` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The same sound in fewer DSP steps (after kittito's v0.649 notes): loop counts stepped down with the ALU's decrement (`Prog(fast=True)`, PERC's and the sampler's programs), the Monomachine voice ranking's counts in registers with a conditional increment (`if_inc`), the output guard's constants in registers and one exponent test a block, a leaf subroutine's return address straight into I12 (one instruction a call; RIFT v0.54); every sound bit-identical to v0.94
  - Gate: `heaptrap`, the heap trap's negative control (`scripts/emu_heaptrap_control.py`: stock's free on the allocator's own state must fail its process); the `symbols` check reads each C file with its whitespace folded, any address name, and refuses a typedef of a pointer-returning function pointer
  - `scripts/emu_cushion.py`, a measurement of the frame guard's cushion on a moving clock (not a gate step)
- **Release note** (`releases/v0.95.md`)
- **For us:** Merged into series 1.1.0 (up095). Our loops already counted down with DEC since 2026-11-10, and our Monomachine ranking (six slots a pass, 2026-11-12) and output guard (the NaN test as a sum, four samples a pass, 2026-11-12) were already shorter than v0.95's: ours kept, `fast` accepted and unused, `dec(d, a=None)` serving both spellings, `inc`/`if_inc` added. The leaf call's direct I12 merged in, for every program `dnfw.perc.dsl` writes: PERC's (perc, perc2a), the sampler's, and our effects' (fdn8, inserts, inspost, insbus, jsend, xdly), all regenerated (cz, gran and rings are not shipped and their generators no longer run). The typedef rule refused our popups' name and icon callbacks (`wpop_name_fn`, `msel_icon_fn`, ...), which hold only our own gcc-built functions: the check now refuses such a typedef where a stock routine can reach it (a cast to its name, or a variable of it set to an address; `ptr_tdef_use`).

## v0.94 · FADEIN

- **Released:** 2026-12-09
- **Commit:** tag `v0.94` = `6dde1f3f`
- **Firmware:** `DN2mod_v0.94_FADEIN_OS1.11.syx`, sha256 `32fa19c59cc47cbb196592433530980be3b524d264b5fb243407a4d5aa10a968` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - A PERC voice the frame guard left out for a block (since v0.91 it fades out) fades back in over its next block, `(j + 1) / 32` a sample, when no note was struck there; a note struck on that block keeps its attack (`perc/guard.py` `_fade_in`, `around(trig=)`; `program.py` passes `TRIG_WORD`)
  - Gate: the SHARC runner's guard case checks blocks 4 and 6 of the ALT case are the model's block faded in, exactly (`sharc_waverider_m5.py` keeps `model_out`)
- **Release note** (`releases/v0.94.md`)
- **For us:** Merged into series 1.0.1 (up094, with v0.92 and v0.93). Taken whole; `_fade_in` beside our insert-pass helpers in `guard.py`, `around()` keeps our `keys`/`admit`/`reserve` and gains `trig`. The fade in put section 7 87 B over the uploader's 1,048,575 B: `perc/outline.py` MIN_GAIN 50 -> 35 (more outlining in PERC's event code only; margin +121 B). PERC is not Elektron's code: `stockout` is unaffected by design.

## v0.93 · ROOM

- **Released:** 2026-12-09
- **Commit:** tag `v0.93` = `bb859515`
- **Firmware:** `DN2mod_v0.93_ROOM_OS1.11.syx`, sha256 `26ba82906a48dced2b0d99cfdced1f8d7b5f2a1390b7f24155804186b2d43b34` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The parameter slides' working memory (`sl_v`, `sl_cap`, 11.5 KB of zeros in the page renderer's image) moved to the pool's mirror RAM at +0x440000 / +0x444000; the mirror is not cleared at power-on, so the smoother reads a voice's slide only while its `sl_on` flag is set and `sl_cap` only after `capture()` (`csrc/slides/slide.c`); 1,440 -> 13,056 bytes free in the renderer
  - Two gate checks against the USB MULTI power-on crash's kind: `symbols` refuses a stock routine cast to a function returning a pointer (stock returns in d0, gcc reads a0); every emulator step runs under `emulib/heaptrap.py` (a free inside the allocator's state, a double free, an unaligned free fail the step); `dn2_memset`/`dn2_memcpy` return void; `test/test_heaptrap.py`
  - `emu_slides.py`: sl_v/sl_cap start as garbage, a planted dangerous slide on a voice that never slid must stay untouched; `emu_waverider_menu.py` maps the mirror whole
- **Release note** (`releases/v0.93.md`)
- **For us:** Taken. Our `sl_on` is a byte a voice (sram-r2a), not upstream's bit mask: kept, with v0.93's move of `sl_v`/`sl_cap`; our velocity fix (`sl_smooth`'s type test 5..`SL_TYPES_LAST`) kept. Mirror +0x440000..+0x448000 holds nothing else of ours (every `SMP_MIRROR + ...` in csrc checked; the `rammap` step). `heaptrap.py` is written in 1.11's addresses through upstream's `dnfw.osport`, which this tree does not have: ported to 1.12 (`0x4012049A` malloc's rts, `0x401204CE` free, state `0x4029F0E0..0x4029F100`; read in 1.12's image). The new `symbols` check found one of ours: live control's `MSG_ALLOC` (`csrc/livectl/rt.c`, stock `0x40025E0A`) read the message's address from a0, which holds only its offset in the ring (the old build wrote its own MIDI-out message at 20 x the index, near address 0); now u32 and cast, the build reads d0.

## v0.92 · POOL

- **Released:** 2026-12-08 (tag) / 2026-12-09 (FIRMWARE.md)
- **Commit:** tag `v0.92` = `79a750e3`
- **Firmware:** `DN2mod_v0.92_POOL_OS1.11.syx`, sha256 `c7934bcb5d8eec2a96edc30ea4d68693af6eacae9205e3d7135733649794e189` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - POOL FULL in a new project fixed: only when the pool is otherwise full, a load may take the room of another project's samples that the +Drive library still holds (recordings and samples with no library copy keep theirs); that project's samples come back from the library when it opens (SAMPLES COMING BACK; a slot stays silent until its sample is back) (`pools.c`, `link.c`, `lib.c` `smp_lib_cap`)
  - Every slot that fails its sum is read a second time before it counts as changed
  - LOAD TO PROJECT's queue and the library's used bits moved from the renderer's image to the mirror (+0x7E000, +0x7D400)
  - Gate: `emu_pools.py` facts 14, 14a, 14b, 14c
- **Release note** (`releases/v0.92.md`)
- **For us:** Taken. One conflict each in `lib.c` (our `le32`, upstream's `smp_lib_cap`) and `link.c` (our queue comment, upstream's queue in the mirror); the export lists gained the 13 `smp_pl_*`/`smp_bk_*` symbols. The SAMPLES COMING BACK notice goes in our MESSAGE box (`lc_msg_local`, the User's ruling of 2026-12-02/03) instead of upstream's title-bar pop-up at 1.11's `0x446478c8` (1.12: `0x446488c8`); the box holds 20 letters, so the count is left out. Not taken (v0.92..v0.94): `VERSION`, `FIRMWARE.md` (upstream's numbering; ours is series 1.0.1).

## v0.88 · RECFIX

- **Released:** 2026-12-07
- **Commit:** `a3d0b619` (upstream; tag not checked)
- **Firmware:** `DN2mod_v0.88_RECFIX_OS1.11.syx` (FIRMWARE.md's row; sha256 not fetched)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The recorder's area (about 31 MB) belongs to the project that is open: a new, empty project no longer says NO ROOM (`link.c` `smp_rec_place` no longer keeps the other projects' takes' room, v0.38..v0.87)
  - A project loaded again finds its own takes unless another project recorded over them; that take stays silent (NOT LOADED, `pools.c` `area_entry`, an unknown sum nothing meets), never another project's audio
  - NO ROOM's second line says what holds the space (FLEX BUFS or UNLOAD ONE); NO FREE SLOT only when no slot is free (`smp_rec_held`, `rec_any_empty`)
  - Gate: `pools` step extended (`emu_pools.py` fact 13: another project's take over the whole area holds none of this project's room)
- **Release note** (`releases/v0.88.md`, not kept here)
- **For us:** Merged into series 1.0.1 (up088). Taken: `link.c` (`smp_rec_place`, `smp_rec_held`, `rec_any_empty`), `pools.c` (`area_entry`, `AREA_UNKNOWN`, on our one shared `le32`/`put_le32` from `link.c`), `emu_pools.py` fact 13, the three symbols in `coldfire.py`'s export list. The recorder screen text went where our screen lives: upstream edited the old RECORDER box in `smp_page.c`; ours draws the DT2's box in `rec_dt2.c`, so the same rule (NO SLOT / FREE only when no slot is free, else NO ROOM and a second line for what holds the space) is there, shortened to FLEX / UNLOAD (the box is 32 px wide). `waverider_code.json` regenerated. Not taken: `VERSION`, `FIRMWARE.md`, `releases/v0.88.md`, `releases/v0.84-t7.md` (upstream's process and numbering; ours is series 1.0.1).

## v0.87 · FLEXFIX

- **Released:** 2026-12-06
- **Commit:** tag `v0.87` = `84b6dd65`
- **Firmware:** `DN2mod_v0.87_FLEXFIX_OS1.11.syx`, sha256 `122c428148063790711a777b501fa3f549b28ca1bc1bd9b7cfa4b54e59f91cd4` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - A recorder trig into its own running take starts it again (v0.86 announced it but turned every such trig away: another command's echo made the take look like a manual recording; `rt_buf_live`)
  - A manual recording is saved once (`rec_taken` cleared after the save: a later FLEX take's end could save again into that slot, since v0.41)
  - A rec trig no longer refused NO ROOM while the buffers' room is worked out (since v0.49); a pattern change works out the room at once
  - One-shots: YES YES on one track could re-arm another track's fired one-shot; a trig on a pattern's last step that fired a tick into the next pattern recorded into the next pattern's buffer
  - Gate: `flexrestart` (coupled emulator: the restart, the DSP recording on through it, the take the input from the restart)
- **Release note** (`releases/v0.87.md`)
- **For us:** Merged into series 1.0.1 (up087) with v0.86. All of it taken: `csrc/sampler/rec.c`, `rectrig.c` merged without a conflict, our link, protocol and command ids untouched; the ColdFire chunks regenerated (`gen_waverider_code.py`: every address after `rec.c` moves). Step `flexrestart` taken into `ship_gate.py` (and `emu_coupled_flex.py --restart`); `emulib/panel.py`'s `EMU_EXACT=1` diagnostic taken. Not taken: `CLAUDE.md`, `VERSION`, `FIRMWARE.md`, `releases/v0.86.md`, `releases/v0.87.md`, `site/` (upstream's process and numbering; ours is series 1.0.1).

## v0.86 · LEAN

- **Released:** 2026-12-05
- **Commit:** tag `v0.86` = `661938e8`
- **Firmware:** `DN2mod_v0.86_LEAN_OS1.11.syx`, sha256 `280b03a9ce09aacc4a0dd6ba77398ab366a7d865ac498e070a179c6b864f60e8` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Lighter sample voices: the DT2 reader's polyphase tables (6,164 B) move from DDR to L2 (`SMP_TABLES_L2`); ONESHOT, WERP, REPITCH, GRID, SLICE about 40 % cheaper per voice and block (DDR accesses 1,253 -> 131, estimate 16.6k -> 9.9k cycles); sound bit for bit the same
  - Gate: step `smpcost` holds the cost (DDR accesses and estimated cycles a block per sample machine)
  - FLEX one-shot recorder trigs belong to the track (one bit a track in RAM, `rt_os_spent`: one take spends every one-shot of the track in every pattern; YES YES on FLEX REC and a project change re-arm; 0 at power-on); a recorder trig while its own buffer records starts the take again (the Octatrack's way; a trig for another buffer still BUSY); `docs/flex-design.md` section v0.86
  - Gate: `flexcore` extended for both
- **Release note** (`releases/v0.86.md`)
- **For us:** Merged into series 1.0.1 (up087). **The L2 tables NOT taken: ours already has them, better (ours wins)**: since 2026-11-12 (opt-samples) the interpolator's 256 x 6 rows lie in L2 at `SMP_TABLES_L2 = 0x200A0000` (the room the Machinedrum slots left), and the decimator's four and the gain in L1 (`SMP_DTAB_DM`, `SMP_LINE_DM`), so upstream's address (0x200A9400, after the main tap) and its `smp.asm`/`smp.json`, `dsp.py`, `live.py`, `sharc_code.json`, `test_waverider_dsp.py` changes were left out; our DSP is unchanged by this merge (section 7 stays 1,048,446 B, 129 B under `lzma7.MAX`, measured on the merged build). Our 2026-11-12 numbers are the same kind of saving. **`smpcost` taken and adapted**: the step is in the runner (`step_smpcost`, `step_cost(only=)`) and `gate_sharc.py`, but with bounds measured on our tree (see CHANGELOG), because our cost includes the STRETCH machine, our guard and TRK_HW_DB arrangement, and the tables are already in L2. FLEX recorder trigs taken whole (rec.c, rectrig.c merged without conflict); `flexcore` taken; our link/protocol and command ids kept.

## v0.85 · TRUEPITCH

- **Released:** 2026-12-04
- **Commit:** tag `v0.85` = `1192de5e` (firmware from `dc2584b0`)
- **Firmware:** `DN2mod_v0.85_TRUEPITCH_OS1.11.syx`, sha256 `2a6626fc4c5aedfd7cd10ce84ac1ccefc55b9314dc99c8d370122a5816136b64` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Previews (+DRIVE browser, slice editor) at the sample's own rate: a sample not at 48 kHz steps through its frames as a ONESHOT track does, linearly between frames (upstream's `dnfw.sampler.program` `stepped`, the step word from `link.c` `pv_rate_word`); 48 kHz as before
  - A quicker +DRIVE browser: `smp_lib_slot_of` a third cheaper per redraw
  - Gate: the SHARC runner's preview step plays 44.1, 96 and 22.05 kHz samples; `autopv` waits for each key's result
- **Release note** (`releases/v0.85.md`)
- **For us:** Merged into series 1.0.1 (up085). The browser speedup taken. **The stepped preview NOT taken (ours wins: it does not fit)**: the DSP program goes to the instrument through our uploader, which takes at most 1,048,575 B unpacked (`dnfw.codec.lzma7.MAX`); main's section 7 is 1,048,446 B (129 B left), and the stepped mixer with its command (pvmix 1,544 -> 2,314 B, smp.asm +134 B) made it 1,049,366 B, measured on the merged tree, so the build refused it. Merged and fitted, it kept our level (int16 / 262144) and our Overbridge add, its words at DM 0x2e6300 and pvmix in PERC's L2 span's tail; that work is in the merge's history if room is found for it. Its ColdFire half (`pv_rate_word`) left out with it: CMD_PREVIEW's last word stays 0 (bit 0 the loop), as before. A +Drive or slice-editor preview of a sample not at 48 kHz still plays word for word (a 44.1 kHz sample about a semitone and a half sharp; on a track it plays at its pitch). Upstream's `autopv` timing rework not taken (ours is a different step).

## v0.84 · LOADALL

- **Released:** 2026-12-04
- **Commit:** tag `v0.84` = `bac23fba` (firmware from `f857324`)
- **Firmware:** `DN2mod_v0.84_LOADALL_OS1.11.syx`, sha256 `78ec89f470b78df4b393fcd1f6d407ecac15bc39bf463b2ee352c52bf533ae8c` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - LOAD TO PROJECT loads every ticked sample (the queue 512, was 16), a folder's LOAD TO PROJ everything in it
  - POOL FULL: n NOT LOADED in the title bar when the pool has no free slot or room
- **Release note** (`releases/v0.84.md`)
- **For us:** Merged into series 1.0.1. Our queue was 128 (every user slot); it is upstream's 512 now. POOL FULL shown in our message box (`lc_msg_local`, the User's popup ruling) as "FULL: n NOT LOADED" (20 characters at most), not on stock's pop-up; its clock read at the 1.12 address.

## v0.83 · EXPORT (v0.82 NAMES folded in)

- **Released:** 2026-12-03
- **Commit:** tag `v0.83` = `bec515b1` (firmware from `ac6a4d0`)
- **Firmware:** `DN2mod_v0.83_EXPORT_OS1.11.syx`, sha256 `f965a78f72f6822611c3bc1232f0ea768affe5d5569132ca5106fd5b46cf325b` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Link: TAILS (34) and FTAILS (35), the rest of a sample's 35-letter and a folder's 30-letter name (v0.82); PEEK (36), the +Drive's pool image read back 112 bytes at a time (link 10 upstream)
  - Upstream's Sample Import page: save a project's samples as a .zip and put them back; whole long names
- **Release note** (`releases/v0.83.md`)
- **For us:** Merged into series 1.0.1. The three commands are ours at 81 TAILS, 82 FTAILS, 83 PEEK (upstream's 34..36 are our test channel's); our link becomes 10 (`PROTO 10`; Multitone's manager checks the protocol with >=). Upstream's Sample Import page is not in this repository (its site files did not change f43540e2..v0.85); our manager lives in Multitone and has its own zip, backup and read-back.

## v0.81 · BOOTCHECK

- **Released:** 2026-12-03
- **Commit:** tag `v0.81` = `bf9a0d9d` (firmware from `5dd1450`)
- **Firmware:** `DN2mod_v0.81_BOOTCHECK_OS1.11.syx`, sha256 `6daf3069d7ee671974bff706e5d3adb00ce1aeabd2678120cfa9c597942b152f` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The power-on record: hold PTN, then FUNC + NO, "BOOT B F R H K" in the title bar, read-only (`csrc/jump/jump.c` `boot_rec`)
  - Gate step `mirror` (`scripts/emu_mirror.py`): every machine type through stock's own save and restore of the working project, and a MACHINE SEL change reaching it; DIRECT JUMP's `boot` run
  - `docs/poweron-restore.md` (here `docs/research/storage/poweron-restore.md`)
- **Release note** (`releases/v0.81.md`)
- **For us:** Merged into series 1.0.1. Every 1.11 address ported to 1.12 with `port_os112.py` and checked by reference counts (`0x40287520`->`0x40287a60`, `0x40295b0c`->`0x4029604c`, `0x405cd858`->`0x405ce858`, `0x405cd96c`->`0x405ce96c`, `0x42431d44`->`0x42432d44`, `0x446478c8`->`0x446488c8`). The read-out stays on stock's pop-up (a Name=value read-out, the popup ruling's exception). The coupled jump runner holds a button group's keys as a chord.

## v0.80 · PREVIEW

- **Released:** 2026-12-02
- **Commit:** tag `v0.80` = `f43540e2` (firmware from `ab71583`)
- **Firmware:** `DN2mod_v0.80_PREVIEW_OS1.11.syx`, sha256 `1242468296d4f6ab556928761218a2b78c60009d125cdbaf6c97d395ebde6d91` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - AUTO-PREVIEW in the +DRIVE / PROJECT RAM browser, as the Digitakt II's: the action menu's last row with stock's tick box; each sample the cursor lands on plays at once, a held arrow only where it stops; kept over power-off in DN2S's bit 1 (`csrc/sampler/rec.c` `fb_autopv_poll`, `csrc/jump/jump.c`); gate step `autopv`
  - SLCE / LEN read-outs on SLICE and GRID tracks ("Slice Select=7", "Slice Length=1") through stock's own pop-up (`smp_page.c` `slice_readout`); gate step `readout`
  - Stock's title-bar pop-up (KB Octave, every "Name=value") drawn again over the mod's pages (`page.c`); gate step `popup`
  - The browser's action menu scrolls past six rows
- **Release note** (`releases/v0.80.md`): AUTO-PREVIEW, slice read-outs, stock pop-ups over the mod's pages
- **For us:** Merged into series v0.80.1 (ColdFire only; addresses ported to OS 1.12 with `port_os112.py`). The pop-up redraw taken, placed after our page and its popups, under the meter's box, the overview and live control's messages (a stock dialog still wins first: `wr_dialog_up`). The read-outs taken. AUTO-PREVIEW: ours kept (the rest before a start, no burst of starts or +Drive reads; the retry after a refused +Drive preview; AUTO in the title); upstream's menu row, PROJECT RAM previewing and the power-off setting taken into it, one setting with FUNC + YES in +DRIVE. Kept in WSET's bit 11, not DN2S's bit 1 (an earlier Wishes' REMOTE CONTROL OFF). Upstream's engine not taken; its `autopv` step adapted to ours. No link change.

## v0.79 · MOVES

- **Released:** 2026-12-01
- **Commit:** tag `v0.79` = `5cd63975` (firmware from `39837a9`)
- **Firmware:** `DN2mod_v0.79_MOVES_OS1.11.syx`, sha256 `10559a825030ec324c0fb9a57a2e57c17f46c66b5480d7c5860cf1f4d94510f2` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - MOVE (a sample into a folder) and MOVE FOLDER (a folder with everything inside it into another folder or the top; refused into itself or a folder inside it, past six levels, onto a name already there; one sector written): link 8, commands 32 and 33 (`csrc/sampler/lib.c` `smp_lib_folder_move`), driven by upstream's Sample Import page; `scripts/emu_lib_nest.py` checks
  - None of the mod's screens over a stock dialog (a question, a progress, a message), "an idea from w0ts's DN2 Wishes fork"; gate step `dialogs`
  - oksami's frame-work reductions (De-Pattern/dn2mk2-firmware#6): the step builder reads SLD, SLEN and REC in one pass over the lock records; PERFORM and microtuning skip their frame body when unused; `test/test_interrupt_fastpaths.py`
  - The SMP tag on the sample machines' track box removed (stock's SYN shows)
  - Notes on stock's FUNC + track-pitch pop-up (`docs/v079-pitch-popup-notes.md`; the fix is for v0.80)
- **Release note** (`releases/v0.79.md`): move samples and folders on the +Drive
- **For us:** Merged into series v0.79.1 (ColdFire only). MOVE and MOVE FOLDER taken, renumbered: our 32 is TLM and 33 the test channel's BUILDINFO, so they are 77 and 78 here, link 9 (our link 8 is the reading back); our manager has no move yet (its checks are `proto >=`, so link 9 changes nothing for it). The dialog rule was already ours (`wr_dialog_up`, a superset): ours kept, upstream's check kept as gate step `recdialog` (our `dialogs` is the OS upgrade's screens). The one-pass lock read taken on all 31 of our kinds (ENV2, the inserts, FILTER 2 too: one pass instead of 31). PERFORM's and microtuning's idle skips dropped (the User's rule: only the worst-case frame counts), with their compiled checks. SMP tag removal taken. The pitch pop-up notes moved to `docs/research/coldfire/` (OS 1.11 addresses).

## v0.78 · ONEVOICE

- **Released:** 2026-11-30
- **Commit:** tag `v0.78` = `68ee3adb` (firmware from `8be0ac8`)
- **Firmware:** `DN2mod_v0.78_ONEVOICE_OS1.11.syx`, sha256 `637e6e0bda7a2f1b6b0a3e92c24d19acf58534a6ded6f334d9c8c7b5d234fb89` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - A track switched to PERC, SLICE or a Monomachine machine from any other kind starts on VOICES 1, through the VOICE SETUP page's own setter; from one of these to another, and on a pattern load, VOICES stay (`csrc/sampler/rec.c` `vc_one_voice`); gate step `voices1`
- **Release note** (`releases/v0.78.md`): heavy tracks start on one voice
- **For us:** Taken. VOICE SETUP's calls ported to OS 1.12 with `scripts/port_os112.py` (the UI getter 0x4018a97a -> 0x4018ac5a; the pattern, VoiceConfig and VOICES calls are at the same addresses; the gate's kit 0x4210c08c -> 0x4210d08c).

## v0.77 · LIGHTER

- **Released:** 2026-11-29
- **Commit:** tag `v0.77` = `2a9676e4` (firmware from `6943bff`)
- **Firmware:** `DN2mod_v0.77_LIGHTER_OS1.11.syx`, sha256 `c480c7b8edbf453a11921543b93342315d6f23f4c75bd550e9ac094c264dd887` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Less ColdFire work a frame: the slide smoother returns at once with no slide running; MUTE SRC's voice pass skipped with no FLEX track, nothing muted and every gain at 256; the sampler's second pass only over sample voices; the sample voices found in one scan a frame; the kit read once in MUTE SRC's track scan
  - Gate steps `bootpoison` (boot from reset with the mod's RAM full of seeded garbage, against stock booted the same way) and `flexlag0` (a FLEX take on PLAY's first step)
- **Release note** (`releases/v0.77.md`): the mod does less work when its features aren't in use
- **For us:** Merged into v0.79.1. Taken: the one voice scan a frame (`snap_slots` returns the sample and FLEX voices) and the kit read once in MUTE SRC's scan (same work every frame, faster). Dropped, the User's rule (no idle skips): the smoother's early return (ours is the reworked half-rate `sm_fast` anyway), MUTE SRC's skipped voice pass, the sampler's second pass skipped or narrowed by its sample-voice mask. `bootpoison` and `flexlag0` taken (bootpoison with our code guard on).

## v0.76 · FLOW

- **Released:** 2026-11-27
- **Commit:** tag `v0.76` = `db49e3c0`
- **Firmware:** `DN2mod_v0.76_FLOW_OS1.11.syx`, sha256 `7e8ba30828cab8634b4d140f69c8219b3dc5e4b63a2d1fffdd6c3f0791fb1daf` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - FLEX takes start on their step: a recorder trig starts its take one sequencer tick after the step changes, less 2 ms (was a sixth of a step late; new gate step `flexlag`, `scripts/emu_coupled_flexlag.py`)
  - PERFORM macros glide: a macro's offset is in the parameter's fine steps and moves smoothly (`csrc/sampler/perf.c`)
  - `scripts/gate_status.py`
- **Release note** (`releases/v0.76.md`): FLEX takes on time with their step, PERFORM macros that move smoothly
- **For us:** Merged into series v0.76.1 (ColdFire only, no DSP code). Upstream's CLAUDE.md section on its Discord feedback bench is upstream's process and was not taken.

## v0.75 · PILEVEL

- **Released:** 2026-11-25
- **Commit:** tag `v0.75` = `e87c63ed` (firmware from `5cb6263`)
- **Firmware:** `DN2mod_v0.75_PILEVEL_OS1.11.syx`, sha256 `a771dff99acc4a524380eab5f99a10f884e44f94d86d4020c6f94b2867af143e` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - The P-I machines' block scratch out of DDR into L1, one 2 KB area for all voices (`dsp.PI_SCRATCH_DM` 0x2e6400), bit-identical: PI-SD/PI-RS -47 %, PI-CC/RC/HH -36 %, PI-BD -25 %, PI-MT -23 % by their cost estimate
  - A FLEX take of a track follows that track's LEVEL: the ColdFire sends the source track's LEVEL (from the frame, before MUTE SRC) in the record command's source word (bits 8..14, bit 15 set), the DSP scales a take with GAIN by (LEVEL / 100)^2 (NiKo: FLEX recorded the track before its level)
- **Release note** (`releases/v0.75.md`): lighter P-I drums, and FLEX takes that follow the track's level
- **For us:** Merged into series v0.75.1. The P-I change was already ours, and further: our block scratch went to L1 on 2026-11-10 and the delay lines to L1 block 2 on 2026-11-16 (`dsp.MD_DELAY_L1`); upstream's 0x2e6400 is our FDN8 state, so nothing of it was taken. FLEX LEVEL: taken. Measured on our runner first (2026-11-26, our TRK_HW_DB 24): a take was the same at LEVEL 20, 64, 100 and 127 while the track's routed block moved x 0.040 / 0.410 / 1 / 1.613, stock's (LEVEL / 100)^2, so ours had the same fault. Ported as upstream wrote it (rec.c, rectrig.c `rt_lvl`, the recorder's settings, `TRK_LEVEL_UNITY` 100); GAIN 0 at LEVEL 100 is as before (our take level unchanged); step flexlevel checks it frame for frame against the routed block

## v0.74 · LIVEREC

- **Released:** 2026-11-25
- **Commit:** tag `v0.74` = `9fb7cfa1` (firmware from `afe2bec`; the fix is `8a00762`)
- **Firmware:** `DN2mod_v0.74_LIVEREC_OS1.11.syx`, sha256 `7f7ef0ca8d5880b608c00ddb8613550607339c93d5fbed496e45aecb746df641` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Live recording (REC + PLAY) with 6-7 keys at once no longer drags the sequencer: `sl_clear` (stock's step clear, then ours, for each key recorded) cleared the slide locks in three passes over the 80 lock records (about 3,400 instructions a call); now one pass, the track's tag byte first. Upstream measured 7 keys x 4: stock 807k instructions, v0.72 1.11M, v0.74 842k
- **Release note** (`releases/v0.74.md`): live recording no longer drags the sequencer (oksami's report)
- **For us:** Taken, on our lock kinds. Ours cleared 31 kinds (SLD, SLEN, REC, ENV2's 8, the inserts' 7, FILTER 2's 13), so 31 passes a call, not 3: the same one-pass loop over `our_head()` (all 31) replaces them.

## v0.73-t1 · OS112 (TEST build, pulled)

- **Released:** 2026-11-25; pulled the same day (crashed at start-up on a unit)
- **Commit:** tag `v0.73-t1` = `30d1c4bd` (firmware from `6494874`, branch `os112`)
- **Firmware:** `DN2mod_v0.73-t1_OS112_OS1.12.syx` (TEST), sha256 `487111672c0dffcc59e544a3992269e62e8412d44431c170ce4a28eea8b5d235` (FIRMWARE.md's)
- **What it brought:** the mod on stock OS 1.12, ported from the built 1.11 image (`dnfw.osport`, `scripts/port112.py`: edits moved, operands relocated by disassembly); the gate per OS (`DN2_OS`), the harnesses' addresses through `A()`; the patcher asks for both OS files
- **For us:** Not taken (the User, 2026-11-25: not their 1.12 port, "at least yet"). Our 1.12 is a source port (`scripts/port_os112.py`, literals moved before compiling), so the bug upstream found in theirs (GCC folding `TRACK_NEXT` into `2 x cur - 0x42c5a91e` in `jump.c`, which a binary port cannot relocate) cannot occur: our `jump.c` holds the 1.12 addresses. Their `src/dnfw/osport/` package would also shadow our `src/dnfw/osport.py`. The merge keeps our tree for every file of this release; its harness fix for the RECORDER's MONITOR before the ARM (`emu_coupled_thres.py`) we already had (`drain()`).

## v0.72 · LIGHTER

- **Released:** 2026-11-23
- **Commit:** tag `v0.72` = `290e0fad` (firmware from `aa1df0e`)
- **Firmware:** `DN2mod_v0.72_LIGHTER_OS1.11.syx`, sha256 `456b9fc9ba1b45d642d853f0d9a90912c63090097892cd90514440c843f69f69` (FIRMWARE.md's)
- **USB upgrade buffer:** not measured (the published file not fetched)
- **What it brought:**
  - Lighter Machinedrum/Monomachine engines, part one: EFM's `xround`, TRX's `wmul` and VO-6's accumulator truncation in the DSP's float multiply (one multiply and one `FIX ... BY`, within one 24-bit LSB) where the 56300's exact arithmetic took about 30 instructions; upstream measured EFM-CY -26 %, TRX-S2 -16 %, VO-6 -14 %. EFM-CB/HH/CY and P-I's RC/CC/HH held by level and spectrum (`bench.likeness`), as the float TRX machines since v0.51
  - The guardrail's VO-6 weight 41,000 (three VO-6 tracks still fit); `FIX Fx BY Ry` in the DSL
- **Release note** (`releases/v0.72.md`): the Machinedrum and Monomachine engines rewritten lighter, part one
- **For us:** Merged into series v0.72.1 (branch claude/main-next-72). Our main already had exact, shorter forms of the same arithmetic (the SHARC's SSF/SSI fixed-point multiplier, 2026-11-10..21), so upstream's float forms were measured on top of ours (`scripts/dsp_cost.py`, steady block): EFM -3.9..-7.3 %, VO-6 -18 % (18,927 -> 15,536). Taken on the User's word (2026-11-25): `efm.EXACT` and `vo6.FLOOR_EXACT` False (the limiter still applies to VO-6's words). TRX's `wmul` stays ours (exact in four instructions, shorter than the float form; `trx2.WMUL_EXACT` True). The guardrail is not in our build (VOICE BUDGET): its weight only sizes the runner's stress part H.

## v0.71 · LEVELS

- **Released:** 2026-11-23
- **Commit:** tag `v0.71` = `6afb4068` (firmware from `da3759c0`)
- **Firmware:** `DN2mod_v0.71_LEVELS_OS1.11.syx`, sha256 `af1a0e5a32aa34b3307c24e3388630b9ff36368dda470a5e5e2a44d098840099` (the published file's)
- **USB upgrade buffer:** 2,022,626 of 2,097,152 bytes, 74,526 free
- **What it brought:**
  - FLEX take levels to NiKo's numbers (measured on v0.67): a track's take +6 dB (`TRK_HW_DB`), a MAIN or IN take +4 dB (`MAIN_PLAY_DB`); v0.68's +24 called wrong
- **Release note** (`releases/v0.71.md`): FLEX take levels fixed
- **For us:** Merged into series v0.71.1 (branch claude/main-next-70) with our FLEX levels KEPT: our FLEX path uses the same two constants (taken from v0.68 by the User on 2026-11-22: 24 and 24), so v0.71's 6 and 4 would lower our takes 18 dB (track) and 20 dB (MAIN/IN). Our take levels change only with the User's word: machines.py, smp.asm/smp.json and sharc_code.json stay ours (a note in machines.py names v0.71's numbers); the DSP program is v0.70.1's. Waits for the User's decision.

## v0.70 · INKEY

- **Released:** 2026-11-22
- **Commit:** tag `v0.70` = `6b74b0cd` (firmware from `4686c459`)
- **Firmware:** `DN2mod_v0.70_INKEY_OS1.11.syx`, sha256 `3038228d1ae5fae5e4e7eb4d10d0ae0eb574fac6311e83adf5ee55eeb4ec19fe` (the published file's)
- **USB upgrade buffer:** 2,022,626 of 2,097,152 bytes, 74,526 free
- **What it brought:**
  - arp scale lock (ARP OFS IN SCALE: arp offsets in degrees of the track's scale) and in-key transpose ([KEYBOARD] + [FUNC] + [+]/[-] by degrees), w-winter's mods from upstream
  - PERFORM fix: macros move every voice playing their track
- **Release note** (`releases/v0.70.md`): arp scale lock, in-key transpose, and a PERFORM fix
- **For us:** Taken whole in series v0.70.1 (branch claude/main-next-70). Upstream's 1.11 specs are kept as they came; our 1.12 build applies their port (`scripts/gen_inkey_code.py`: upstream's generators, unchanged, run with `--os 1.12` through `dnfw.osport`, port_os112's map; both 1.11 specs reproduced byte for byte first). Moved on 1.12: arpscale 3 of 12 hooks and 32 of 77 guards, the ARP OFS IN SCALE byte 0x405CD8AF -> 0x405CE8AF; degreetranspose 6 of 13 edits and 34 of 80 guards; CODE chunks at upstream's 0x467A8000 / 0x467B8000 (clear of our RAM and of what stock 1.12 writes, rammap). One guard of degreetranspose (0x400269e2, the note-on's allocator call) covers our VOICE BUDGET / PARA hook at 0x400269e6: it holds there with that jsr's target ours (the stock allocator still runs on the same arguments). The inkey gate step moved to 1.12's pattern (0x4121998C) and kit (0x4210D08C). The PERFORM fix taken as it came (DSP-side addresses only).

## v0.69 · PERFORM

- **Released:** 2026-11-21
- **Commit:** tag `v0.69` = `4c4b239f`
- **Firmware:** `DN2mod_v0.69_PERFORM_OS1.11.syx`, sha256 `bfbd62a33d3e20731eb6874761270da0c45f17d4c050374b07904a83d6ee7f2e` (the published file's)
- **USB upgrade buffer:** 2,020,707 of 2,097,152 bytes, 76,445 free
- **What it brought:**
  - PERFORM: eight Analog Four MKII-style macros ([MOD] + [FX]), each offsetting up to five parameters on any tracks, saved per project, PERF MUTE
  - DSP limit: MACHINE SEL refuses a machine that would take the kit past what the DSP can run
- **Release note** (upstream's `releases/v0.69.md`): Analog Four-style performance macros, and a DSP limit in MACHINE SEL
- **For us:** PERFORM taken at upstream's place (+Drive 0x6E0500..0x6E05FF); our inserts' records moved off 0x6E0400..0x6E0501 to 0x5FF000..0x5FF101 with a one-time copy at power-on (the User: "move our stuff"; docs/research/coldfire/memory-map.md's rule: our +Drive data in ranges upstream does not use). The DSP limit (guardrail) is not taken: VOICE BUDGET prices every note and knows our engines, filters, inserts and PARA (docs/design/dsp-load/guardrail-vs-voice-budget.md); its runner stress kits stay as frame-guard checks. Folded with v0.68 into one series, v0.69.1 (branch main-next-68).

## v0.68 · ICONS

- **Released:** 2026-11-21
- **Commit:** tag `v0.68` = `f65d1479`
- **Firmware:** `DN2mod_v0.68_ICONS_OS1.11.syx`, sha256 `b77f88fe778dc467250bcabc8681f10c73af8be6b2d4987fe2e40d2bae6eb29a` (the published file's)
- **USB upgrade buffer:** 2,016,263 of 2,097,152 bytes, 80,889 free
- **What it brought:**
  - machine icons: MACHINE SEL's left pane shows the mod machine under the cursor, its icon and name (the owner's sheet)
  - FLEX takes 12 dB louder (a track's and MAIN/IN's, +24 dB)
- **Release note** (upstream's `releases/v0.68.md`): machine icons in MACHINE SEL, and FLEX takes louder
- **For us:** FLEX level taken (the User, 2026-11-22): `TRK_HW_DB` 24 and `MAIN_PLAY_DB` 24 replace ours; a track's take keeps our 18 dB headroom mark, so it has 18 dB more room before the recorder's clamp than upstream's (docs/design/sampling/flex-trk-level.md). MACHINE SEL icons taken as our 7 x 5 cells (the User, "A"): the owner's sheet brought down for upstream's machines, MONOMACHINE the SID's; upstream's left-pane hooks left out (our two columns cover that pane). Folded into v0.69.1.

## v0.67 · MIDIARP

- **Released:** 2026-11-21
- **Commit:** tag `v0.67` = `9c19e68f`
- **Firmware:** `DN2mod_v0.67_MIDIARP_OS1.11.syx`, sha256 `0ab36b2afebebc113bd512f5e671beeecf06de8e929512889d1526f680323ab6` (the published file's)
- **USB upgrade buffer:** 2,015,152 of 2,097,152 bytes, 82,000 free
- **What it brought:**
  - the arpeggiator on MIDI tracks: the ARPEGGIATOR menu on a MIDI track, its notes sent over MIDI one per arp step with N.LEN (upstream's midiarp, Angel Linares)
- **Release note** (upstream's `releases/v0.67.md`): the arpeggiator on MIDI tracks
- **For us:** Taken whole, with the features merged since v0.66.1 (the ANALOG 2 picks, MOD SETUP rows, the speedups), in series v0.67.1 (branch claude/combined-67-nosm; SAFE MODE added from v0.67.2 on claude/combined-67). Not yet tested on our unit; HOLD with the arp on a MIDI track untried. USB upgrade room of our builds: v0.67.1 71,092 bytes, v0.67.5 62,911 bytes.

## v0.66 · NXT

- **Released:** 2026-11-20
- **Commit:** tag `v0.66` = `69274425`
- **Firmware:** `DN2mod_v0.66_NXT_OS1.11.syx`, sha256 `a22a87943318f1cfbe2f3e2fa0eb10f799e2edbfb6304fe6a891c9fbec61f7e1` (the published file's)
- **USB upgrade buffer:** 2,014,748 of 2,097,152 bytes, 82,404 free
- **What it brought:**
  - slides to the next trig: SLEN NXT (the default) lasts until the track's next trig
  - FM+ DYN FUNC + turn jumps 1FRQ/2FRQ to whole ratios
  - FLEX takes of MAIN and IN recorded as they are, +12 dB on playback
- **Release note** (upstream's `releases/v0.66.md`): slides that last until the next trig, FM+ DYN jumps, and FLEX takes of MAIN and IN at a usable level
- **For us:** Taken whole in series v0.66.1 (branch claude/integ-65), with every feature merged since v0.65.1. Slide trigs with no SLEN now slide to the next trig, so old projects with plain slide trigs sound different. In the same build the FLEX level of a single track's take changed to upstream v0.65's (the User's choice, 2026-11-21), 5.86 dB under ours of v0.65.1. USB upgrade room of our build 75,738 bytes.

## v0.65 · BANKS

- **Released:** 2026-11-20
- **Commit:** tag `v0.65` = `3d22250c`
- **Firmware:** `DN2mod_v0.65_BANKS_OS1.11.syx`, sha256 `bec1e2f995d9d34fd159073ed5626320e5803e7f1ef22cc18e3113badf992dd3` (the published file's)
- **USB upgrade buffer:** 2,014,344 of 2,097,152 bytes, 82,808 free
- **What it brought:**
  - PROJECT RAM banks: four banks A–D (508 slots), the DT2's bank box, FUNC + UP/DOWN jumps a bank
  - FLEX takes of a track at unity with GAIN 0 (12 dB, not 24)
  - about 87 KB more room (optimal packer)
- **Release note** (upstream's `releases/v0.65.md`): project RAM in four banks, and FLEX takes of a track at the right level
- **For us:** Banks taken, in other places: upstream's bank lists on the +Drive (0x6E0600.., 0x6F0800..) are ours, so Wishes keeps them at 0x5E0000..0x5EE7FF (projects 1-64) and 0x5F0000..0x5FE7FF (projects 65-128), and in RAM at 0x47070000..0x47280000 (the CPU profiler moved to 0x47700000). An LFO or matrix route on SAMP keeps its bank. FLEX level: ours kept (GAIN 0 plays a track's take at its source's level, as measured on the unit), upstream's number not taken. The tighter packing is taken for MAIN OS; the DSP program stays our LZMA stream (new gate step depack). USB upgrade room of our build 85,737 bytes. Series v0.65.1 (branch main-next-65).

## v0.64 · HOLD

- **Released:** 2026-11-20
- **Commit:** tag `v0.64` = `24c71d3f`
- **Firmware:** `DN2mod_v0.64_HOLD_OS1.11.syx`, sha256 `b155e97db50a6e35a6871849beac3b67085a61073b9adead91bf42733acf52bf` (the published file's)
- **USB upgrade buffer:** 2,096,861 of 2,097,152 bytes, 291 free
- **What it brought:**
  - keyboard HOLD: PTN + KEYBOARD sustains every track (held notes latch, MIDI in, arp)
  - start-up animation at half rate
- **Release note** (upstream's `releases/v0.64.md`): keyboard HOLD: hold PTN and press KEYBOARD
- **For us:** HOLD taken (PTN + KEYBOARD). Added by us: a note held by HOLD (or a MIDI sustain pedal) is never taken by another track's note nor stolen by the VOICE BUDGET, the same rule as DRONE HOLD. The start-up animation change does nothing here (our builds are NOBOOT, stock's intro). Series v0.64.1 (branch main-next-64).

## v0.63 · FLEXLEVEL

- **Released:** 2026-11-19
- **Commit:** tag `v0.63` = `0d6e5105`
- **Firmware:** `DN2mod_v0.63_FLEXLEVEL_OS1.11.syx`, sha256 `b73f2179c137afbe67f0c0ce90b7f27141f19fa6b3c5575b4fc43851e3a7c83e` (the published file's)
- **USB upgrade buffer:** 2,097,063 of 2,097,152 bytes, 89 free
- **What it brought:**
  - FLEX level: a FLEX take of a track plays at the level heard (+24 dB built in; GAIN 0 = old +24)
  - a FLEX save never normalises
- **Release note** (upstream's `releases/v0.63.md`): FLEX takes at the level you hear, and saving FLEX no longer blows the level up
- **For us:** FLEX save never normalises: taken; a saved take carries our 18 dB headroom mark so its slot plays at the buffer's level. The FLEX level change (+24 dB) is not taken: ours stays as measured on the unit (GAIN 0 = the source's level). Series v0.64.1.

## v0.62 · SLICE

- **Released:** 2026-11-19
- **Commit:** tag `v0.62` = `a0249fc5`
- **Firmware:** `DN2mod_v0.62_SLICE_OS1.11.syx`, sha256 `33fba4ac03ca02befd2d5ace395bff4a7041577b5ac25745a210fd5c6cee3f1f` (the published file's)
- **USB upgrade buffer:** 2,097,063 of 2,097,152 bytes, 89 free
- **What it brought:**
  - slice editor: edits play live, playing a slice selects it, zoom to 128 frames, FUNC + START/END snaps to zero crossings
  - CREATE SLICE GRID FUNC + E jumps 2..64
- **Release note** (upstream's `releases/v0.62.md`): the slice editor, thanks to impbox's requests (and one from Wolljamin)
- **For us:** Taken whole, with v0.61, in series v0.62.1 (branch main-next-62); the 1.11 addresses ported with port_os112. Our v0.62.x test builds follow.

## v0.61 · MICROTUNING

- **Released:** 2026-11-19
- **Commit:** tag `v0.61` = `63d14a87`
- **Firmware:** `DN2mod_v0.61_MICROTUNING_OS1.11.syx`, sha256 `6c945a66b627e2bbbfcc29ed0bf4f42c41ef276a560baba2f2a2b924301fb4de` (the published file's)
- **USB upgrade buffer:** 2,095,851 of 2,097,152 bytes, 1,301 free
- **What it brought:**
  - microtuning: KB SETUP's H is TUNE
  - a tuning per project (11 factory, 8 USER), switched per track
  - TUNING and EDIT pages
- **Release note** (upstream's `releases/v0.61.md`): microtuning: a tuning per project, switched on per track
- **For us:** Microtuning taken. Changed for this fork: the tunings' record sits at +Drive sectors 0x6E0600..0x6E06FF, because upstream's 0x6E0400 is where our inserts are saved. A PARA chord takes the first note's offset. Series v0.62.1.

## v0.60 · FIXES

- **Released:** 2026-11-18
- **Commit:** tag `v0.60` = `cccdc1b1`
- **Firmware:** `DN2mod_v0.60_FIXES_OS1.11.syx`, sha256 `e52b56157c89e4ef69d03610e390d06301a7d96679c6793f7108fa1e760eae53` (the published file's)
- **USB upgrade buffer:** 2,092,316 of 2,097,152 bytes, 4,836 free
- **What it brought:**
  - fixes: FM+ pages (knobs on the right parameters, the frequency bars drawn)
  - GRID ALLOCATE SLICE RANDOM keeps its locks on NO
- **Release note** (upstream's `releases/v0.60.md`): two fixes: the FM+ pages, and RANDOM in GRID's ALLOCATE SLICE
- **For us:** Taken in series v0.60.1 (branch main-next-60) with our ENV2 fixes; the screen shows 0.60.

## v0.59 · FMPLUS

- **Released:** 2026-11-18
- **Commit:** tag `v0.59` = `1dd6c637`
- **Firmware:** `DN2mod_v0.59_FMPLUS_OS1.11.syx`, sha256 `1c1c62d80910966aa365a995030fb50736ab4f2d2dfd75747999d8953763d594` (the published file's)
- **USB upgrade buffer:** 2,092,013 of 2,097,152 bytes, 5,139 free
- **What it brought:**
  - the Monomachine's FM+ STAT / PAR / DYN machines
  - MON on the RECORDER (hear the input while armed or recording)
- **Release note** (upstream's `releases/v0.59.md`): the Monomachine's three FM+ machines, and MON on the RECORDER: hear your input while you record it
- **For us:** FM+ takes machine numbers 18-20, so our six machines moved to the top of the type range: JUNO 50, ANALOG 2 51, DRONE 52, SOPHIE 53, TB-303 54, PLAITS 55 (no conversion of old projects: their tracks must be re-picked). MON on the RECORDER taken. v0.58 is not in it. Series v0.59.1 (our DSP-link and Overbridge CPU cuts came with it).

## v0.58 · SCALES

- **Released:** 2026-11-17
- **Commit:** tag `v0.58` = `ca54f2cb`
- **Firmware:** `DN2mod_v0.58_SCALES_OS1.11.syx`, sha256 `48923daf0c06b339501c77e1cba0d517578b9fd2b6c3f4aafc60a3b65f466d39` (the published file's)
- **USB upgrade buffer:** 2,087,670 of 2,097,152 bytes, 9,482 free
- **What it brought:**
  - two microtonal scales in KB SETUP: Poole Rod12 and Poole12 Min after Locr. bb3 bb7, each note tuned by its cents above ROOT
- **Release note** (upstream's `releases/v0.58.md`): two microtonal scales in KB SETUP: Poole Rod12 and Poole12 Min
- **For us:** Not taken: upstream pulled it (its scales crashed the unit in a chord MODE). Kept on side branches (v58/*) only; our microtuning (from v0.61) replaces it.

## v0.57 · FLEXMUTE

- **Released:** 2026-11-16
- **Commit:** tag `v0.57` = `59f91299`
- **Firmware:** `DN2mod_v0.57_FLEXMUTE_OS1.11.syx`, sha256 `1da1cf2fe354464b83c90127bfb192d113d438f39600f79ddc065c5e2f75bcff` (the published file's)
- **USB upgrade buffer:** 2,086,256 of 2,097,152 bytes, 10,896 free
- **What it brought:**
  - FLEX MUTE SRC mutes the source only while the FLEX track plays (no more stuck tracks)
  - REC 1/2 names gone
  - F bank letter for buffers
- **Release note** (upstream's `releases/v0.57.md`): FLEX's MUTE SRC now follows the FLEX track: the source is muted only while the FLEX track is actually playing its take
- **For us:** Taken (FLEXMUTE) in series v0.57.1 (branch claude/integ-v57) with upstream's PRs #2-#4 from us. The F letter on the recorder's small INTO box is not in it (our series removed that box). Our v0.57.x test builds (3-12) follow on main.

## v0.56 · DDRW

- **Released:** 2026-11-15
- **Commit:** tag `v0.56` = `47c95a24`
- **Firmware:** `DN2mod_v0.56_DDRW_OS1.11.syx`, sha256 `820bcb6db96746e1dfcc3ce0c07505b551aaaa33cc4471211907aa5db53c0f29` (the published file's)
- **USB upgrade buffer:** 2,086,155 of 2,097,152 bytes, 10,997 free
- **What it brought:**
  - DDRW: TIME glides between waves (up to ~2 s), BR1/BR2 heard across the whole knob
  - the patcher builds test builds
- **Release note** (`releases/v0.56.md`): DPRO DDRW's TIME and bit reduction now do something you can hear
- **For us:** (not written yet)

## v0.55 · FLEXPOOL

- **Released:** 2026-11-15
- **Commit:** tag `v0.55` = `deddeab5`
- **Firmware:** `DN2mod_v0.55_FLEXPOOL_OS1.11.syx`, sha256 `298b02141fd7847b0a6fcc0a174718e4c3be5e21933ba961753c92e2b16c40dc` (the published file's)
- **USB upgrade buffer:** 2,086,155 of 2,097,152 bytes, 10,997 free
- **What it brought:**
  - the 8 FLEX buffers in every sample machine: SAMP past 127 to B1..B8 (knob, list, p-locks), a track on Bn plays that buffer's take
  - MUTE SRC waits for the first take (no gap)
- **Release note** (`releases/v0.55.md`): The eight FLEX buffers are now at the end of the sample list on every sample machine, so any ONESHOT, WERP, STRETCH, REPITCH, GRID or SLICE track can play a FLEX take. MUTE SRC also waits for the first take before muting
- **For us:** (not written yet)

## v0.54 · NAME

- **Released:** 2026-11-15
- **Commit:** tag `v0.54` = `a900d2d9`
- **Firmware:** `DN2mod_v0.54_NAME_OS1.11.syx`, sha256 `8a3586d20255d6cb22d8f6a8ee841773871834d09280754d0d2ed2889dd12ba3` (the published file's)
- **USB upgrade buffer:** 2,085,347 of 2,097,152 bytes, 11,805 free
- **What it brought:**
  - our names on the Digitone's own NAME screen: a recording's FILE NAME, the browser's RENAME and CREATE FOLDER open stock's naming screen (its keys, FUNC + ARROW edit grid, SETTINGS: RANDOM, copy/paste name)
- **Release note** (`releases/v0.54.md`): Naming your recordings, samples and folders now uses the Digitone's own NAME screen, the same one patterns, sounds and projects use
- **For us:** (not written yet)

## v0.53 · PAGES

- **Released:** 2026-11-13
- **Commit:** tag `v0.53` = `8f42f4fb`
- **Firmware:** `DN2mod_v0.53_PAGES_OS1.11.syx`, sha256 `13c01517cd5b6cc0c0a57639874a01662a096b07e0cb5d24a11fb0bcbc6789e0` (the published file's)
- **USB upgrade buffer:** 2,084,741 of 2,097,152 bytes, 12,411 free
- **What it brought:**
  - FLEX polish: FLEX REC's page LEDs follow its page (NiKo)
  - a switch to FLEX sets trig LEN to INF
  - BUF snaps buffer to buffer, a p-locked BUF shows its number, and BUF locks pick the buffer a trig plays (NiKo)
  - PLAY two detents a mode
  - FUNC + turn moves R.LEN a bar
- **Release note** (`releases/v0.53.md`): FLEX polish: the page LEDs follow FLEX REC's page, a new FLEX track plays its whole take, BUF behaves like a choice and its locks play, PLAY turns quicker, R.LEN snaps to bars
- **For us:** (not written yet)

## v0.52 · MUTE

- **Released:** 2026-11-12
- **Commit:** tag `v0.52` = `eae20937`
- **Firmware:** `DN2mod_v0.52_MUTE_OS1.11.syx`, sha256 `08dd58e75bd5958f21a8fb5866110b847fa92ddfacaad47f867562377ab27a13` (the published file's)
- **USB upgrade buffer:** 2,084,438 of 2,097,152 bytes, 12,714 free
- **What it brought:**
  - FLEX MUTE SRC: REC SETUP's knob H takes the SRC track out of the mix (its level and FX sends) while FLEX still records it
  - the RECORDER's R.LEN counts steps at the pattern's scale (impbox)
- **Release note** (`releases/v0.52.md`): FLEX REC can take its source track out of the mix while it still records it, and the RECORDER's R.LEN now counts steps at the pattern's scale
- **For us:** (not written yet)

## v0.51 · LIGHTER

- **Released:** 2026-11-12
- **Commit:** tag `v0.51` = `0f52c1ec`
- **Firmware:** `DN2mod_v0.51_LIGHTER_OS1.11.syx`, sha256 `c48ad00ff2fc5f873903789dad9aaa58eadcbc1782f0107525e4af726bd3c0ff` (the published file's)
- **USB upgrade buffer:** 2,083,933 of 2,097,152 bytes, 13,219 free
- **What it brought:**
  - lighter Monomachine and Machinedrum machines, not bit for bit (SID -64 %, DDRW -43 %, DENS -40 %, VO-6 -9 %, TRX-CY -33 %, TRX-MA -26 %), so more voices before the guard drops one
  - FLEX REC's settings per track, saved with the kit
  - CLEAR BUF (FUNC + NO)
  - REC SETUP's state in the left column
  - sample TUNE plays its fine values and is drawn as WaveTone's ruler
- **Release note** (`releases/v0.51.md`): Lighter Monomachine and Machinedrum machines (more voices before the DSP guard steps in), FLEX settings per track, CLEAR for a buffer, and sample TUNE that plays its fine values
- **For us:** (not written yet)

## v0.50 · LEVEL

- **Released:** 2026-11-12
- **Commit:** tag `v0.50` = `a235d98d`
- **Firmware:** `DN2mod_v0.50_LEVEL_OS1.11.syx`, sha256 `fabbcc911269bec9d8e9c12fd5118a6733bbbb08eed98af0d2f1ddeaa4b6127c` (the published file's)
- **USB upgrade buffer:** 2,082,822 of 2,097,152 bytes, 14,330 free
- **What it brought:**
  - FLEX takes of a track at the track's level (v0.49's were very quiet)
  - GAIN on REC SETUP (G, -24..+38 dB) with a level meter on H
  - BUF fixed (the take was read 14 slots off) and C BUF on REC SETUP
  - impbox's fixes: TUNE rounds, SMP readable with TRK held, page-2 locks shown, E/F pushed clear SLD/SLEN
  - gate: SHARC step flexlevel, the link steps ~20x faster
- **Release note** (`releases/v0.50.md`): FLEX takes at the source's level, a GAIN knob, and impbox's fixes
- **For us:** (not written yet)

## v0.49 · FLEX

- **Released:** 2026-11-11
- **Commit:** tag `v0.49` = `3e33eef3`
- **Firmware:** `DN2mod_v0.49_FLEX_OS1.11.syx`, sha256 `31c68448759c2f2eea240cbfdb5d60e059caa2b18e3fa7ecede7b8ff65f3de9f` (the published file's)
- **USB upgrade buffer:** 2,081,812 of 2,097,152 bytes, 15,340 free
- **What it brought:**
  - FLEX, the live-buffer machine that replaces BOUNCE: recorder trigs on steps ([TRIG] a one-shot, FUNC + [TRIG] every pass) record a track, IN or MAIN into one of 8 buffers for R.LEN steps, and the FLEX track plays the take with its own notes (ONESHOT's page, BUF 01..08)
  - FLEX REC's two pages (REC TRIGS, REC SETUP)
  - Q.REC
  - old BOUNCE tracks open as FLEX
  - the DSP guard gives sample voices their time first and stops a dropped one cleanly
  - STRT/LEN/LOOP turned mid-note no longer move the playhead
- **Release note** (`releases/v0.49.md`): FLEX, the live-buffer machine that replaces BOUNCE, plus a fairer DSP guard and a steady playhead
- **For us:** (not written yet)

## v0.48 · FINE

- **Released:** 2026-11-10
- **Commit:** tag `v0.48` = `7bbe0c85`
- **Firmware:** `DN2mod_v0.48_FINE_OS1.11.syx`, sha256 `8bf7ff0017fba6ea7733059f795a98316a65032425d8b511aa0559297fc53358` (the published file's)
- **USB upgrade buffer:** 2,076,257 of 2,097,152 bytes, 20,895 free
- **What it brought:**
  - STRT/LEN/LOOP as the DT2's fine controls (0.00..120.00, the stock fine knob, push + turn whole steps; the DSP plays from that exact place)
  - THRES fixed (the meter's scale, live while armed)
  - KEYBOARD kept through grid recording
  - turned values shown on the sample pages
  - SLICE's keys as the DT2's
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.48.md`): the fixes from this week's reports, STRT/LEN/LOOP exactly as the DT2 has them, and BOUNCE's code out
- **For us:** BOUNCE's code removed (rectrig.c, emu_rectrig.py; type 17 stays reserved for it: our numbers SOPHIE 20, PLAITS 18, TB303 19 unchanged); STRT/LEN/LOOP fine controls share records 239/258/257 with our units readouts (smp_fine runs last); its value-under-the-knob shares smp_knob_code with our popup (own copy now); the RECORDER panel it polished is replaced by our DT2 screens. Series v0.48 (rr-v0.48-resolved) also stores our section 7 as LZMA (USB room ~159 KB instead of ~12 KB). The Wishes builder is paused (the User, 2026-11-11), outside the series.

## v0.47 · TUNED

- **Released:** 2026-11-09
- **Commit:** tag `v0.47` = `01113e61`
- **Firmware:** `DN2mod_v0.47_TUNED_OS1.11.syx`, sha256 `dda3d00824daf42e62eb1c1797835d363b3af9e02db96169a025653d9f47857b` (the published file's)
- **USB upgrade buffer:** 2,080,802 of 2,097,152 bytes, 16,350 free
- **What it brought:**
  - the Monomachine's TUNE reads -64..+63 (0 in tune), FUNC + turn a semitone at a time
  - the TRIM preview 6 dB quieter (back at v0.37..v0.39's level)
  - the RECORDER's INTO box smaller
  - BOUNCE out of MACHINE SEL (old BOUNCE tracks still load)
  - gate: its reuse cache refuses passes from another worktree
- **Release note** (`releases/v0.47.md`): a small release: the Monomachine's TUNE as the Monomachine shows it, a quieter TRIM preview, and BOUNCE out of MACHINE SEL while it's rebuilt
- **For us:** TRIM preview -6 dB: ours stays at its -12 dB (not stacked); the Monomachine TUNE (signed, FUNC + turn by 32) turned off on SOPHIE/PLAITS/TB303 (step tune); BOUNCE hidden from MACHINE SEL. Series v0.47; ours 1.12 NOBOOT build bdffea50: USB 2,069,591 bytes, 27,561 free.

## v0.46 · KEEPER

- **Released:** 2026-11-09
- **Commit:** tag `v0.46` = `a07ae159`
- **Firmware:** `DN2mod_v0.46_KEEPER_OS1.11.syx`, sha256 `2dc196d8977de107d7b96fb4d87a18cc5a90d5a053678276e0803d84b2fba7c8` (the published file's)
- **USB upgrade buffer:** 2,080,297 of 2,097,152 bytes, 16,855 free
- **What it brought:**
  - recordings (RECORD NOW, a BOUNCE take saved with FUNC + YES) also copied into +DRIVE > RECORDED under their own name
  - FILE NAME up to 35 characters, RENAME long names, a new folder up to 30
  - BOUNCE's BUF reads 1..8
  - gate: the copy with a power cut after every step, a full +Drive, a send mid-copy
- **Release note** (`releases/v0.46.md`): your recordings now land in +DRIVE > RECORDED, like the DT2, and the naming screen takes long names
- **For us:** Two conflicts (link16 scenarios, entry lists); b6 replayed onto it. Series v0.46. Skipped as a base for our builds after v0.47 came out the same day.

## v0.45 · ROOMIER

- **Released:** 2026-11-08
- **Commit:** tag `v0.45` = `95a8830e`
- **Firmware:** `DN2mod_v0.45_ROOMIER_OS1.11.syx`, sha256 `02e4a35ccc66a4f244a21d4676740af7822105482581d81762c26c63075b4542` (the published file's)
- **USB upgrade buffer:** 2,078,984 of 2,097,152 bytes, 18,168 free
- **What it brought:**
  - BOUNCE fixed (v0.44 froze the unit on MACHINE SEL → BOUNCE and at power-on with a BOUNCE track) and back in MACHINE SEL
  - the +Drive library holds 16,384 samples
  - SELECT UNUSED in PROJECT RAM
  - recorder trigs on the [TRIG] LEDs while the BOUNCE REC panel is open
  - SAMP past the last loaded sample no longer plays the last one
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.45.md`): BOUNCE is back and fixed, plus a bigger +Drive library, SELECT UNUSED, recorder trigs on the [TRIG] LEDs, and the SAMP bug where scrolling past your samples kept playing the last one
- **For us:** PING removed upstream: our page/DSP lines for it dropped; machine numbers ruled (BOUNCE keeps 17, SOPHIE 17 -> 20, PLAITS 18, TB303 19); new emu_machine_* gate scripts into port_only.txt. Series v0.45. Skipped by the User as a base for a release of ours.

## v0.44 · BOUNCE

- **Released:** 2026-11-07
- **Commit:** tag `v0.44` = `9b5672b0`
- **Firmware:** `DN2mod_v0.44_BOUNCE_OS1.11.syx`, sha256 `6b912546525ef2a4bf6fba3268a1fd553883ba6f6340e6f4e60fe3680b0f3166` (the published file's)
- **USB upgrade buffer:** 2,085,044 of 2,097,152 bytes, 12,108 free
- **What it brought:**
  - withdrawn (2026-11-08): BOUNCE froze the unit. Use v0.45. BOUNCE, the seventh sample machine: Octatrack-style recorder trigs placed with [TRIG] (FUNC + [TRIG] a one-shot) record into the track's own buffer (8 buffers, two halves each), play the take fitted to its steps at any tempo, switch at Q.PLAY
  - Q.REC
  - FUNC + YES saves the take to the pool and +Drive
  - YES YES re-arms one-shots
  - v0.41's REC trigs, ARM knobs and REC TRIGS page gone
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.44.md`): live sampling redone, the Octatrack's way: a BOUNCE machine whose track records into its own buffer on recorder trigs placed with the [TRIG] keys, plays the take in time at any tempo, and saves it to the pool when you want it. v0.41's REC trigs, the two ARM knobs and the REC TRIGS page are gone.
- **For us:** Withdrawn upstream (BOUNCE froze the unit); never a base of ours.

## v0.43 · ROOM

- **Released:** 2026-11-07
- **Commit:** tag `v0.43` = `d692ad16`
- **Firmware:** `DN2mod_v0.43_ROOM_OS1.11.syx`, sha256 `4089df39f689ff6382a415a1b830b1681f256c638ef9b8e5abc09e3a955920e0` (the published file's)
- **USB upgrade buffer:** 2,083,428 of 2,097,152 bytes, 13,724 free
- **What it brought:**
  - 128 +Drive library folders (folders inside folders past 64; an older library as it was)
  - the Monomachine voices 25-36 % lighter (their render scratch in L1, bit-exact)
  - the gate's boot steps faster
- **Release note** (`releases/v0.43.md`): room on the +Drive and on the DSP: the library holds 128 folders (it stopped at 64), and the Monomachine machines take a quarter to a third less of the DSP, same sound bit for bit.
- **For us:** The base of our series (series v0.43: SOPHIE, the OS 1.12 port, TDM fix, LOAD TO PROJECT queue, meter + MnM pages).

## v0.42 · LEAN

- **Released:** 2026-11-06
- **Commit:** tag `v0.42` = `29aef99c`
- **Firmware:** `DN2mod_v0.42_LEAN_OS1.11.syx`, sha256 `8a8be7ac51e24c3f2b4394e1e1cabc10f3a8847f17c4223eb96836f114027410` (the published file's)
- **USB upgrade buffer:** 2,083,226 of 2,097,152 bytes, 13,926 free
- **What it brought:**
  - Monomachine machines re-coded, bit for bit, lighter on the DSP (DDRW -27%, SID -25%, DENS -21%, VO-6 -18%, WAVE -15%)
  - DDRW's bit reduction exact (all 366 Monomachine references match)
  - Machinedrum voices start clean on a machine change (the PI-HH clicks and loud spikes)
  - the Machinedrum sample reader re-coded, identical
  - GRID/SLICE menus let go of other pages and tracks
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.42.md`): the Monomachine machines re-coded for this firmware: same sound, bit for bit, a good deal lighter on the DSP. DDRW's bit reduction now rounds exactly as a real Monomachine. and the loud spikes and rimshot-like clicks when a voice moves between Machinedrum machines are gone.
- **For us:** Before our series (it starts on v0.43).

## v0.41 · LOOP

- **Released:** 2026-11-06
- **Commit:** tag `v0.41` = `38b7bac2`
- **Firmware:** `DN2mod_v0.41_LOOP_OS1.11.syx`, sha256 `c8a3421962bfe3c4eaa8dc1d61b25ac60c7746a16ec21242114d1a6d87df703f` (the published file's)
- **USB upgrade buffer:** 2,082,822 of 2,097,152 bytes, 14,330 free
- **What it brought:**
  - REC trigs (FUNC + VOICE, hold a step, H: REC 1 / REC 2), armed per track OFF / ONCE / ON
  - two looping buffers REC 1 and REC 2 (SAMP 124, 125) that keep playing while they re-record
  - QPLAY (a take heard from the next boundary) and QREC (RECORD NOW waits for the boundary)
  - the REC TRIGS page
  - slides on our own machines' controls
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.41.md`): Octatrack-style rec trigs with two looping buffers, QREC and QPLAY, slides on our own machines' controls, and fixes from your reports. thanks depaffect, paQ, Pablo and everyone testing.
- **For us:** Before our series (it starts on v0.43).

## v0.40 · NEST

- **Released:** 2026-11-06
- **Commit:** tag `v0.40` = `562db7c4`
- **Firmware:** `DN2mod_v0.40_NEST_OS1.11.syx`, sha256 `a3e59afcdc7319093a58a3e653f839a021b87dd5d156c174212da726beeabf74` (the published file's)
- **USB upgrade buffer:** 2,078,580 of 2,097,152 bytes, 18,572 free
- **What it brought:**
  - Folders inside folders on the +Drive (six levels, browser and import page)
  - SLICE no longer says CANNOT READ IT (a signed time compare), its menus wait and retry, LINKED/UNLINKED start and end
  - SAMP/SLCE p-locks play exactly what is locked
  - slides survive copy, paste and undo
  - the TRIM preview's and sample pages' playheads follow at once
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.40.md`): Folders inside folders on the +Drive, a SLICE editor that reads its sample every time, a recorder that normalises like the DT2, slides that survive copy and paste, and a long list of your reports fixed. thanks takton, ptkrm, paQ, Pablo, mattv0216 and everyone who sent reports.
- **For us:** Before our series (it starts on v0.43).

## v0.39 · SLIDE

- **Released:** 2026-11-03
- **Commit:** tag `v0.39` = `7e8c5b45`
- **Firmware:** `DN2mod_v0.39_SLIDE_OS1.11.syx`, sha256 `cfb66854200e93e7e6a348be7e29980b3d36241c79673775b1aa1a1ae221fd10` (the published file's)
- **USB upgrade buffer:** 2,074,439 of 2,097,152 bytes, 22,713 free
- **What it brought:**
  - Parameter slides (SLD/SLEN, TRIG page 2)
  - resampling records the whole take (it kept ~2 ms, then the empty input)
  - THRES 0 learns its floor
  - +DRIVE look-alike samples matched by identity (">A003" on every row)
  - +DRIVE held arrows, FUNC page, pushed-knob page
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.39.md`): Parameter slides, resampling that records the whole take, a +Drive that tells look-alike samples apart, and s!Rwa²'s own start-up animation. thanks paQ, s!Rwa², and everyone who sent +Drive and recorder reports.
- **For us:** Before our series (it starts on v0.43).

## v0.38 · JUMP

- **Released:** 2026-11-02
- **Commit:** tag `v0.38` = `ee6b3452`
- **Firmware:** `DN2mod_v0.38_JUMP_OS1.11.syx`, sha256 `2ae262f766727f88ea0c2014c0e06a5a9115cbff9c876d961b05bab490ffef48` (the published file's)
- **USB upgrade buffer:** 2,068,682 of 2,097,152 bytes, 28,470 free
- **What it brought:**
  - Direct Jump (PTN + YES/NO)
  - per-project sample pools
  - new samples and recordings play at once (silent until a restart since v0.33)
  - THRES 0 waits for real sound
  - a SLICE/GRID KEYBOARD chord-memory crash
  - gate: 22 live adds + 3 recordings must play, MAIN recording, sample chords, the arp/chord-memory fuzz
- **Release note** (`releases/v0.38.md`): Direct Jump, per-project sample pools, and the fix for silent samples. thanks depaffect, ptkrm, \x0x/ and blskk for the reports.
- **For us:** Before our series (it starts on v0.43).

## v0.37 · INTRO

- **Released:** 2026-11-01
- **Commit:** tag `v0.37` = `459643b0`
- **Firmware:** `DN2mod_v0.37_INTRO_OS1.11.syx`, sha256 `dfd503d8816ad498eea953482984610edb4af239f4a5aa93c5448c6182a07ea0` (the published file's)
- **USB upgrade buffer:** 2,062,521 of 2,097,152 bytes, 34,631 free
- **What it brought:**
  - A start-up animation (a redraw based on s!Rwa²'s design) (59 frames, every one checked in the gate)
  - DDRW lighter (3 voices, same sound)
  - resampling MAIN records the main mix (it gave an empty sample)
  - the sample preview 6 dB down
  - polyphonic sample playback checked (chords on ONESHOT, WERP, SLICE)
- **Release note** (`releases/v0.37.md`): a new start-up animation, a lighter DDRW, and the MAIN resampling fix. big thanks to s!Rwa² for the animation, and to \x0x/ and paQ for the preview report.
- **For us:** Before our series (it starts on v0.43).

## v0.36 · VOICES

- **Released:** 2026-11-01
- **Commit:** tag `v0.36` = `5fce704b`
- **Firmware:** `DN2mod_v0.36_VOICES_OS1.11.syx`, sha256 `8027709cc26236356acb50291726f510d6c8b59e9781aef2456a6c39169ce135` (the published file's)
- **USB upgrade buffer:** 2,060,400 of 2,097,152 bytes, 36,752 free
- **What it brought:**
  - More Monomachine voices: SID, VO-6 and DENS from 2 to 4 at once, DDRW from 1 to 2 (the v0.26 fixed budget gone; the DSP-time guard decides)
  - a voice that doesn't fit is stolen cleanly (silent until its next note) instead of chopping in and out
  - DDRW/DENS's busiest tables in fast memory
  - a four-note chord test per Monomachine machine in the gate
- **Release note** (`releases/v0.36.md`): more Monomachine voices. thanks misterairplane for the report.
- **For us:** Before our series (it starts on v0.43).

## v0.35 · SWEEP

- **Released:** 2026-11-01
- **Commit:** tag `v0.35` = `586292cd`
- **Firmware:** `DN2mod_v0.35_SWEEP_OS1.11.syx`, sha256 `2cf0fae42cf8aacb29e483236f55d9a636edc022f0f176b315367d8875a07a4e` (the published file's)
- **USB upgrade buffer:** 2,060,299 of 2,097,152 bytes, 36,853 free
- **What it brought:**
  - The bug sweep: MACHINE SEL's empty FLTR column after choosing a machine low in the list (v0.33), the +DRIVE preview retriggering while held, SYN held shows our pages' values, LOAD TO PROJ skipping same-length samples, deleted folders left in the list (and the import page can delete folders), PERC's names on another track's LFO page (B10)
  - `dn2diag.py entries`
  - a new gate step that checks the drawn MACHINE SEL columns and SYN pages
- **Release note** (`releases/v0.35.md`): a release of fixes only: the bugs you reported, worked through one by one. thanks flupperich6l, misterairplane, Pablo Se7en, Kokozi, blskk and everyone who posted reports.
- **For us:** Before our series (it starts on v0.43).

## v0.34 · TIMING

- **Released:** 2026-10-31
- **Commit:** tag `v0.34` = `e61829ac`
- **Firmware:** `DN2mod_v0.34_TIMING_OS1.11.syx`, sha256 `22e79856d6ba10a9869a8ec3e44703261371f9366a60c9a72a4bb216ac181cd6` (the published file's)
- **USB upgrade buffer:** 2,059,188 of 2,097,152 bytes, 37,964 free
- **What it brought:**
  - The P-I voices that stayed dead (v0.33's guard never reset a wiped voice): fixed, and the guard now says which voice and whether its delay lines held the NaN (FUNC held: `V1D`/`V1X`; SysEx DIAG)
  - SCAN reads any DSP memory for NaN (`tools/dn2diag.py`)
  - the model's NaN as the core's
  - the gate: the audio interrupt at its real rate preempting our code (fuzz), the guard's wipe (runner 3w), the DSP's memory-cost clock
- **Release note** (`releases/v0.34.md`): the fix for the P-I voices that stayed dead, and the tools to find why they go bad in the first place. thanks misterairplane, Pablo Se7en, blskk and the owner's reports.
- **For us:** Before our series (it starts on v0.43).

## v0.33 · STEADY

- **Released:** 2026-10-30
- **Commit:** tag `v0.33` = `76725740`
- **Firmware:** `DN2mod_v0.33_STEADY_OS1.11.syx`, sha256 `4161fa4cc0c5d755116a889357741e27c3599e6ee8e931382d42f4d28b9f4cef` (the published file's)
- **USB upgrade buffer:** 2,058,481 of 2,097,152 bytes, 38,671 free
- **What it brought:**
  - The freeze hunt: a guard against all audio cutting out (a runaway voice), keys and menus that went dead (SLICE/GRID's YES after MACHINE SEL, keys whose release went elsewhere, the sample list left open on another track), stray DSP reads from a bad sample entry, a garbage-state and worst-case DSP stress test, a UI fuzz in the gate
  - +DRIVE preview (FUNC + YES), MOVE SELECTED, NEW FOLDER
  - PROJECT RAM ticks with YES
  - the recorder: no DEST, SRC/CHAN apart, TRIM zoom
  - slices from C1
  - and more (FIRMWARE.md)
- **Release note** (`releases/v0.33.md`): the stability release. thanks to everyone who reported bugs, especially Moog, CAT, Pablo Se7en, Kokozi, blskk and zuzsw.
- **For us:** Before our series (it starts on v0.43).

## v0.32 · DSP

- **Released:** 2026-10-29
- **Commit:** tag `v0.32` = `bf0f2afa`
- **Firmware:** `DN2mod_v0.32_DSP_OS1.11.syx`, sha256 `a992f5228d13a4a2199cda3252262aeb1f4465fed8bbbc7b51cdfac7495f9289` (the published file's)
- **USB upgrade buffer:** 2,056,057 of 2,097,152 bytes, 41,095 free
- **What it brought:**
  - The DSP-time fix: the Machinedrum and Monomachine voices' working state in the DSP's fast internal memory, a CPU guard that measures the stock's share, a DSP load meter (FUNC held on PERC/Monomachine pages)
  - FUNC + turn on our controls
- **Release note** (`releases/v0.32.md`): this is the big CPU / dropout release. thanks to @complex_ping, whose research notes for his OVERTONE firmware showed us that on the real unit, DSP cost is mostly memory access, not instruction count.
- **For us:** Before our series (it starts on v0.43).

## v0.31 · DRIVE

- **Released:** 2026-10-29
- **Commit:** tag `v0.31` = `3b5792af`
- **Firmware:** `DN2mod_v0.31_DRIVE_OS1.11.syx`, sha256 `9445fa093b86ddaa224969c84f8c49d67fe2fe21f9690ae837705337984bff28` (the published file's)
- **USB upgrade buffer:** 2,055,451 of 2,097,152 bytes, 41,701 free
- **What it brought:**
  - The +Drive library (about 20 GB, folders; LOAD TO PROJECT / LOAD TO TRK in the browser's +DRIVE), sent from the import tool or dn2samples.py
  - the kit's samples load first at power-on (LOADING n%)
  - a finished Machinedrum voice frees its DSP time
  - the browser's NO / NO held / page keys
- **Release note** (`releases/v0.31.md`): 1. power on with samples kept: LOADING n% on a sample track, and the pattern plays while it counts
- **For us:** Before our series (it starts on v0.43).

## v0.30.1 · AMDFIX

- **Released:** 2026-10-29
- **Commit:** source commit `be7a74a3` (no tag)
- **Firmware:** `DN2mod_v0.30.1_AMDFIX_OS1.11.syx`, sha256 `fa681de7a6a9815ded7dc9492fa70e6f6d0b1d8bdb08ad15ef4a0bbcc97ed03f` (the published file's)
- **USB upgrade buffer:** 2,050,805 of 2,097,152 bytes, 46,347 free
- **What it brought:**
  - Hotfix on v0.30: PERC's AMD no longer silences everything until a reboot (the sine it reads is loaded again)
- **For us:** Before our series (it starts on v0.43).

## v0.30 · FIXES

- **Released:** 2026-10-28
- **Commit:** source commit `50dddae5` (no tag)
- **Firmware:** `DN2mod_v0.30_FIXES_OS1.11.syx`, sha256 `55f56c0145eb64d188a076ded6855bbe5c9c0da29854f4decfe98d91773d16e2` (the published file's)
- **USB upgrade buffer:** 2,050,704 of 2,097,152 bytes, 46,448 free
- **What it brought:**
  - Stock Y/N questions (the OS update, the save) answered on every page
  - TRIG + YES is stock's
  - MACHINE SEL keeps SAMP between sample machines
  - the slice marker follows the track's voice
  - LFO depth on SAMP/SLCE
  - and more (FIRMWARE.md)
- **For us:** Before our series (it starts on v0.43).

## v0.29 · VOICES

- **Released:** 2026-10-28
- **Commit:** source commit `9b747fb` (no tag)
- **Firmware:** `DN2mod_v0.29_VOICES_OS1.11.syx`, sha256 `a2a37dd753caffef09b288336384df7c21715e8470712ab3a262013dff6e35f0` (the published file's)
- **USB upgrade buffer:** 2,049,593 of 2,097,152 bytes, 47,559 free
- **What it brought:**
  - Voices play newest first (PERC past 8 voices, Monomachine dead notes under dynamic allocation)
  - a finished Monomachine voice frees its DSP time (the third track silent)
  - multi-select and SELECT ALL/DELETE in the folder browser
  - CLEAR SLICE GRID
  - YES answers the save question on a SLICE/GRID page
- **For us:** Before our series (it starts on v0.43).

## v0.28 · MNM

- **Released:** 2026-10-28
- **Commit:** source commit `2395702` (no tag)
- **Firmware:** `DN2mod_v0.28_MNM_OS1.11.syx`, sha256 `5c4f69fde4008f118b626f4f7f4fa7f4f51de6f538e0812d002aa81e5a057215` (the published file's)
- **USB upgrade buffer:** 2,046,260 of 2,097,152 bytes, 50,892 free
- **What it brought:**
  - The Monomachine machines drawn as the Monomachine's (animated controls), their choice knobs with detents, each machine its own level
  - SHIFT and GRAN removed
  - KEYBOARD's first press of a new slice plays only that slice
- **For us:** Before our series (it starts on v0.43).

## v0.27 · GUARD

- **Released:** 2026-10-27
- **Commit:** source commit `4f25038` (no tag)
- **Firmware:** `DN2mod_v0.27_GUARD_OS1.11.syx`, sha256 `6e5acd44434c7c603318cc02dbbdfd5a69e576cc9600ae3295de90cf8b30c2e5` (the published file's)
- **USB upgrade buffer:** 2,049,189 of 2,097,152 bytes, 47,963 free
- **What it brought:**
  - v0.26 and MNM-1 merged into one line (the five Monomachine machines, without CZ/RESONATOR)
  - the DSP frame-time guard against the audio dropout
  - TRACK + PLAY no longer opens the sample list
  - FILE NAME arrows repeat
  - slice editor moves with FUNC held
  - and more (FIRMWARE.md)
- **For us:** Before our series (it starts on v0.43).

## v0.26 · SLICES

- **Released:** 2026-10-26
- **Commit:** source commit `b752ec4` (no tag)
- **Firmware:** `DN2mod_v0.26_SLICES_OS1.11.syx`, sha256 `4ad096d1aa153063241fef58c8720f2742c54d786fd236995ec03b5e2b745626` (the published file's)
- **USB upgrade buffer:** 2,020,101 of 2,097,152 bytes, 77,051 free
- **What it brought:**
  - The slice editor as the DT2's (FUNC + RIGHT splits, FUNC + LEFT removes, FUNC + YES previews, FUNC + G moves, playhead)
  - KEYBOARD plays slices in order
  - no pop-ups (sample list, slice menus)
  - PLAY/MODE/BARS/GRID four detents a choice
  - browser NO closes
  - name screen FUNC + PLAY clears, grid wraps, cursor moves on
- **For us:** Before our series (it starts on v0.43).

## MNM-1 · MONOMACHINE

- **Released:** 2026-10-26
- **Commit:** no tag, no source commit recorded
- **Firmware:** `DN2mod_MNM-1_MONOMACHINE_OS1.11.syx`, sha256 `daa47def96b036fdd3aeeef66504daf17a0399349c46f765aa395e6d50e37273` (the published file's)
- **USB upgrade buffer:** 2,047,775 of 2,097,152 bytes, 49,377 free
- **What it brought:**
  - A separate line: v0.25 without CZ/RESONATOR, plus the Monomachine's SID 6581, DPRO Wave, DPRO Ddrw, DPRO Dens and VO-6
- **For us:** Before our series (it starts on v0.43).

## v0.25 · BROWSER

- **Released:** 2026-10-26
- **Commit:** source commit `ba3347c` (no tag)
- **Firmware:** `DN2mod_v0.25_BROWSER_OS1.11.syx`, sha256 `bf838003ef8beb29f5903cd5a67f59cae4f6bfebead35ac11877b19cfc2a7f9a` (the published file's)
- **USB upgrade buffer:** 2,019,596 of 2,097,152 bytes, 77,556 free
- **What it brought:**
  - The playhead on the waveform
  - the DT2's sample list and +Drive-style folder browser (SAMPLE ACTION: load, rename, delete)
  - the recorder as the DT2's (RECORDING, NORMALIZING, TRIM with preview, FILE NAME, ASSIGN)
  - GRID/SLICE slice locks
  - KEYBOARD's next 16 slices
  - and more (FIRMWARE.md)
- **For us:** Before our series (it starts on v0.43).

## v0.24 · PI

- **Released:** 2026-10-25
- **Commit:** source commit `7589d67` (no tag)
- **Firmware:** `DN2mod_v0.24_PI_OS1.11.syx`, sha256 `f5853cdb5947204c5ada072f96ea02eb1890a015a2bc151a697b0fe67401d78c` (the published file's)
- **USB upgrade buffer:** 2,013,940 of 2,097,152 bytes, 83,212 free
- **What it brought:**
  - The Machinedrum's nine P-I machines on PERC (PI-BD, SD, MT, ML, MA, RS, RC, CC, HH) from your MD firmware, +6 dB
  - the first hit after choosing an MD machine is now the MD's own
- **For us:** Before our series (it starts on v0.43).

## v0.23 · SLICE

- **Released:** 2026-10-24
- **Commit:** source commit `2f63d3e` (no tag)
- **Firmware:** `DN2mod_v0.23_SLICE_OS1.11.syx`, sha256 `d3468486559f4ad14c378a8b99d875b06ee2be31dde4c6cd69da37d97cc1c5ee` (the published file's)
- **USB upgrade buffer:** 1,999,901 of 2,097,152 bytes, 97,251 free
- **What it brought:**
  - SLICE's own menus (YES: EDIT SLICE POINTS, CREATE SLICE GRID with SLICES 2-64 and TR.DET), the slice editor, SLICES on the trig keys (KEYBOARD, SLCE NOTE)
  - a sample with no slices plays whole
- **For us:** Before our series (it starts on v0.43).

## v0.22 · RECORDER

- **Released:** 2026-10-24
- **Commit:** source commit `e6810ac` (no tag)
- **Firmware:** `DN2mod_v0.22_RECORDER_OS1.11.syx`, sha256 `accc18df58ef54348933a9830d9e9310e4bef521dcd33339fcb8ccf7ed718f94` (the published file's)
- **USB upgrade buffer:** 1,995,356 of 2,097,152 bytes, 101,796 free
- **What it brought:**
  - The RECORDER is its own screen (FUNC + VOICE) with the DT2's TRIM, NAME and ASSIGN steps
  - recordings to any slot
  - 400 MB for samples (after a RAM check at power-on)
  - MD machines +6 dB
  - a browser import tool
  - ONESHOT never goes silent at LEN 0
- **For us:** Before our series (it starts on v0.43).

## v0.21 · KNOBS

- **Released:** 2026-10-23
- **Commit:** source commit `8e3e5e7` (no tag)
- **Firmware:** `DN2mod_v0.21_KNOBS_OS1.11.syx`, sha256 `173948455e1a7668ab0797403e1eb7923dfb69f437ddf8d1c744f9201cfa4094` (the published file's)
- **USB upgrade buffer:** 1,991,417 of 2,097,152 bytes, 105,735 free
- **What it brought:**
  - RESONATOR and CZ PHASE page 1 in the Elektron style: knobs for continuous controls, choices (WAVE, SEL, OCT, MOD, KF, SUS) by name in a box
- **For us:** Before our series (it starts on v0.43).

## v0.20 · FIXES

- **Released:** 2026-10-23
- **Commit:** source commit `61be36e` (no tag)
- **Firmware:** `DN2mod_v0.20_FIXES_OS1.11.syx`, sha256 `e87c23626cc794547e65275176ae7f6cc914d73d86a086a09fa33d717641eb8f` (the published file's)
- **USB upgrade buffer:** 1,991,619 of 2,097,152 bytes, 105,533 free
- **What it brought:**
  - Fixes: the buzz on WaveTone/FM after a sample or PERC track (the link no longer touches the DSP's per-track routing), the RECORDER's flashing, SLICE's pages, the sample list
  - PERC drawn as the Machinedrum's screen
  - sample pages in the DT2's own geometry
- **For us:** Before our series (it starts on v0.43).

## v0.19 · SLICE

- **Released:** 2026-10-23
- **Commit:** source commit `de12fa5` (no tag)
- **Firmware:** `DN2mod_v0.19_SLICE_OS1.11.syx`, sha256 `5bf20c2e9b2d602dd0fd122be459fa43983bfc7904793834b817d401cfd1cf1e` (the published file's)
- **USB upgrade buffer:** 1,988,690 of 2,097,152 bytes, 108,462 free
- **What it brought:**
  - SLICE, the Digitakt II's sixth sample machine: your WAV's cue points (or a grid, or its hits) as up to 64 slices, SLCE / LEN / NOTE mode, slices marked on the waveform
- **For us:** Before our series (it starts on v0.43).

## v0.18 · DT2-ENGINE

- **Released:** 2026-10-23
- **Commit:** source commit `cbf5a1a` (no tag)
- **Firmware:** `DN2mod_v0.18_DT2-ENGINE_OS1.11.syx`, sha256 `8ef50012e8dd0936c93ec5bb504583ca7c53830647ce45a0883d795abb8e6576` (the published file's)
- **USB upgrade buffer:** 1,987,983 of 2,097,152 bytes, 109,169 free
- **What it brought:**
  - The Digitakt II's own sample engine: its interpolator and decimator, its STRETCH, WERP's clock, GRID NOTE mode, BARS 1-8 and SEG 1/32-1/8, no clicks at starts, ends and retriggers
- **For us:** Before our series (it starts on v0.43).

## v0.17 · MACHINEDRUM

- **Released:** 2026-10-22
- **Commit:** source commit `f98caa6` (no tag)
- **Firmware:** `DN2mod_v0.17_MACHINEDRUM_OS1.11.syx`, sha256 `9803119ed145485d8b5c9e1067eaec366b4bb24a8d08128f85634e5936cb878c` (the published file's)
- **USB upgrade buffer:** 1,982,125 of 2,097,152 bytes, 115,027 free
- **What it brought:**
  - PERC is the Machinedrum: its 25 TRX/EFM/GND machines from the MD's own firmware (every reference case matches), TYPE p-lockable as before
- **For us:** Before our series (it starts on v0.43).

## v0.16 · DRIVE

- **Released:** 2026-10-22
- **Commit:** source commit `b502e6d` (no tag)
- **Firmware:** `DN2mod_v0.16_DRIVE_OS1.11.syx`, sha256 `98da318511036ff8acf8349f8f0d83c7052f35270a75774aa8570f0dd665af29` (the published file's)
- **USB upgrade buffer:** 1,961,622 of 2,097,152 bytes, 135,530 free
- **What it brought:**
  - 96 MB of your samples on the +Drive, loaded at power-on over a fast checked link
  - recordings kept after power-off
  - the SAMP name list
  - waveforms for every slot
- **For us:** Before our series (it starts on v0.43).

## v0.15 · RECORDER

- **Released:** 2026-10-22
- **Commit:** source commit `6032b50` (no tag)
- **Firmware:** `DN2mod_v0.15_RECORDER_OS1.11.syx`, sha256 `ac54c048b93474ed8f0bd12abd07966b8589400710de75150f9c59c535df2edf` (the published file's)
- **USB upgrade buffer:** 1,957,986 of 2,097,152 bytes, 139,166 free
- **What it brought:**
  - DT2 SRC pages (knobs, waveform, RECORDER), one encoder click a choice, value names in the header, loops follow the knobs live
  - RECORDER: SRC IN/MAIN/TRK1-16, CHAN, YES records, ARM, R.LEN, R.STRT
- **For us:** Before our series (it starts on v0.43).

## v0.14 · SAMPLING

- **Released:** 2026-10-22
- **Commit:** source commit `eb06398` (no tag)
- **Firmware:** `DN2mod_v0.14_SAMPLING_OS1.11.syx`, sha256 `fd3253d66e16cd72c9ec7dc47e9b149820464a99588333b9cb134fe2beb0ac25` (the published file's)
- **USB upgrade buffer:** 1,955,057 of 2,097,152 bytes, 142,095 free
- **What it brought:**
  - Sampling: page 2 of every sample machine records IN / IN L / IN R / MAIN into SAMP 124-127 (threshold, length)
  - ONESHOT's CFAD heard
- **For us:** Before our series (it starts on v0.43).

## v0.13 · SAMPLER

- **Released:** 2026-10-22
- **Commit:** source commit `602ee63` (no tag)
- **Firmware:** `DN2mod_v0.13_SAMPLER_OS1.11.syx`, sha256 `ae5637c4b5a04661179d7d36d1619901662958c0fa788f2328a7c0f659c61fdb` (the published file's)
- **USB upgrade buffer:** 1,953,542 of 2,097,152 bytes, 143,610 free
- **What it brought:**
  - The Digitakt II's sample machines (ONESHOT, WERP, STRETCH, REPITCH, GRID) with DT2-style pages
  - four test sounds
  - your WAVs over USB, kept on the +Drive
- **For us:** Before our series (it starts on v0.43).

## v0.12 · PERC-FX

- **Released:** 2026-10-21
- **Commit:** source commit `0c682bf` (no tag)
- **Firmware:** `DN2mod_v0.12_PERC-FX_OS1.11.syx`, sha256 `c441b07c26e42a31b77ac3c366724fba7a7c84b5f7fa11ffab410b14a26dbb79` (the published file's)
- **USB upgrade buffer:** 1,915,364 of 2,097,152 bytes, 181,788 free
- **What it brought:**
  - PERC: labels follow TYPE
  - page 1 the machine's 8 parameters
  - page 2 TYPE + Machinedrum effects (AMD AMF EQF EQG FLTF FLTW FLTQ)
  - no stray ring
- **For us:** Before our series (it starts on v0.43).

## v0.11 · PERC

- **Released:** 2026-10-20
- **Commit:** source commit `5ff5e05` (no tag)
- **Firmware:** `DN2mod_v0.11_PERC_OS1.11.syx`, sha256 `9e44b90562348210be34a8edb549599b35306795a94507e5db6ddf340764f13d` (the published file's)
- **USB upgrade buffer:** 1,914,556 of 2,097,152 bytes, 182,596 free
- **What it brought:**
  - PERC: your 24 Ravel drum machines (TRX/EFM/GND) as a machine, TYPE + 8 named parameters
  - Waverider removed
- **For us:** Before our series (it starts on v0.43).

## v0.10 · GRAN

- **Released:** 2026-10-20
- **Commit:** source commit `456d4b9` (no tag)
- **Firmware:** `DN2mod_v0.10_GRAN_OS1.11.syx`, sha256 `fb18ef71eda483bd0592b145fd6b567b340c0317cc8c092fcf52b88ce8400910` (the published file's)
- **USB upgrade buffer:** 2,080,802 of 2,097,152 bytes, 16,350 free
- **What it brought:**
  - No more dead notes on RESONATOR/CZ (voice stealing)
  - PING/SHFT TYPE by name
  - Waverider osc 2 (page 2)
  - GRAN granular filter type
- **For us:** Before our series (it starts on v0.43).

## v0.9 · CZ-release

- **Released:** 2026-10-19
- **Commit:** source commit `b782505` (no tag)
- **Firmware:** `DN2mod_v0.9_CZ-release_OS1.11.syx`, sha256 `850bd00abd6f9f84c112e7ac7d6681339bdcb9e2542286337357e9f7c4a51c2d` (the published file's)
- **USB upgrade buffer:** 2,076,863 of 2,097,152 bytes, 20,289 free
- **What it brought:**
  - CZ's release: the DCW envelope runs on past its sustain step at note-off, as on a real CZ
- **For us:** Before our series (it starts on v0.43).

## v0.8 · CZ

- **Released:** 2026-10-18
- **Commit:** source commit `89b057b` (no tag)
- **Firmware:** `DN2mod_v0.8_CZ_OS1.11.syx`, sha256 `5301fb4169f9d5f97c35109a15216c847e69106b56e06dc571ca4f6562fdf897` (the published file's)
- **USB upgrade buffer:** 2,076,863 of 2,097,152 bytes, 20,289 free
- **What it brought:**
  - Everything in v0.7 (CZ PHASE, RESONATOR, SHIFT, PING, Waverider), sized to fit the USB upgrade: Waverider has 9 tables (BITS, PHAS out)
- **For us:** Before our series (it starts on v0.43).

## v0.7 · CZ

- **Released:** 2026-10-18 · **withdrawn**
- **Commit:** source commit `37fd1f4` (no tag)
- **Firmware:** `DN2mod_v0.7_CZ_OS1.11.syx`, sha256 `0751bb0dfab83d4e9d227db7d1f9eb1ce2a1967b0e93d3db40e5901cf56c4527`
- **USB upgrade buffer:** file not on the builds branch (withdrawn or superseded)
- **What it brought:**
  - CZ PHASE machine (Casio CZ phase distortion), 8-step DCW envelope on pages 2–3, up to 6 voices
- **For us:** Before our series (it starts on v0.43).

## v0.6 · RESONATOR

- **Released:** 2026-10-18 · **withdrawn**
- **Commit:** source commit `8e6854e` (no tag)
- **Firmware:** `DN2mod_v0.6_RESONATOR_OS1.11.syx`, sha256 `920ee105803cd1114770b38bdf94b8de325539c73b31371144795d495f5dd847`
- **USB upgrade buffer:** file not on the builds branch (withdrawn or superseded)
- **What it brought:**
  - RESONATOR machine (Rings-style modal resonator), up to 4 voices
- **For us:** Before our series (it starts on v0.43).

## v0.5 · SHIFT

- **Released:** 2026-10-18 · **withdrawn**
- **Commit:** source commit `be8d0ad` (no tag)
- **Firmware:** `DN2mod_v0.5_SHIFT_OS1.11.syx`, sha256 `1ff987df0d6dd8ef3ed718682bf9e899b1f9af2fe8b71995c29d66a63e315e98`
- **USB upgrade buffer:** file not on the builds branch (withdrawn or superseded)
- **What it brought:**
  - SHIFT filter type (frequency shifter) beside PING
  - DSP memory packed tighter
- **For us:** Before our series (it starts on v0.43).

## v0.4 · PING

- **Released:** 2026-10-13 · **withdrawn**
- **Commit:** source commit `43e4d58` (no tag)
- **Firmware:** `DN2mod_v0.4_PING-filter_OS1.11.syx`, sha256 `86fc590931251776b14b7bad075336177f5b20aca60fc6c8bf557ec892d427dc`
- **USB upgrade buffer:** file not on the builds branch (withdrawn or superseded)
- **What it brought:**
  - PING filter type (SVF / LADR / VCFQ / LPG) on the FLTR page, any machine
- **For us:** Before our series (it starts on v0.43).

## v0.3 · Waverider-W2

- **Released:** 2026-10-11
- **Commit:** source commit `3514819` (no tag)
- **Firmware:** `DN2mod_v0.3_Waverider-W2_OS1.11.syx`, sha256 `8cd7236c2e84b8e931174b91c99f16393cd899b6bcd602ea6de044ffee194da0` (the published file's)
- **USB upgrade buffer:** 2,095,952 of 2,097,152 bytes, 1,200 free
- **What it brought:**
  - Waverider W2: all page-1 controls, built-in scanner, its names in the LFO lists
- **For us:** Before our series (it starts on v0.43).

## v0.2 · Waverider

- **Released:** 2026-10-11
- **Commit:** no tag, no source commit recorded
- **Firmware:** none published
- **USB upgrade buffer:** no published file
- **What it brought:**
  - Waverider W5: 11 tables, POS glide, display that follows the sound
- **For us:** Before our series (it starts on v0.43).

## v0.1 · Waverider

- **Released:** 2026-10-06
- **Commit:** no tag, no source commit recorded
- **Firmware:** none published
- **USB upgrade buffer:** no published file
- **What it brought:**
  - Waverider: a wavetable machine in MACHINE SEL
- **For us:** Before our series (it starts on v0.43).
