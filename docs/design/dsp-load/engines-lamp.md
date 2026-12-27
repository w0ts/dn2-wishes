# The sample engines as a lamp (`dt2`, for 2.1): stage 1, the design (2026-12-25, branch claude/englamp)

The User (2026-12-25): "i understand some functions of samplers are 'fundation' and cannot be easily moved to a lamp and the
recorder. but the engines... we should. go", for release 2.1. This is stage 1: the design for the User's OK. Nothing in the
firmware changed. It follows plugins.md section 11 (the study of 12-15), 10.2/10.3 (load on use) and 12 (lamp ABI 1.x).

Marks: **[M]** measured on main 75bbb87e (the command or script is named), **[D]** read from code or a document,
**[E]** an estimate.

How the numbers were measured [M]: three study scripts in the session's scratch (not kept):
- `mark.py` emits `dnfw.sampler.program.program_spans` with a marker around each routine. The emitted text has exactly the
  checked-in objects' instruction counts (smp 5,456, smpst 918, smpsr 1,088), so each instruction's bytes come from
  `csrc/waverider/sharc/{smp,smpst,smpsr}.json` `instruction_offsets`.
- `refs.py` classifies every literal of the engine part by `dnfw.waverider.imports`' own rules (JUMP/CALL targets,
  `DM(0x..)`, register loads).
- `poolfit.py` reads every unit of the nine 2.0.0 release lamps (`wishes/v2.0.0/lamps/*.lamp`: code words, areas) and
  places them first-fit on 0x100 in `lou.blocks()` (+ `lou.TAB`).

## 1. What smp.asm holds today [M]

`smp.asm` (sw 0xbdaf00, L2 0x200B5E00, span 0x6600 = 26,112 B with pvmix at its end) is 23,862 B of code. Two more
spans of the same program: `smpst.asm` (the stereo reader, 4,044 B, at the end of PERC's span, `STEREO_ROOM` 0x1400) and
`smpsr.asm` (STRETCH, 5,256 B, L2 0x200A0000, room 0x1800 with its job memory at the top).

| part | bytes | where | goes |
|---|---:|---|---|
| tdm_rx (the fast link in) | 1,172 | smp | base |
| verify_step | 330 | smp | base |
| recorder | 4,060 | smp | base |
| probe | 702 | smp | base |
| levels + lvmax/lvkeep/lvbit | 628 | smp | base |
| tdm_tx (the fast link out) | 1,880 | smp | base |
| pair/stretch new_block | 50 | smp | base |
| the slot loop, type test, frame guard (`G.around`), other/next | 948 | smp | base |
| out_guard | 112 | smp | base |
| owed_key (the guard's) | 166 | smp | base |
| **foundation in smp** | **10,048** | | **base** |
| voice (start, live, region, render, fetch, werp, slices, the passes) | 8,324 | smp | unit |
| silence | 168 | smp | unit |
| sub tick (the reader's per-sample step) | 2,602 | smp | unit |
| sub tempo | 1,206 | smp | unit |
| STRETCH's subs housed in smp (st_beats, st_algo, st_bounds, st_scan_at, st_clock) | 1,398 | smp | unit |
| subs exp2, ramp | 116 | smp | unit |
| the stereo reader (all of smpst) | 4,044 | smpst | unit (except the guard pieces, below) |
| STRETCH (all of smpsr) | 5,256 | smpsr | unit |
| **the engines** | **23,114** | | **unit** |
| pvmix (the recorder's preview, its own object) | 1,994 | pvmix | base |

The engines are not seven routines. ONESHOT, WERP, REPITCH, GRID, SLICE and FLEX share one voice body and one reader.
Each type branches inside it (`start`, `werp_*`, `slice_*`, `tempo`). STRETCH has its own render (smpsr) but shares
`start`, `live`, `region`, `tempo` and the passes [D, program.py `voice`, `rendered`].

## 2. The cut

**Stays in the base:** the whole block front, in the order it runs today: tdm_rx, verify, recorder, probe, levels, tdm_tx,
`pair.new_block`, `stretch.new_block`. Also:
- the slot loop with `order_slot`, the type test and `G.around` (the frame guard: cost, struck, stop, owed notes, OWED_KEYS);
- out_guard (every sample voice's output held to ±OUT_LIMIT, NaN kills the block), its right side included: today
  `pair.out_of_line("guard")` and `("blown")` put two small pieces in smpst. They go back into the base span;
- pvmix, the recorder's preview;
- every table: the polyphase coefficients (L1 0x300000, 6,144 B), DTAB, the pool;
- the whole ColdFire side: link.c, pools.c, rec*.c, slice.c, smp_page.c, the RECORDS in `sampler/machines.py`.

So the sample link, the recorder, FLEX's takes, the +Drive preview and the guard all work without the lamp.

**Goes into the unit `u_dt2`:** `voice()` with every subroutine only it calls (tick, tempo, exp2, ramp, the five st_*), and the
smpst and smpsr spans as they are. In the generator: `program_spans` emits the base span and the unit's text. The unit is
assembled like the syngenie units (`emit_subs(own=)`, its labels its own), so the instructions are the same calls of the
same `Prog`. The `_FLOW.fold` R12 pass runs on each side separately: no fold may lean on a value set across the boundary.

**The seam (1 patch site, 1 code import):**
- Inside `G.around`'s voice lambda, the inline `voice(p, L)` becomes `JUMP` to a one-word dispatch table `SMP_GTAB` (a JUMP
  word in DM, like PERC's step tables; the loader patches it), then a label `wr_sm_vend`. The unit's last instruction is
  `JUMP wr_sm_vend` (a code import). `out_guard` runs after it, as today.
- With no unit LIVE, `SMP_GTAB` jumps to a base stub (~60 B [E]): the slot's buffer zeroed (stereo: both sides), the voice
  off (`V.on = 0`), back to `wr_sm_vend`. A sample track without the lamp is silent and the guard is unchanged.
- Registers: the unit gets and leaves exactly what the inline code does today. It is the same code: entry state = after
  `G.around`'s admit, exit = before out_guard.

**Layout freed in the base [M sizes; D adjacency]:**
- smpsr's 0x1800 at 0x200A0000 sits right after pool block A (0x20099300..0x200A0000): block A grows to 34,048 B.
- smpst's code room sits right after block B's end (PERC's span end; `STEREO_ROOM` goes to 0). Block B grows by 5,120 B to
  113,408. The right decimators (768 B) become a unit area.
- smp's span goes from 0x6600 to ~0x3000 (10,048 + the stub + pvmix 1,994 + tail): **13,824 B freed**. It is not next to
  block C: JSEND (0x500) and the P-I curve (0x800) lie between them. Proposed: move those two above the shorter smp span, so
  block C grows from 27,904 to ~45,056 B in one piece. The other way is a 5th block; lou.c takes as many blocks as
  `LOU_BLK` lists.
- STRETCH's job memory (L2 0x200A15C0..0x200A1800, 576 B; JOB, SUMS, TEMPLATE) becomes a unit L2 area. It is zeros at
  load, and JOB `owner` 0 = no job, which is the right start.
- **Freed in all: ~25.1 KB [M + E rounding].**

## 3. The references: what becomes an ABI 1.1 import [M, refs.py]

The engine part makes 1,181 literal references:
- **602 to its own code** (548 JUMP/CALL/loads into the engine spans and 54 return words `I12 = label - 1`). These become
  relocations: 602 against `RELOC_MAX` 1,024.
- **238 to blocks ABI 1.0 already has:** mnm 183 (`SMP_FAST_DM` is `MNM_RENDER_DM`: the reader's L1 scratch), stock112 39
  (BUFFERS, RECORDS, NOTE_CELLS, the frame's trigger words), clock 6, vcright 6, percl2 3, percexp2 1.
- **2 base code targets:** `wr_sm_guard_back`, `wr_sm_blown_back`, from the out_guard pieces in smpst that go back to the
  base. The unit then calls **no base routine**: its subroutines are all its own.
- **339 + 13 + 7 to places no block has yet.** ABI 1.1 is unreleased, so they are appended with `scripts/abi_entry.py 1.1`:

| new import (proposed) | kind | anchor | what | refs |
|---|---|---|---|---:|
| `smpvoice` | block | L1 0x2DEF00, 0x800 | the 16 voices' state, 128 B each (`program.V`) | 1+ (base + offsets) |
| `smpsc` | block | L1 0x2DF700, 0x100 | the sample machines' scratch (`SC_WORDS`, REC_GAIN's two words) | 30 addresses |
| `smpdec` | block | L1 0x2DFD80, 0x380 | the decimators (16 x 48 B), DTAB (20 B), the taps line | 29 addresses |
| `relatch` | block | L1 0x2E0100 | RELATCH (`program.RELATCH`, 24 blocks) | 1 |
| `smptab` | block | L1 0x300000, 0x1800 | the interpolator's coefficients (base data, `SMP_TABLES_DM`) | 3 |
| `smpl1b2` | block (or 2) | L1 0x301C80.., 0x31A880.., 0x31BC30 | L1 block 2 words the stereo reader reads (`stereo.KEPT_L1` and two more; their owners named in step 1) | 10 |
| `smpdir` | block | DDR 0x84000000 | the pool's directory (`SMP_POOL_DDR`, `PV_TABLE`) | 6 |
| (`poolctl`, step 1) | block | DDR 0x8BFE0000 | the pool's SLICE_AREA (POOL_DDR + 0x7FE0000), which the reader adds slot x stride to: inside step 1's `poolctl`, so no block of its own | 1 |
| `wr_sm_vend` | code | smp | the voice's way back to out_guard | 1 |
| site kind `smp` | site | `SMP_GTAB` | the one dispatch word the unit patches | 1 patch |

STRETCH's 39 job references (0x200A15C0..0x200A17FC) become **area** relocations, not imports: only the engines use those words.

**A gap in today's import check [M].** `imports.address_like` treats L1 as 0x200000..0x2FFFFF and DDR only below
0x84000000. So the check that refuses a left-out import word (12.3a) does not see L1 blocks 2-3 (0x300000..0x39FFFF) or the
sample pool (0x84000000 up). Without a fix, the engines' 20 references there would ship as absolute addresses with no
error. I widened the rule in a scratch run (L1 to 0x3A0000, DDR to the pool's end): 15 of today's 45 units are then
refused.
- Two are real base addresses that are not imported today: u_filter2 `0x31B000` (FILTER 2's L1 data) and u_tape
  `0x8BFDFF00` (the pool).
- The other 13 are constants that look like addresses (RIFT's `0x91000100`/`0x91000080` in 10 units, FDN8's `0x90000000`, MD's
  `0x399999`/`0x333333`). They go into `imports.CONSTANTS`.

**Built (step 1, e3c5b6f8), with two corrections to the above.**
- 11 of the "13 constants" were the units' own area link values (reloc.AREA_LINK0 0x90000000 + j << 24: RIFT's 0x91000100 /
  0x91000080, FDN8's 0x90000000), not constants. `imports.import_scope` leaves that window out.
- With L1 cut to the real blocks (block 2 0x300000..0x31FFFF, block 3 0x380000..0x39FFFF), MD's 0x333333 is outside the
  scope. Only u_mde's 0x399999 joins `CONSTANTS`.

The widened check found one more place: u_filter2 reads the voice chain's MASK (0x301C80) and a pool control word
(0x8BFF6200). 1.1 appends three blocks:

| # | block | what |
|---:|---|---|
| 63 | `f2l1` | FILTER 2's L1 data, 0x31B000..0x31C000 |
| 64 | `poolctl` | the pool's control words: POOL_DDR + TABLE_READY to + REC_END, holding TAPE's page, the slices, the preview table and the inserts' area 2 |
| 65 | `vcl1` | the voice chain's L1 words, live.WORK..L1_END |

The PERC packer keeps `address_like`, so no generated code changes. Left open: the pool's TABLE_AREA. u_mde reads it from
PERC's constant pool, and naming it makes the pool-note rule refuse u_mde until `dnfw.perc.cpool` keeps that load
immediate, which changes u_mde's code (a decision).

As first planned, the fix was step 1 of this work. It changes FILTER 2's and TAPE's import words (1.1, unreleased). Their 2.0.0 (ABI
1.0) files keep working only while those two addresses do not move, and `abi-old` checks that.

## 4. One lamp, one genie, a type alias

- **One unit for the seven types, not one per family.** Six types share the voice body and the reader (12.4 KB in smp
  plus the stereo reader). STRETCH alone would need the shared voice frame too. Two units (reader ~16.5 KB, STRETCH ~18.7 KB
  [E from section 1]) take ~35 KB when both play, against 23 KB for one. The reader's six types would still need the alias
  below. Seven units (one per type) would each repeat the body.
- **The lamp: id `dt2`**, its own lamp beside `dn2mk2` (FM+). Section 11's decision 1 recommended two lamps. Upstream's code
  is AGPL-3.0: the notice and the source link go in `dt2.lamp.info.json`, as dn2mk2's do (10.7). Nothing is published
  upstream.
- **The genie key is ONESHOT's type (0x200 + 8)**, plus an alias: types 9-13 and 17 count as 8 wherever a machine key is
  matched to a track's type. That is three places:
  - `lou.c` `want_all`, with its sound-lock and preview checks (ColdFire);
  - `ldserve` `x_inuse`, on the DSP (~6 instructions; ldr2 is 3,792 of its 4,096 B [M], 304 B free);
  - `mgenie.c` `syn_ready`.

  The alias comes from one table generated from `dsp.SMP_TYPES`. This is the "type alias" 10.7 deferred for FM+. FM+ could
  then become one genie too, later.
- **One description:** presence only, class 2 like the engines'. Its name is the User's choice (decision 4). The base keeps
  every page, name and record, as for the `wishes` engines. Without the lamp, `syn_ready` takes the seven types out of
  MACHINE SEL, and a track on one shows "?".
- **The file [E]:** ~23 KB of code, 602 relocations, ~590 import words, two areas (STRETCH's job memory 576 B, the right
  decimators 768 B), one description: **~29 KB**, under `LAMP_FILE_MAX` 128 KiB. Units in the library: +1 (MAX_UNITS 192).

## 5. The fit in the L2 pool [M, poolfit.py on the 2.0.0 release lamps]

The pool: blocks A 27,904, B 108,288, C 27,904 and D 61,440 (225,536 B), plus stock's table room `TAB` (296,960 B), which is
lent to lamps only when they do not fit in the blocks. The nine release lamps' units and their L2 areas come to 613,764 B.

| case | every unit of every release lamp at once, largest first | |
|---|---|---:|
| today | does not fit in blocks + TAB | 99,072 B left out |
| the unit added, the base's spans left as they are | worse | 123,648 B left out |
| **the unit added, the freed spans in the pool** (A 34,048, B 113,408, C 45,056, D) | **slightly better than today** | **95,232 B left out** |

- **Every lamp at once does not fit today either.** Load on use (10.2/10.3) puts only what the project plays in the pool;
  a full pool refuses with POOL FULL. The question is whether this makes it worse.
- **It does not.** The base gives ~25.1 KB and the unit takes ~24.4 KB (code + areas), and only while a sample track
  sounds. A project with no sample track has ~25 KB more pool than today. A sampler project with a few genies fits easily:
  23 KB of a 254 KB pool.
- **The one new risk:** today a sample track always plays. With the lamp, a project that has already filled the pool
  (for example MD + RIFT's FASCIA + PLAITS) and then takes a sample machine gets POOL FULL, and that track is silent. The unit
  is one 23 KB piece, which needs one hole that large. Holes that large after the change: A 34 KB, B 113 KB, C 45 KB, D 61 KB,
  TAB 297 KB. See decision 2.
- No PERC groups move and no DDR fallback is needed: section 11's "only after the PERC move" is already met (PERC's engines
  left in 2.0).

## 6. The cost per voice

- **The same instructions [D].** The unit is emitted by the same `Prog` calls; only its own addresses (relocated) and
  its import fields differ. The output is bit exact by construction, and the checks below prove it on the code.
- **Added per sounding sample voice-block:** 3 jumps (into `SMP_GTAB`, on to the unit, back to `wr_sm_vend`) [D]. That is
  about 12-15 cycles [E]. At 16 voices, ~240 cycles of the 666,667-cycle frame: **+0.04 %** [E].
- **Offset, so nothing gets slower (proposed, decision 3):** the type test today is 7 x (load, COMP, IF EQ JUMP) [D, smp.asm
  lines 2318-2338]. That is 22 instructions for every non-sample slot that reaches it and ~3-21 for a sample one. A range
  test (8..13 unsigned, then 17) is at most 9. It saves 13 instructions on each non-sample slot and on average ~6 on a
  sample one: more than the 3 jumps cost. Its outputs are bit exact: it changes control flow only.
- **The I-cache [E, not measured]:** the engines run from one place in the pool instead of three spans. With 23 KB of code
  and a 16 KiB I-cache, misses exist today and the new place can change them either way. The runner does not model the
  I-cache. The DN2's CPU row (meter) before/after is the measure: an A/B on the User's DN2.
- **Load time [D lou: MDMA1 64 KB a block, RCHUNK 32 relocations a block]:** one copy block plus ~19 relocation blocks ≈
  13 ms from a pick or a project LOAD to the first sound of a sample track. Today it is instant. Other tracks are not
  touched.
- Reference: 28,800-29,400 cycles a sample voice [D, plugins.md 11 (12-15)]. STRETCH changed on 12-25, so `sharc:smpcost`
  re-measures it on main and on the cut (step 6).

## 7. Old projects and a missing lamp (the MD rule)

- Types never change in a project. With the lamp a project plays exactly as on main.
- Without the lamp (not installed, deleted, or refused):
  - the track is silent and its data is kept: SAMP, the slices, the locks and the pages are the base's, never touched;
  - the seven types leave MACHINE SEL, and a track's box shows "?";
  - a LOAD gives the missing-lamp dialog (`lmiss`), which names `dt2` once;
  - Total Recall treats it as a lamp's machine (`recall-wide`).
- **What still works without the lamp:**
  - the recorder records;
  - FLEX takes go into their buffers;
  - +Drive previews and AUTO-PREVIEW play (pvmix is base);
  - the sample link and the pool are untouched;
  - SAVE keeps everything.
- The preset list's preview of a sample preset loads the unit while previewed (`pvlamp`'s rule), as for any genie.

## 8. Installer, manager, app

- `scripts/wishes_lamps.py` `RELEASE_LAMPS`: add `("dt2", "pack-dt2")`. Proposed position: right after `wishes`; LAMP ORDER
  is ours first.
- `tools/dn2lamps.py pack-dt2`: one unit, one description, the info JSON with the AGPL notice. `lamp.unpaired` already
  pairs the one description with the one unit.
- The release row in `wishes.json` (`lamps`, `lamp_abi` 1.1) comes from it. `site/wishes-lamps.js` and the Wishes app's
  installer are data-driven from that row [D].
- Proposed: a line on the checklist when `dt2` is unticked: "without it the sample machines do not play". Decision 5.
- **The Wishes app:**
  - `app/crates/dn2ui/src/engines.rs` groups machines by lamp: the seven types move from the built-in group to `dt2`'s;
  - `app/crates/wishmidi/src/lamps.rs` names the lamp owners;
  - `app/design/params.json` lists them.

  These are names only.
- Multitone's Lamps tab installs `.lamp` files and needs nothing new.

## 9. The checks (relevant steps only; no full gate: the 2.1 batch's one full gate comes after)

- **New SHARC step `smplamp`:** every engine and mode on main 75bbb87e's built-in smp (the reference) against the cut build
  with the unit LIVE, block for block, every word of every slot's buffer (both sides) and of the voice state. The cut
  build runs at two pool places: `loader.preloaded` and a moved place, like `loader-moved`. The cases:
  - all 7 types, mono and stereo, int16 and float32 slots;
  - the four PLAY modes with loop/no loop, retrigger (the two passes), TUNE/LFO;
  - WERP's segments, SLICE/GRID's slices and OCT, REPITCH/STRETCH BARS, STRETCH's three ALGOs;
  - FLEX on a take;
  - the frame guard's struck/stop path, and out_guard's NaN path on both sides.
- **New case `smplamp-absent`:** no unit. Sample tracks silent, voices off, guard words as main. The recorder, the link,
  pvmix, levels and tdm_tx are word for word main's.
- The existing steps the change touches:
  - stockout, sharc:smp, sharc:smpcost (the cost before/after), f2play and f2pairs (stereo samples through FILTER 2);
  - loader-pick, loader-moved, loader-areas, loader-abi (the unit through the loader), loader-rests, louisr;
  - the ColdFire's stereo, link16, lmiss, mgsel, msel, keepsamp, flexcore;
  - abi (the 1.1 entry with the new imports; every release lamp complete), abi-old (the 2.0.0 lamps on the cut build,
    FILTER 2 and TAPE among them).
- **The brick-risk steps:** boot and power-on change (the loader's alias, the library grows by one lamp, block sizes
  change, lamps.c reads a new description). So: preflight … overbridge, rammap, boot, bootpoison, machines, engine, fuzz,
  and the brick-risk feature steps, on the build's own snapshot, with `dt2.lamp` installed in the emulated library and once
  without it.
- `scripts/reloc_proof.py` on u_dt2: assembled again at another place, it equals the ColdFire's resolved code byte for byte.
- The coupled FLEX steps (flex, flexplay, flexlag, flexlag0, mute, flexrestart: 2-4 h each [D gate_times]) run in the 2.1
  batch's full gate, with the lamp installed in their image. They do not run per feature.

## 10. Risks

- **Brick risk (power-on):** lamps.c and lou.c (the alias), ldr2's x_inuse (+~36 B, 304 B free) and the new pool blocks all
  run at every boot. Mitigations: bounds-checked tables, the hostile loader steps, and the brick-risk steps above. STOP at
  power-on (stock 1.12) stays the way out. Stage 1 (flash) is untouched: this is a guest change.
- **A left-out import** (section 3's gap): an engine reference to an unlisted place would write wrong words at every
  power-on. Guard: the widened `address_like` check, reloc_proof, and `smplamp` at a moved place.
- **POOL FULL silences a sample track** in a full project (section 5; decision 2).
- **Fold and placement:** splitting the fold pass or a changed span order can change instruction counts (not outputs).
  `smpcost` shows it.
- **The I-cache:** a cost change, either way, not visible in the runner. Measured on the DN2.
- **Shared files** with sessions working in parallel (section 12).

## 11. Steps and ETA (one agent, wall clock [E]; the gate step times are gate_times.json's [D])

| # | step | check | [E] |
|---|---|---|---|
| 1 | imports: widen `address_like`, CONSTANTS for the 13, FILTER 2's and TAPE's imports; the new blocks, `wr_sm_vend`, site `smp` (`abi_entry.py 1.1`) | test_imports, test_abipack, abi on sandbox | 4-5 h |
| 2 | generator: `program_spans` → base span + `u_dt2` (stub, `SMP_GTAB`, range test, out_guard's right pieces home); smpst/smpsr spans gone; areas | host tests; `reloc_proof`; smp objects assembled on sandbox | 8-12 h |
| 3 | layout: `SMP_L2_SPAN`, JSEND/P-I curve moved, blocks A/B/C grown, `STEREO_ROOM` 0 | test_waverider_dsp, rammap, dsp-identity | 3-4 h |
| 4 | loader + ColdFire: the alias (lou.c, ldserve, lou.py model), syn_ready, lmiss, `pack-dt2`, `RELEASE_LAMPS`, the app's names | test_lamp*, link16 lamps, louisr, lmiss, mgsel | 8-12 h |
| 5 | `smplamp` + `smplamp-absent` written | the steps on sandbox (~1 h of runs, parallel) | 5-7 h |
| 6 | relevant steps (section 9) on sandbox in parallel: the longest are loader-areas 43 min, loader-moved 32, stockout 29, fuzz 19, sharc:smp 16 | all pass | 2-3 h |
| | **total** | | **30-43 h ≈ 2.5-3.5 days** |

Then it merges to main, and the 2.1 batch's one full gate runs with it. A DN2 round by the User:
1. install `dt2.lamp`: all seven machines play as on main;
2. remove the lamp: "?" and silent, recorder and preview still work;
3. an old project;
4. the CPU row before/after.

Section 11 of plugins.md estimated 1.5-3 days, without the ABI, loader alias and app parts.

## 12. Coordination (files shared)

- **The stereo session (owns smpst/STRETCH algorithms).** Shared:
  - `src/dnfw/sampler/program.py` (`program_spans`, `voice`, `out_guard`);
  - `stereo.py` (SPAN, ROOM, `code_at`, `l2_span`, `sides`);
  - `stretch.py` (SPAN, AT, ROOM, `code_sw`, JOB/SUMS/TEMPLATE, `homes`);
  - `pair.py` (`out_of_line`);
  - `scripts/gen_smp_asm.py`, and `src/dnfw/waverider/dsp.py` (`STEREO_ROOM`, `SMP_L2_SPAN`, `POOL_C`).

  This work changes where their code goes, not what it computes. Proposed: step 2 starts after their open STRETCH work
  merges, and their later algorithm changes land in the unit unchanged.
- **claude/load21b (ColdFire sample loading: link.c, lib.c, slice.c):** no shared file. This work touches lamps.c, lou.c
  and mgenie.c only; lib.c's `LIB_LAMPS_MAX` 32 holds 10 lamps.
- **The app session:** the three app files of section 8, names only.

## 13. Decisions for the User

1. **Go for stage 2 as designed:** one lamp `dt2`, one unit for the seven types, the type alias, the foundation kept in
   the base (recommended)?
2. **POOL FULL and sample tracks:** (a) as every genie: refused, POOL FULL, the track silent (recommended: simplest, the
   pool gains 25 KB when no sample track plays); or (b) a home kept for `dt2` (no pool gain, a sample track always plays)?
3. **The range test that pays for the 3 jumps** (bit exact, ~13 instructions less per non-sample slot): take it
   (recommended)?
4. **The lamp's shown name** (12 characters), for example "DT2 SAMPLE" or "DN2MK2 SMP".
5. **The installer:** `dt2` ticked like every lamp, with a warning line when it is unticked (recommended)?

## 14. As built (stage 2, 2026-12-25) [M unless marked]

What differs from the plan above:
- **The seam is the site itself, not a table.** smp.asm's voice is one 48-bit `JUMP` (`wr_sm_dt2_site`, sites kind `smp`).
  As built it jumps to the next instruction, the stub (`wr_sm_dt2_none`: the slot's 32 samples zeroed, `V.on` 0), which
  falls through to `wr_sm_dt2_back` (out_guard). The unit's one patch turns the site into a `JUMP` to its entry. So a
  sounding voice pays **2 jumps**, not 3.
- **The range test** (section 6, decision 3) is in the slot loop: `COMP` with 8 and 14, then 17 alone
  (`program._type_run`). Non-sample slots take at most 10 instructions, not 22. It changes control flow only.
- **STRETCH's job words and the right decimators stay in the base,** as imports (`stjob`, `smpdec`), not unit areas: the
  base's `new_block` clears STRETCH's job each block, and pair.py's right decimators are one fixed offset from the left
  ones. The base keeps 576 + 768 B; the unit has no area.
- **The layout:**
  - block A runs on over STRETCH's old code room, up to its job words: 0x20099500..0x200A1500, 32,768 B (was 27,904);
  - `STEREO_ROOM` is the decimators' 768 B alone;
  - smp.asm's span is 0x3400 (was 0x6600) at 0x200B9000. The P-I curve (0x200B8800) and jsend.asm (0x200B8300) move up
    with it by 0x3200, so block C is 0x200AE400..0x200B8300, 40,704 B (was 27,904).
  - Pool blocks in all: 247,552 B (A 32,768, B 112,640, C 40,704, D 61,440).
  - Block B gains nothing: smpst's old room is now the decimators' (768 B).
- **ldr2 (loader GROW) is 0x1200** (the main session's OK, 2026-12-25). ldr2 is 3,814 of 4,608 B with its 232 B of
  ranges and its 80 B tail. That leaves **482 B of shared spare**. The type alias in x_inuse took 22 B.
- **The type alias** comes from one table, `dt2lamp.alias()`, which is `sampler.machines.TYPES` minus 8. It is used in:
  - `lou.ALIAS` / `ALIAS_KEY`, which lou.c `t_key` uses in want_all for the tracks, the sound locks and the preview;
  - `ldserve._alias` (x_inuse: a slot's type, then the compare);
  - `lou.in_use`, the model;
  - `msel._syn_lamp_c` (`mg_syn_key`, which syn_ready uses).
- **Without the lamp:** the seven types leave MACHINE SEL and their tracks are silent. A track box keeps its name: the
  sample types have no place in the page tables, so the box does not show "?" as the wishes engines' do.
  - The lmiss dialog does not list them, as it does not list the wishes engines (mg_dead covers removed types only).
  - The genie's own name, which POOL FULL says, is "SMP+" (short "SMP"). Its icon is ONESHOT's.
- **The lamp:** `tools/dn2lamps.py pack-dt2`, `RELEASE_LAMPS` third (after wishes and dn2mk2). Its info carries the AGPL
  notice and a `warn` line. The builder page shows the `warn` line under the lamp while it is unticked.
  - The app needed no change: its machine list comes from what the DN2 reports.
- **The runner's `smplamp` part** (gate_sharc GROUPS): two runs that together hold all seven types, PERC and FM Tone.
  - **In:** bit exact to the model; the sample tracks sound.
  - **Out:** the same image with DT2's patches left out (`loader.preloaded(unpatched=)`). The sample buffers are exact
    zeros, and PERC and FM Tone are bit identical to the lamp-in run.
