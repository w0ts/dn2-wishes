# Load on use: the DSP's L2 pool holds only the genies in use (2.0 M2, 2026-12-14)

The User's decisions (2026-12-14), as built:

- The DSP's L2 pool holds ONLY the genies the project's tracks, inserts and FX use. A genie is copied in when a track gets
  it (a pick, a kit / sound / project / pattern LOAD, an insert or FX swap pick) and removed when no slot uses it.
- No genie ever runs from DDR. DDR is the STORE: every installed lamp's units are sent at power-on (the library, format 3:
  each record whole, its relocations kept, its header on 32 B). MDMA1 copies DDR -> L2.
- Pool full = REFUSE: the track stays silent (an insert not LIVE, or refused, passes DRY) and POOL FULL shows in our
  message box (csrc/livectl/msg.c `lc_msg_local`), once while it stays refused; the box goes as soon as nothing it names
  is refused any more, and the machine's page says NOT LOADED for as long as it is (2026-12-19).
- A playing genie is never evicted: wr_ld refuses the UNLOAD (W_INUSE) and the ColdFire asks again later.
- **Silent voices let go (finding D, the User, 2026-12-14).** A machine genie is in use only while a voice SOUNDS it, not
  because a silent voice's word still names it. POOL FULL shows once per refusal; a refused request is retried when room
  could have been made (a slot freed), not every tick (section 5, D).
- The 59 KB below the gate's L2 floor is not used.

## 1. Who does what

| side | file | does |
|---|---|---|
| ColdFire | `csrc/sampler/lou.c` | in the UI pass (`lou_poll`, page.c wr_poll; never in the audio interrupt: section 5, E), every 8 periods: what the 16 tracks want (machine type -> machine genie, `ins_sel`, `fxs_pick` -> insert genies), the plan (UNLOADs of what no track wants, then LOADs first-fit in track order), one request page at `LOU_REQ_OFF` (link.c's `lou` packet kind); reads wr_ld's page 1 (`lou_in`: LIVE is the truth); POOL FULL from the UI pass (`lou_poll`, page.c) |
| reference | `src/dnfw/waverider/lou.py` | the request's words, the plan (`plan`), the blocks, the slots' DDR words |
| DSP | `wr_ld` (`ldr.asm`) + `ldr2` (`ldserve.py`, in the pool's first 2 KB) | ST 5 = serving: one op per block (check, MDMA1 copy, verify, relocations, patches, cache steps), page 1 every 4th block |
| lamps | `csrc/sampler/lamps.c`, `src/dnfw/waverider/lamp.py` | format 3: each unit record kept whole in the store, its header on 32 B; `smp_lamps_umach` / `smp_lamps_ucode` (the unit table lou.c plans from) |

Room: wr_ld 3,390 of 3,584 B; ldr2 1,912 of 2,048 B (finding D's fix: +18 B), **taken from the pool's block A** (the GO's item 3: at most 2 KB).
The pool: block A 0x20098B00..0x2009B400 (10,496 B), block B 0x200E7500..0x200E9000 (6,912 B).

**2026-12-19, the pool's last place:** the room of stock's WAVETONE and SWARMER tables (296,960 B of L2, 0x2002F100..0x20077900), lent only when
a lamp fits nowhere else. Meanwhile the two machines read a copy in DDR. The tables are the loader's slot 31 (`lou.TAB_SLOT`), so lamps have
slots 0..30. The planner's part: `csrc/sampler/lou_tab.h`; the DSP's: `ldtables.py`; the design, the User's decision and the DN2's numbers:
dsp-room-2026-12-17.md section 11.

## 2. Checks (relevant steps only; no full gate)

- `scripts/sharc_loader_step.py` (the gate's `loader-*` steps, one a case): wr_ld on the SHARC runner with MDMA1 modelled at wr_ld's own
  MDMA instructions (the runner keeps no MMR words): empty, pick, moved, stale, copy, switch, insuse, rests, hostile, patch,
  badsum, badhdr, bootbad.
- `scripts/emu_lou.py` (the gate's `link16` `lou` scenario): lou.c on the ColdFire emulator against `lou.plan`: serve,
  pick, kit LOAD switching genies, pool full + POOL FULL once (not under a dialog), unload on a track's change, no
  eviction of a playing genie (W_INUSE: kept KEEP periods, asked again), silent (finding D), a request resent after RESEND periods.
- `scripts/emu_lou.py` `isr_checks` (the gate's `louisr`, section 5, E): the audio interrupt's worst period with load on
  use within `LOU_ISR_MAX` (300) emulator instructions of the same scene without it (smp_lamps_units 0), with 0, 1, 2, 3
  genies LIVE, a refused one (POOL FULL) and changes in flight; the plans still made.
- `test/test_lou.py`, `test/test_lamp.py` (format 3).

## 3. The DN2 round (the main session runs it; Claude agents never touch the DN2)

Build: `DN2wishes_v<VERSION>_<MM-DD>_LOU_<sha8>_TEST.syx` in `worktrees/dsp-ondemand-out/` with its lamps. A Multitone guest:
installed into a test slot (20 and up), never flashed. Gate as a guest (rule 2, Multitone guests) plus the steps above.

Lamps (built for THIS build's base: `tools/dn2lamps.py pack-*` on the same tree; a lamp for another build is refused):

| file | holds |
|---|---|
| `trxsd.lamp` | TRX-SD, the machine genie on type 58 (id "md") |
| `fx2.lamp` | RECT and FLNG, the insert genies (id "wishes") |
| `poolfill.lamp` | TEST ONLY, never published, deleted after the round: FILT's unit grown to 9,464 B (id "poolfill"). It fits block A alone, never beside TRX-SD there, and never block B |

Every read: `scratch/remoteui/venv/bin/python tools/dn2lou.py state` (ST, LIVE, REFUSED, WHY, every slot with its unit and
L2 place, the pool in use, the loader's cycles, the frame guard's words, the guard), then `tools/dn2lamps.py status` (each
lamp, and under it each genie from LAMPS STATUS op 3, plugins.md 3.4: entry, kind, type, name, in / refused and why, its
pool state). REMOTE CONTROL ON. Neither tool needs the MD ROM (finding C, section 5); without it `state` prints the pool's
bytes in use without its room (block A 10,496 B + block B 6,912 B on this base).

The lamps' op 3 lines as they must read (finding A fixed: before, every genie read `?  type 0` with no name):

    entry  ..  MD TEST      ...: 1 of 1 genies in
          genie entry  0  machine type  58  TRX-SD       in; pool: not in the pool
    entry  ..  WISHES FX    ...: 2 of 2 genies in
          genie entry  0  insert  type  14  RECT         in; pool: not in the pool
          genie entry  2  insert  type  15  FLNG         in; pool: not in the pool
    entry  ..  POOLFILL     ...: 1 of 1 genies in
          genie entry  0  insert  type  16  FILT         in; pool: not in the pool

1. **Install.** The build into a free test slot (mt_cli). `python tools/dn2lamps.py install trxsd.lamp fx2.lamp
   poolfill.lamp` (this build's three, `_<sha8>` in their names), power off and on, boot the guest. `tools/dn2lamps.py
   status`: the three lamps IN, op 3's lines exactly as above (kind, type and name; a `?` or `type 0` line is finding A
   again: stop and report). `tools/dn2lou.py state`: ST 5 (SERVING), nothing LIVE, the pool 0 B in use.
2. **Pick.** A new project. Track 1: MACHINE SEL -> TRX-SD. Read: one slot LIVE, TRX-SD at 0x20098B00 (block A's
   start); op 3: TRX-SD's pool "LIVE". Play track 1: it sounds (A/B by recording against the built-in TRX-SD if in doubt).
3. **Insert and FX swap.** Track 2: INSERT 1 -> RECT; track 3: FX 1/3 swap A (BR) -> FLNG. Read: three slots LIVE. Play:
   both sound as before (2.0 stage 3's checks).
4. **POOL FULL.** Track 5: INSERT 1 -> FILT (POOLFILL's genie). Expected on screen: **POOL FULL** in our message box, once.
   Read: FILT not LIVE (no slot for it), REFUSED 0 (the plan refused it, the DSP was never asked); op 3: FILT's pool
   "POOL FULL", the other three "LIVE"; track 5 plays DRY. Open and close a menu: POOL FULL does not come back while FILT
   stays wanted.
5. **Unload on a track's change (finding D, section 5).** First, with only track 1 on TRX-SD and FILT waiting on track 5
   (RECT and FLNG off): play a few notes on track 1, stop, then MACHINE SEL -> FM TONE. Expected: within ~1 s of the last
   note's sound dying away (no new note needed) `state`: TRX-SD's slot gone, INUSE 0, then FILT LIVE at 0x20098B00,
   REFUSED 0; `last request: DONE` grows by 2 (the UNLOAD, then FILT's LOAD), not by tens; POOL FULL is not shown again
   (the box from step 4 closes after its 2 s and stays closed). Hold a long note on track 1 first and change the machine
   while it sounds: the slot stays (INUSE 0x1) until the note's sound ends, DONE grows by at most ~5 in the first second
   and ~1 a second after, POOL FULL stays closed. Then TRX-SD back on track 1 (FILT off first): a note plays TRX-SD after
   its LOAD (LIVE again). Then the original step: track 1 -> a stock machine with RECT and FLNG in. Read: TRX-SD's slot
   gone; FILT still not LIVE (RECT and FLNG hold block A's middle: 7,424 B after them, 2,048 B before). Then track 2 INSERT 1 -> OFF and track
   3's swap A -> stock. Read: RECT and FLNG gone, FILT LIVE at 0x20098B00 (POOLFILL alone fits block A); track 5's insert
   sounds FILT.
6. **An insert taken off while its track sounds (rewritten after the round of 2026-12-14, finding B, section 5).** By
   design the UNLOAD follows at once: the insert record is the only thing that runs an insert genie, and wr_ld restores
   every dispatch word before the slot is FREE, so no DSP path can reach the unit's code after its UNLOAD. W_INUSE is
   NOT expected here (it only answers an UNLOAD that arrives before the record's change: the SHARC runner's `insuse` and
   `switch` cases test it). What this step checks is what could still reach the code:
   a. Track 2: INSERT 1 -> RECT (read: LIVE). Hold a long note on track 2 (MIDI ch 2), set INSERT 1 to OFF while it
      sounds. Expected: within ~1.5 s RECT's slot gone, INUSE 0; the held note goes on, DRY (no RECT colour), no click,
      no dropout on track 2 or any other track (record the main out); `state`'s guard line: wipes 0.
   b. The race: with the note still held, INSERT 1 RECT -> OFF -> RECT -> OFF ... as fast as the encoder goes, 10 times,
      ending on RECT. Expected: no click, no freeze, no wipe; after 2 s RECT LIVE in one slot (448 B), the note coloured
      by RECT again. WHY may name W_INUSE now and then (an UNLOAD that beat
      the record's change): fine, as long as the end state is right. Then the same ending on OFF: RECT gone.
   c. The same with FLNG on track 3's swap A (the swaps' records are in the same table): hold a note on track 3, swap A
      -> stock while it sounds; FLNG's slot gone, the note goes on dry, no click.
   Then track 5's INSERT 1 -> OFF (FILT gone, the pool empty).
7. **Kit LOAD switching genies (two saved kits; ~3 min with the remote panel).** Saving a kit goes through keys the
   remote keys refuse unless armed destructive (the FUNC chords and the menus that save): run the panel (dn2ui) with
   `--allow-destructive` for the two saves only, in the scratch project, and disarm right after. Make kit **LOU A**: track 1 TRX-SD, track 2 INSERT 1 RECT, track 3 swap A FLNG,
   every other track as the new project has it; SAVE KIT to a free kit slot named LOU A. Make kit **LOU B**: from LOU A,
   track 1 a stock machine, track 2 INSERT 1 OFF, track 3 swap A stock; SAVE KIT as LOU B. Then LOAD LOU A, LOU B, five
   times each (the KIT menu's LOAD). Read after each: exactly the genies the loaded kit uses are LIVE (A: three slots,
   2,048 + 448 + 512 B on their 0x100 places; B: none), REFUSED 0, the pool's bytes add up; op 3's pool column the same.
8. **The heavy-kit copy check (the guard's room, section 3.1).** The frame-guard test project (16 tracks, inserts, FX:
   the heaviest at hand). Make its two kits the same way as step 7 (~3 min): **HEAVY A** = the heavy kit with tracks 1-3
   on TRX-SD / RECT / FLNG as in LOU A; **HEAVY B** = the same with those three back to stock. PLAY. `tools/dn2lou.py
   watch 180` while loading HEAVY A and HEAVY B in turn, at least 20 loads, each while 8 tracks hold notes. Before the
   first load and after the last: `state` (all its lines), and the system meter's bottom line. Report LMAX, LLAST,
   SP_IDLE, SP_BUSY, SP_COLD, NCOLD, the frame guard line (LIMIT, PERIOD, TAIL, SKIPS) and the guard line (voices left
   out, wipes). The maxima hold since power-on: power the DN2 off and on before this step, so its numbers are this
   step's alone.
9. **Clean up.** `tools/dn2lamps.py status`, then `delete` POOLFILL's entry (test only), power off and on: FILT is
   refused nowhere, the rest as before. Delete the kits LOU A, LOU B (and HEAVY A / B if they went into a project that
   is kept). Boot back to the build the User had.

Report: every `state` print of steps 1-8, what was heard / seen at steps 2-7 (POOL FULL's box: text, place, how long),
and step 8's numbers.

### 3.1 The guard's room against the loader: what the 2026-12-14 numbers say (proposal for the User)

**What was measured (the round of 2026-12-14, step 8 as 24 TRX-SD machine swaps while 8 tracks held 4 notes each, no
saved kits):** LMAX 12,690 -> 14,096, LLAST 626; SP_IDLE 126,026 -> 388,918; SP_BUSY 113,475 -> 237,087; SP_COLD 104,709
-> 227,693; NCOLD 63; DSP load peak 64 %, voices wiped 0, none left out for time.

**Units, and which LIMIT.** All six are EMUCLK cycles of the DSP core (the frame is 666,667): LMAX / LLAST wr_ld's own
cycles in a block with work; SP_* the most cycles from MARK0 to OURS_END (our voices' end) in a block of that kind, since
power-on. The "LIMIT 320,000" step 8 named is **upstream's v0.69 guardrail** (`dnfw.sampler.guardrail.LIMIT`): a sum of
per-track voice *weights* (the runner's memory clock), checked at MACHINE SEL; it is **not in our build** (the guardrail
is left out, VOICE BUDGET prices the notes: guardrail-vs-voice-budget.md, ship_gate.py's note). It is not a MARK0 span,
so SP_IDLE above it says nothing about it. What a span is held to in our build is the **frame guard's LIMIT**
(`dnfw.perc.guard.LIMIT`, DM 0x2DE000): the cycles after MARK0 by which our voices must be done, the frame less the
stock's tail as the DSP measures it (about 0.6 of the frame, ~400,000). SP_IDLE 388,918 under it, with no voice left
out, is the guard working as built: the heaviest idle blocks (note starts with 32 notes held) went close to it.

**Why the maxima do not isolate the loader.** SP_IDLE, SP_BUSY and SP_COLD are maxima over different blocks: tens of
thousands of idle blocks (every note start among them) against a few hundred busy blocks (~6 a copy x 24) and 63 cold
ones. The busy and cold maxima being lower only says no copy landed on the heaviest blocks. The cold block's own cost
(the caches refilled after the cache steps) is therefore not measured by these numbers. The one direct number is
wr_ld's own: **LMAX 14,096 cycles** (2.1 % of the frame), in a block with work, before the voices (it moves every voice
of that block 14,096 cycles later).

**Proposal (not set in code: the numbers do not settle it).**
1. Nothing to change at 320,000: that constant is not in this build. plugins.md 10.3's "LIMIT 320,000 -> ~310,000"
   assumed upstream's guardrail; drop it.
2. VOICE BUDGET (csrc/load/load.c) is what prices notes against the room: it takes the DSP's measured room
   (`smp_room_now`) and falls back on `LOAD_AVAIL` (dnfw.load: OURS 310,000 less FIXED). The loader's block is only seen
   by the measured room when a copy runs. Proposed: add the loader's worst block to the budget's fixed work only while
   load on use has a request in flight (lou.c knows: TAKEN != DONE), **15,000 cycles** (LMAX 14,096 rounded up, 2.3 %
   of the frame), and nothing when idle (a reserve held always would cost every kit ~5 % of LOAD_AVAIL for ~4 ms of
   copying per pick).
3. The cold block: measure it before deciding anything for it. Step 8 as rewritten (fresh power-on, saved kits, the
   frame guard's words) gives SKIPS and LIMIT beside SP_COLD; a cold block that matters shows as SKIPS rising during the
   loads with SP_COLD near LIMIT. If SKIPS stay 0 with SP_COLD under LIMIT less 60,000 (the guard's FLOOR), no reserve
   for it is needed.
The User decides 2 (and whether 3 needs a reserve) from step 8's numbers; until then the build changes no limit.

## 4. Next (only after the main session's go)

RELOC_MAX 64 -> 2,048 (relocations in rising order), LAMP_FILE_MAX 64 -> 128 KiB, checked units streamed to the store.

## 5. The round of 2026-12-14: findings and fixes

- **A. op 3 showed every genie as `?  type 0`, no name.** Cause: `tools/dn2lamps.py` packed every unit entry under genie
  word 0, while each description carries its own (0x100 + type for an insert, MACHINE_GENIE_ID + type for a machine).
  lamps.c (lampgen.c `lg_desc`) pairs a unit with the description of the SAME genie word, as plugins.md 3.4 says, so no
  unit found its description. The emulator's link16 `lamps` scenario passed because its description lamps were packed
  the same way and it compared the C only with lamp.py, which pairs the same way (both said kind 0). Fix: `lamp.genie_entries`
  packs a unit under its description's word; dn2lamps packs every lamp through it and refuses a lamp whose description
  names no unit (`lamp.unpaired`); emu_lamps' description lamps are paired, and the scenario now also holds op 3 to the
  values themselves (RECT: insert 14 RECT; TRX-SD: machine 58 TRX-SD; FUZZ's refused description: insert 1).
  test_lamp.py: `test_op3_names_a_genie_only_under_its_descriptions_genie_word`, `test_the_round_lamps_name_every_genie`
  (each round lamp's op 3 kind, type and name). The DSP side never used the entry's genie word (the unit's own header
  word keys LOAD / UNLOAD), so only op 3 was wrong; the lamps must be packed again (they are, with the build).
- **B. An insert set to OFF under a held note unloaded at once, no W_INUSE.** Correct by design, from the code:
  1. An insert genie runs only from the insert pass's dispatch through its record's type (inserts.design TABLE, the 64
     records: INSERT 1 and the three FX 1/3 swaps of each track). A voice holds no pointer to an insert; the insert's
     state lives in the base's words. With the record at OFF nothing dispatches to the genie.
  2. The step out of a running insert (`inserts.program.smooth`, status 2) fades the dry by the difference the AUX word
     kept from the last block: it reads data, it never calls the genie's code.
  3. wr_ld's UNLOAD (ldserve `_unload`) checks the in-use keys, then puts every patched dispatch word back (the genie's
     type dispatches to `wr_in_gnone`, dry, as before its LOAD), runs the cache steps, and only then marks the slot
     RETIRED for one block and FREE. So even an UNLOAD that raced a record changing back to the genie would dispatch to
     the dry stub, never into the freed place. The place's bytes change only with a later LOAD's MDMA1 copy, after FREE.
  4. wr_ld runs once a block after MARK0 and before the voices and inserts, on the same core: no block is ever in flight
     inside the unit's code when it unpatches.
  W_INUSE therefore only shows when the UNLOAD reaches the DSP before the record's change (a lost or late insert packet),
  and for a machine genie while a voice slot's type (PERC's TYPES_OFF) is still the genie's: the SHARC runner's `insuse`
  and `switch` cases test both. Step 6 now tests what could still reach the code (the held note goes on dry with no
  click or wipe, a fast OFF / RECT race ends in the right state, the same through an FX swap).
- **C. tools/dn2lou.py needed the MD ROM.** Only `lou.blocks()` did (the pool's room: it imports dnfw.waverider.dsp for
  PERC's code size, which imports the Monomachine's and the Machinedrum's tables, checked against the ROM at import).
  Fix: dn2lou computes the room only when the ROM is present (`dnfw.md.rom.available()`) and says so otherwise; every
  other word it reads is an address constant. No build check changed (dsp.py and md.core keep their import-time checks).
  `test/test_dn2tools_norom.py` runs `dn2lou.py state` and `dn2lamps.py status` in a fresh interpreter with the ROM path
  pointing at nothing (a fake DSP peek and link) and fails if dnfw.md.core, dnfw.mnm.core or dnfw.waverider.dsp is
  imported. dn2lou also prints the frame guard's LIMIT, PERIOD, TAIL and SKIPS now (section 3.1).
- **The LIMIT (step 8):** section 3.1.
- **D. A silent voice held TRX-SD's slot; the waiting genie re-requested ~16 times a second; POOL FULL stayed up.**
  Seen (the main session, build 90d95867, the DN2): track 1 TRX-SD -> FM TONE; TRX-SD's slot stayed LIVE with INUSE 0x1.
  Four notes on track 1 did not free it, 16 did (then TRX-SD unloaded and FILT went LIVE at 0x20098B00, REFUSED 0, INUSE
  0). Meanwhile dn2lou's `last request: DONE` climbed 255 -> 4,270 in a few minutes (REFUSED 0x1..0x3) and POOL FULL stayed
  on screen. Frame guard SKIPS 0, no wipes.
  Causes, in the code as it was (90d95867):
  1. wr_ld's in-use check (`ldserve._x_inuse`, the machine branch) held a machine genie while any voice slot's type last
     block (PERC's TYPES_OFF, written by `perc.program.type_moved` from the frame's per-slot type) was the genie's. A
     voice keeps the type of its last note until its next note, so a voice that played TRX-SD and fell silent held it
     until the voice allocation gave it a new note (16 notes did, 4 did not).
  2. `csrc/sampler/lou.c` `plan`: after KEEP (75 periods) the refused UNLOAD was asked again, and the plan counted the
     slot's room as free in the same request, so FILT's LOAD went beside it (`gone` in `first_fit`); the DSP refused both
     (W_INUSE, then W_OVER: REFUSED 0x1..0x3). The next plan, inside KEEP, refused FILT for room again; lou_full had
     dropped FILT's bit in between, so `refused & ~lou_full` said POOL FULL again: every 75 + 8 periods (~18 a second at
     1,500 periods a second; ~16 measured).
  **The User's decision (2026-12-14): "silent voices let go".** In use only while a voice is sounding; when the last
  sounding voice of an unused genie stops, the slot can be freed and a waiting request served; POOL FULL once per
  refusal; no retry loop.
  **The fix.**
  1. DSP, `ldserve._x_inuse` (ldr2 1,894 -> 1,912 of its 2,048 B, measured; the tables' sum moved, so lamp ABI 0.9,
     base key 0x3eeb0b7e: every lamp packed again): a voice slot holds a machine genie only when
     its type is the genie's AND its rest count (PERC's RESTS_OFF, `mnm_ages`) is under MNM_REST_AT (2,048: 64 blocks after the note,
     43 ms). That count is what PERC itself uses to stop rendering a voice (`budget`/`md_rest`: a resting voice is skipped,
     `mskip`), set 0 by a note and counted up while the chain's post-AMP block is under MNM_QUIET_LEVEL (-96 dB), or held
     at rest for a stolen voice. So the check frees exactly the voices PERC no longer calls: no genie code can run for
     them. A later note on such a voice for the genie: the track is on the genie's type, so lou.c wants it and LOADs it
     through the normal request (until LIVE the type's lookup word is 4, silent: the stub, never the freed place). The
     insert branch is unchanged. Stock DSP code is not touched (wr_ld runs before PERC; x_inuse runs only on an UNLOAD).
  2. ColdFire, `lou.c`: a slot whose UNLOAD was refused is asked again after KEEP, then 2, 4, 8 ... KEEP, up to KEEP_MAX
     (1,500 periods, 1 s) while refused in a row (`s_wait`), back to KEEP once it is freed, loaded or wanted again; its
     room is given to no LOAD until the DSP says the slot is free, so the UNLOAD goes alone and the waiting genie is
     placed by the plan after the slot frees. POOL FULL: `lou_said`, the units it was said for that still wait (wanted,
     not held); a refusal of one of them says nothing; it is said again only after the unit stopped waiting and is refused
     anew. `lou_full` (op 3's POOL FULL) as before. References: `dnfw.waverider.lou` (`plan(retry=)`, `next_wait`,
     `Notices`, `in_use`).
  Checks: test/test_lou.py `SilentVoicesLetGoTest` (host, no ROM), test/test_ldserve_rests.py (the emitted check, ROM);
  the SHARC runner's loader `rests` case (the UNLOAD refused while the note sounds; the voice rests with the type still 58:
  done; the freed place never runs; a LOAD again and a note: LIVE and played); emu_lou's `silent` scenario in link16 (the
  UNLOAD alone after the first, at most 5 requests in 1 s, POOL FULL not said again, FILT placed once the slot frees,
  TRX-SD reloaded when track 1 takes it again).
  What a DN2 pass looks like: section 3, step 5 (below).
  **The filters and the sends (2026-12-18).** `_x_inuse` answered "not in use" for an A2 model, FILTER 2 and a send's FDN8,
  XDLY or JUNO, so such a unit could be unloaded while it sounded (the slot unfiltered, the reverb's tail cut). Now:
  - a model (key 0x400 + type) and FILTER 2 (0x480) are in use while a voice slot that plays them (a2f's TAG, or the slot's
    FILTER 2 TYPE) has a sample of 2^-16 (-96 dB) or more in its last block after AMP. A filter cannot use PERC's rest
    count: it also filters stock's machines, which have none. Reference: `dnfw.waverider.lou.filter_in_use`.
  - FDN8, XDLY and JUNO are also in use while their send runs them (each engine's own word: `ldserve.send_words`).
  - Cost: only in the one block that serves an UNLOAD of a filter: under 4,000 instructions (measured on the emitted lines,
    the worst case: 16 slots silent), 0.6 % of that frame. No other block pays anything.
  - ldr2 3,824 -> 3,778 B: `x_rel` and `x_drel` share one copy of the instruction field's two lanes (`x_fget`, `x_fput`), and
    `x_room` reads the area pools' table.
  - **RIFT's types and the wide machines' slots (later on 2026-12-18):** PERC counts no rests for them either, so they go by
    the same sample test (`lou.walk_in_use`; wide-types-adoption.md 15). One loop over the slots serves both kinds now:
    ldr2 3,810 B, 2 B under what its room allows.
  Checks: test/test_ldserve_inuse.py; the SHARC runner's loader cases `filtuse` and `wide`.

## 6. 2026-12-15: the per-block click (E) and the inserts on tracks 1 and 3 (F)

- **E. A stale-sample click on USB audio with 0 or 1 genie LIVE (2.0 builds 90d95867, f456b4b5).** Seen (the main
  session, the DN2, one held C4 on FM TONE, USB audio, `glitch.py`): 0 LIVE ~8 samples a hit, 1 LIVE ~4, 2 or 3 LIVE none;
  stock 1.12 and 1.1.0 (d550ce40) none.
  Measured in the recordings (this agent, y_none_1 / y_rect_1): the hits are in every other 128-sample block (every 256
  frames = every 8 periods of 32), at a fixed phase; each bad stretch is, sample for sample (difference 0.0), the signal
  64 frames LATER: the USB fill read its half of the SSI buffer after the next-but-one frame had been written into it.
  So the audio interrupt was late every 8th period, the more so the fewer genies were wanted.
  Measured on the emulator (`louisr`, build f456b4b5, the interrupt's instructions per period, 64 periods each way):
  the interrupt's own worst period 52,676; lou.c's plan, which ran inside it (link.c smp_tdm -> lou_period) every
  LOU_EVERY = 8 periods, added **+75,610 with no genie wanted, +54,709 with one, +35,731 with two, +30,665 with three**,
  +79,043 in a period where a change was planned (a 16-track scan per unit and per track: an unwanted unit scans all 16
  tracks, a wanted one stops at its track, so each wanted genie took ~20,000 off). Inferred (not measured on the DN2):
  ~20,000 instructions = ~4 frames (83 us) of lateness, the fill's slack at about 34,000 extra, which is why 2 LIVE
  (+35,731) was just clean and 0 LIVE (+75,610) lost 8 frames. Not the DSP: nothing in wr_ld, ldr2 or the pool runs on
  an 8-block cycle (page 1 is every 4th block), and the stale data is the SSI receive half the ColdFire reads.
  **Fix (67970ded):** lou.c plans, answers and resends in the UI pass (`lou_poll` -> `lou_period(smp_periods)`); the
  interrupt only sends the page (link.c `lou_take`; the page and `lou_req_n` stored before `lou_new`, the plan waits
  while `lou_new` or `lou_left` is set, an answer clears a resend not taken yet) and takes the answer (`lou_in`). The
  wanted units come from one pass over the tracks (`want_all`), so the plan itself is cheap in the UI pass too. Same
  plan, same requests (`lou` scenario, test_lou). Check: gate step `louisr` (section 2).
  What a DN2 pass looks like: `glitch.py` takes of the held C4 with 0, 1, 2 and 3 LIVE (and one while a genie is
  picked and dropped): **0 blocks hit of 375** in every take, residual RMS at stock's (~0.0013) and max under 0.02.
- **F. Tracks 1 and 3 read insert type 10 (DIST) after a restart (f456b4b5).** Not firmware: the remote script set
  them. Read from the remote UI log of 2026-12-15 07:42-07:43: on tracks 1 and 3 the script opened INSERT M.SEL's list
  popup (FX, FX, a turn of A: opens only), pressed DOWN 18 times and UP 14, then NO. The list popup moves the value live
  (popup.c `wpop_arrow` -> the list's move; any key closes it, NO included, without undo): 18 DOWN clamp at the last of
  the 17 listed entries, 14 UP leave entry 2 = DIST (type 10). The same arithmetic gives every deliberate pick of that
  run (track 7: 2 DOWN = DIST; track 13: 18 DOWN, 8 UP = GATR; track 14: 1 DOWN = CHOR). The working record (store.c,
  record 128) then held 10 for tracks 1 and 3, and the restart loaded it as built. The popup's live move is 1.1.0's
  too (popup.c, 2026-11-12 / 11-30), by design; store.c is unchanged since 1.1.0. Nothing changed in code.

