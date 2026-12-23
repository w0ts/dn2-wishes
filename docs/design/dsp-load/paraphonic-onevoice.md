# PARA as one bigger voice (2026-11-16)

The User, on v0.56.2b: "para still takes two voices for two notes?", then "i would rather take one bigger voice."
Today (docs/design/dsp-load/paraphonic.md, design B) every note of a PARA chord still takes a voice slot from stock's allocator; the
DSP only shares the filter and envelope. This is the design for a chord that holds **one** slot. Stage 1 only:
no build, nothing changed in the firmware. Claude wrote it; the User decides the questions at the end.

Tags: **[D]** read in stock 1.12's disassembly (objdump of section 3, base 0x40000400) this session; **[M]**
measured this session; **[E]** an estimate, not measured; **[I]** inferred, to check in stage 2.

## 1. What stock 1.12 does today

### Where a note-on picks its slot

- The audio ISR handles each note event of the tick. A note-on calls the allocator at **0x400269e6**
  (`jsr 0x4002a6a2`) with nine arguments: track, note, the event's type (1 note-on), 15, &unison-count, and four
  track fields [D]. Our VOICE BUDGET already wraps this exact call (`csrc/load/hooks.S` `load_alloc_hook`).
- The allocator returns **d1 = the slots given** (one, or several with UNISON) and **d0 = the track's older voices
  on the same note** (REUSE / retrigger), which the ISR releases with stock's one-slot note-off 0x4002b06e
  (0x40026c4a..0x40026c9e) [D].
- The allocator's state [D, names from csrc/load/load.c]: per slot a 20-byte record at 0x40288304 (+1 owner track,
  +8 start stamp, +12 release stamp), the held slots 0x4059dd1c, the tick 0x4059db04, the voices a note gets per
  track (UNISON) 0x4059da00, the live masks (shared pool 0x4059d96c, each track's reserved slots 0x4059d970 =
  VOICES, 0x4059d9b0 "track has a reservation"), copied from staging once a tick (0x4002a414), and per (track, note)
  the slots playing it, 0x40288444 + 1036 t + 4 n [D].

### How the frame tells the DSP which slot plays which note

For each slot k in d1 the ISR (0x40026a00..0x40026c46) writes [D]:

| what | where |
|---|---|
| slot -> track | 0x80005308[k] (the frame sends it as the DSP's routing word, docs/research/sharc/link-research.md) |
| KEY (note << 16, transposed) | 0x8000dda0[k] |
| velocity | 0x8000dd40[k] (word) |
| UNISON detune of this copy | 0x4058f894[k] (table 0x401d5f80 x copy index) |
| gate length (LEN) | 0x80005220[k] (= 0x80003af0 + 4 (1484 + k)); filter gate 0x80005260[k] with FLT.T |
| the sound's values | copied into slot k's parameter block (0x400db0a8 / 0x400db1b6) |
| note-on bit | ISR local fp-172 bit k -> frame +34 |

At the frame's end the masks become frame +34 (note on), +36 (note off), +38 / +40 (filter envelope)
(docs/research/coldfire/mute-research.md). The DSP sees slots, never notes: a note that has no slot cannot reach it.

### How VOICES, VOICE STEAL, REUSE and UNISON act

- **VOICES**: a track with reserved voices allocates from its own mask 0x4059d970[t], else from the shared pool [D].
- **VOICE STEAL**: with no free slot in the mask, the allocator takes a sounding one by its STEAL mode (CYCLE: the
  oldest start stamp; TRACK: the track's own) [I, from load.c and emu_load_budget scenario 4].
- **REUSE / retrigger**: the same note already playing on the track comes back in d0 and is released [D].
- **UNISON**: the allocator gives the note several slots (count at fp-72); the ISR gives each its detune [D].

### How a note ends

- A live key-up: the ISR calls the same allocator at **0x40026d86** with the event's type not 1; it looks up
  0x40288444[t][n], releases those slots and returns them in d1; the ISR sets their note-off bits [D].
- A sequenced trig: its slot's gate timer 0x80005220[k] counts down 14,400 a period (0x40025f18); at 0 the slot's
  note-off and 0x4002b06e [D].
- A third note-off route at 0x40026cee reads another (track, note) slot table, 0x405903a0 + 2 (128 t + n) [D];
  what fills it is not decoded yet [stage 2].
- **A muted track's note-on skips allocation altogether** (the ISR jumps to 0x40026e50: no slot, no note bit, no
  timer; docs/research/coldfire/mute-research.md) [D]. So "a note-on with no slot" is a state stock already makes every day.

## 2. The design: a joining note takes no slot

```
 ColdFire (audio ISR)                                     DSP (each block)
 --------------------                                     ----------------
 note-on, track t ──► load_alloc_hook (0x400269e6)
                        │
         PARA ON and t's chord held? ──no──► stock allocator ──► slot L ──► frame (+34, KEY, routing)
                        │ yes                                                │
                        ▼                                                    ▼
          no allocator call, d0 = d1 = 0                       slot L = the chord's LEADER:
          (stock state as a muted note)                         its own note from the frame (KEY,
                        │                                       glide, LFO, transpose, detune)
                        ▼                                                    │
          chord list of L (ColdFire RAM):                                    ▼
          up to 8 notes: note, held, LEN timer   ──► TDM link ──►  chord list of L (DSP): 8 offsets
                        ▲                          (link.c,          + held / fade bits
                        │                           slots 8..15)                 │
 key-up ──► 0x40026d86 hook: drop the note                                       ▼
 LEN timer at 0 (hold_final, each frame): drop it         leader renders each note's oscillators,
 last note gone ──► L's note-off (HOLD, as today)         noise, drive from its own per-note state,
                                                           sums them, one filter, knee, AMP envelope
                                                           ──► one voice buffer, one slot
```

- **The chord's first note** is allocated by stock as any note: it becomes the leader slot L.
- **A later note while the chord is held** (PARA ON, ANALOG 2 or JUNO): `load_alloc_hook` does not call the
  allocator and returns d0 = d1 = 0. The ISR then takes its "no slot" path (0x400269fa `beq 0x40026c4a`, d2 = 0,
  next event) [D]. Our C adds the note to L's chord list with its gate length, computed as stock computes it
  (0x40026a48..0x40026a82: the event's LEN byte or the sound's, through table 0x401d8ce4 or 0x40288044) [D; the
  hook must be given a2, the event, which is live at the call].
- **Pitch**: each note's pitch on the DSP is the leader's own pitch plus (its note - the leader's note) semitones.
  So stock's pitch path (transpose, LFO, pitch modulation, UNISON detune, glide of the leader) moves the whole chord.
- **Velocity**: the chord plays at its leader's (as today).
- **The DSP** gets each leader's list (8 notes as semitone offsets, a held bit each) over the ColdFire-to-DSP TDM
  link (link.c: slots 8..15, which stock never fills). Not the frame: writing unused-looking frame words broke stock
  voices once (v0.14..v0.19, link.c).
- **The leader renders every note**: for each listed note, its oscillators, noise and drive from that note's own
  state, summed at full level ("Louder with more notes", as today), then the chord's filter, knee and AMP envelope.
  No members, no member streams, no add pass. The note states live in a pool (8 chords x 8 notes, about 32 words a
  note for ANALOG 2: 8 KB) [E: claim to be placed in the L1/L2 table, docs/design/dsp-load/dsp-room.md].

### Note-off per note, drop the oldest, a full chord

- A key-up of a joined note: a new hook on the second allocator call, **0x40026d86** (the same wrapper shape as
  `load_alloc_hook`), drops the note from its chord before stock looks it up; stock then finds no slot for it and
  returns nothing [D: 0x4002a6c4..0x4002a6e0, an empty entry branches to 0x4002afbc; its return value to check].
- A sequenced joined note: its own timer in the chord list, counted down 14,400 a period in HOLD's per-frame hook
  (`hold_final`), as stock's 0x40025f18 does for slots.
- The leader's own note ending: L keeps playing the chord (its note fades out, as today's drop of a leader's note);
  L's note-off is held back by HOLD (`para_final`, as today) until the list is empty. (As built 2026-11-16 every note whose
  hold had ended sounded on until the chord's last key-up; since 2026-12-18 it stops alone: section 16.)
- A 9th note: the list keeps the newest 8; the oldest fades over 6 halves (today's FADE) and its state slot is reused
  after the fade (so 9 states a chord).
- A note already in the chord, played again: that note restarts (no new entry).
- Kit / project load, stop-all (frame +36 = 0xffff): every chord list is cleared.

### UNISON and VOICE STEAL

- **VOICE STEAL**: the chord is one slot, so a steal takes the whole chord (its notes still held are dropped,
  silent until played again), as stock steals one voice.
- **UNISON**: stock gives the first note U slots, each with its detune. Choice for the User (question 2): each unison
  slot leads a copy of the whole chord (U x the cost), or PARA plays the chord on one slot only. (2026-11-16: one
  slot only; **2026-11-25: a copy of the chord on each unison slot**, section 12.)

## 3. DSP cost

Measured today, members as slots (`scripts/para_cost.py` on this branch, 2026-11-16, the farm; dsp_cost's method:
instructions + 4 L2 + 10 DDR; steady blocks, ANALOG 2 / JUNO at their defaults, without the 530 a slot the guard
and quiet test cost outside the voice) [M]:

| | ANALOG 2 | JUNO |
|---|---|---|
| a voice, PARA OFF | 6,288 | 7,120 |
| a member slot | 3,038 | 2,226 |
| the leader, 2 / 4 / 8 notes | 7,015 / 7,578 / 8,513 | 7,800 / 8,266 / 9,215 |
| the PARA pass a block, 8 notes | 1,549 | 1,549 |
| 8 notes, PARA OFF (8 slots) | 50,319 | 56,969 |
| 8 notes, PARA today (8 slots) | 29,778 + 1,549 | 24,793 + 1,549 |
| the same with 530 a slot | 35,567 | 30,582 |

One voice, estimated [E]: each joined note costs about what a member costs now (its oscillators, noise and drive),
less its slot's own work (stream positions, quiet test, 530 guard and quiet outside the voice), plus loading and
storing its state from the pool (~400 in L2):

| | ANALOG 2 | JUNO |
|---|---|---|
| a joined note | ~3,000..3,400 | ~2,200..2,600 |
| the chord, 8 notes, one slot | ~28,000..31,000 | ~23,000..26,000 |
| against today's 8 slots (with 530 a slot) | ~-10..-20 % | ~-15..-25 % |

So the gain is **slots, not DSP time**: about the same cycles in one slot instead of eight. Against the per-voice
budget: the frame guard expects a slot at max(1.5 x its last cost, 60,000); an 8-note ANALOG 2 leader's note block
is ~36,000 [E], so its expectation stays at the 60,000 floor, where today a chord reserves 8 x 60,000. The VOICE
BUDGET prices a joining note as the per-note add on the leader's slot (`para_join_cost`, regenerated table).

## 4. Stock instructions touched

| site | today | stage 2 |
|---|---|---|
| 0x400269e6 `jsr 0x4002a6a2` (note-on) | already ours (VOICE BUDGET's hook) | the hook also skips the call for a joining note (d0 = d1 = 0), passes a2 to the C |
| 0x40026d86 `jsr 0x4002a6a2` (note-off by note) | stock | **new hook**, the same 6-byte jsr replaced, same wrapper |
| HOLD's note-off hook (frame +36 / +40, `csrc/hold`) | ours | per-note LEN timers and the chord's final note-off |
| 0x40026cee route (table 0x405903a0) | stock | decode first; hook at 0x40026d02 (8 bytes, 2 instructions) only if it carries notes we must end |
| the allocator 0x4002a6a2..0x4002b300 | stock | **not touched** |

Nothing in the allocator itself changes, and nothing in the frame. The gate's rules: `coldfire` (ISA of the new
hook), `rammap` (only our own .data grows: the chord lists, ~16 x 8 x 4 B), `overbridge` (no frame word touched),
`stockout` (a stock machine's note never enters the PARA path: the hook returns at once, as VOICE BUDGET does).

## 5. Risks

1. **A missed note-off is a stuck chord.** A joined note has no slot, so only our code ends it. Every route must be
   covered: key-up (0x40026d86), LEN (our timer), the 0x40026cee route, stop-all, kit load, PARA turned OFF, the
   track's machine changed, the leader stolen. Each gets an emulator scenario (`scripts/emu_load_budget.py` style).
2. **The audio ISR.** Both hooks run in the interrupt. The note-on hook's stack today is 116 bytes below the call
   (stock's allocator 164); the join path adds a list insert. To measure as VOICE BUDGET did.
3. **One basket.** A refused leader silences the whole chord (today the members go first and the leader keeps
   playing). The guard's lower reservation (60,000 for the chord, not 8 x) makes a refusal rarer [E].
4. **The link.** The chord lists share the TDM link with sample loading; a joined note may start one period late
   [E]. To measure; the frame is not an option (above).
5. **Note states in DSP memory** (~8 KB for 8 chords): a claim in the L1/L2 table; a 9th concurrent chord plays its
   leader's note only [E].
6. **Brick risk**: low and the same kind as VOICE BUDGET's: one more stock jsr redirected in the ISR, the allocator
   untouched, and "a note with no slot" is the muted-track state stock already handles. The RAM guard and the
   brick-risk emulator steps of `ship_gate.py` run on it like any build.

## 6. What the User would see

- **VOICES / voice LEDs**: a PARA chord lights one voice and uses one of the track's VOICES; 16 chords fit where
  today 2 chords of 8 notes fill the machine.
- **VOICE STEAL**: steals whole chords (the oldest chord by CYCLE).
- **Sound**: as today (filter, envelope, drop the oldest at 8, louder with more notes); joined notes follow the
  leader's pitch modulation and transpose.
- **Glide**: today each note glides from its own previous note (stock's per slot). With one voice the leader glides;
  joined notes start at their pitch (question 3).

## 7. Stage 2, if the User says go

Claude does, in order, each step its own commit and gate step: the 0x40026cee route decoded; the ColdFire hooks and
chord lists with emulator scenarios for every note-off route (step 1 alone is a test build: no audible change, the
lists logged by telemetry); the DSP leader loop and pool in the model, bit-exact runner step against today's chord
sum; the budget table; then the full gate. Estimated several days of sessions. The User flashes only a cleared build.

## 8. Built (stage 2, 2026-11-16; the User: "yes, do it all")

The User's answers: UNISON is ignored on a PARA track (the chord stays on one slot; **replaced 2026-11-25**: each
unison voice carries a copy of the chord, section 12); the leader glides the chord, a
joined note starts at its pitch; "re-home": the chord's slot is never taken while the chord holds a note (Claude
built it so: hiding the slot from the allocator gives the same result as moving the notes, without re-creating
stock's per-slot note-on in our code; only when every candidate slot is a held chord does the oldest chord go).

**ColdFire** (`csrc/para/one.c`, `one.h`; hooks in `csrc/load/hooks.S`):
- `pv_pre` (in `load_alloc_hook`, the note-on's allocator call 0x400269e6): a note on a PARA track whose current
  chord holds a note joins it: no allocator call, d0 = d1 = 0 (the ISR's own "no slot" path, a muted note's state).
  Otherwise the held chords' slots are hidden from the live masks for this call (put back in `pv_post`) and a PARA
  track's UNISON count is one for the call.
- `pv_post`: the slot given starts a chord (place 0 the leader's own note); a slot taken from a held chord all the
  same ends that chord (counted, `pv_taken`).
- `pv_rel` (`pv_rel_hook`, the key-up's allocator call 0x40026d86, the one new stock site): a joined note's key-up.
- `pv_final` (HOLD's frame hook, replacing the slot chords' `para_final`): the joined notes' gate timers (stock's
  LEN for a slot, counted as 0x40025f18 counts a slot's), the no-key safety net (a key-held joined note ends when
  stock says no key is held on the track), stop-all, PARA off or the slot lost; the leader's note-off kept back
  while the chord holds a note, sent when none does.
- A chord: 10 places (the leader's own note and 9 joined; 8 sound, the oldest dropped past 8, one may fade).
- The rows (`pv_row`): 6 words a slot, sent by the TDM link (`csrc/sampler/link.c`, first after a command, twice)
  into the pool's DDR at `PV_TABLE` (`dnfw.sampler.machines`: the slice area's unused 32 KB), once the tables are
  READY.

**DSP** (`dnfw.engines.analog2.para`):
- `prepass` (each block, after `mnm_ages`): the first block after a load zeroes the rows (DDR keeps an earlier
  boot's); a slot's note-on waits for a new row (the old chord's row is not taken again); a PARA slot adopts its
  row's chord; each shadow whose place no longer sounds fades out over 6 halves and is freed; a sounding place without
  a shadow takes a free pool block (none free: left out, `LOST` counted); ROLE = LEADER while the slot owns a shadow
  or its own note fades.
- `renders` (PERC's `voice`, one `MDV.block` call site): a LEADER renders each shadow first (its block as a slot's
  words: the leader's knobs and type, the leader's pitch plus the place's offset, the leader's stream position; no
  output), then itself; the engine's `stage` (ANALOG 2, JUNO) skips the shared stage on a shadow and adds the
  shadows' halves on the leader (`add_places`). A shadow has no stereo side (ANALOG 2's WDTH stays the leader's).
- The frame guard and the budget see one voice a chord: the shadows render inside the leader's voice call.

Memory: L1 F1 `0x2E0E44..0x2E0F30` (59 words, the claim to `0x2E1000`); the pool 16 x 1 KB in L2 at `0x200EA000`
(the User's Q5: "16 KB pool in L2", from the User's 64 KB reserve above PERC); the rows in DDR (pool + `PV_TABLE`, 384 B).

**Cost, measured** (`scripts/para_onevoice_cost.py`, dsp_cost's method: instructions + 4 L2 + 10 DDR; the chord's one
slot a block, the pool in L2; without the 530 a slot the guard and quiet test cost outside the voice):

| | ANALOG 2 steady / note block | JUNO steady / note block |
|---|---|---|
| 1 note (PARA ON, alone) | 6,272 / 6,893 | 7,122 / 7,480 |
| 2 notes, one slot | 11,631 / 14,066 | 11,381 / 12,455 |
| 4 notes, one slot | 20,462 / 25,639 | 17,988 / 20,494 |
| 8 notes, one slot | 37,916 / 48,550 | 31,210 / 36,590 |
| 8 notes, PARA OFF (8 slots, para_cost) | 50,319 | 56,969 |
| 8 notes, the slot chords before (8 slots + 8 x 530) | 35,567 | 30,582 |

A joined note costs ~4,520 (ANALOG 2) / ~3,440 (JUNO) a block: a member's render plus its words in L2 (the Q5
estimate, ~1,220). The PARA pass: 13 instructions a block with nothing watched (424 before), ~1,200 with a PARA slot,
~2,100 with an 8-note chord, ~8,000 in a block where 7 notes join (their blocks zeroed). The frame guard expects a
slot at max(1.5 x its last cost, 60,000): an 8-note ANALOG 2 chord's note block (48,550) fits under its floor.

**Checked:**
- `scripts/emu_para_onevoice.py` (gate step `paravoice`, a brick-risk step): 16 of 16 on stock's own allocator:
  the first note and UNISON; a join leaves stock's allocator state byte for byte; nine notes; a joined key-up (stock's
  state as its own call leaves it); the leader's key-up kept back; the last key-up sends the chord's note-off; a
  sequenced joined note ends after stock's LEN for a slot (843,750 / 9,720 a period: 88 frames, as expected); the
  safety net; the chord's slot kept (stock alone takes it); every candidate a held chord; stop-all; PARA off; a
  non-PARA note byte for byte stock's; the row; the stack (164 B, stock's 164 B).
- `scripts/emu_load_budget.py` 20 of 20 (its install now carries lfo4's chunks: since lfo4 shipped, every
  scenario had crashed in the tick's memcpy, an exception in unmapped code).
- `test/test_a2_para.py` 22 of 22 (both engines): a chord on one slot bit for bit against the sum made from today's
  own pieces; PARA off and a chord of one as today; a dropped place fades and frees its block; the leader's own note
  dropped; a new note waits for a new chord; more places than the pool; the first block zeroes the rows.
- The SHARC runner, step `para` (`scripts/sharc_para_step.py`): see the session's numbers.

Not done / known:
- VOICE BUDGET: a joined note does not pass `load_pre` (it takes no slot); the leader's measured cost (the DSP's)
  carries it, a few blocks late; the frame guard stays the net. `para_join_cost`'s join branch is now reached only
  in a corner (a PARA note whose chord is not its track's current one).
- Velocity: the chord plays at its leader's. Glide: joined notes start at their pitch.
- The inserts' and the voice pairs' member rules (`para_off`, `no_chord`) are kept but never fire (no slot is a
  member).

## 9. The row rides in the voice's own frame (2026-11-17)

**What broke.** v0.57.1 on the unit (a8fbf921, scratch/unit-now/v571-checks.md): a PARA chord of 2..5 notes took one
voice slot, as designed, but only its lowest note sounded. The rows went over the TDM link (section 8), which brings
a row a period or more after the leader's note-on frame, and only once the sample tables are READY:
- the DSP's pass zeroed the slot's chord word when the leader's note-on found no chord in its row, and a slot with no
  chord word was never looked at again (`_chord_of`), so the row that came later was never read;
- on the coupled emulator the row never came at all: `smp_tables` was still 1 (the tables sending), and the link
  sends rows only at 2.
The runner and the model always had the row in place before the note-on, so they passed.

**The change** (the User: "shouldnt voice just one dsp voice if one exist already?"): the row travels with the voice.
- The ColdFire (`csrc/para/one.c` `pv_out`, called every frame from `sl_smooth` after the smoother, as the velocity
  is; since 2026-12-14 from the end of `mod_eval`, after the LFOs, the matrix's routes and the slides, so nothing writes
  those words after it: `scripts/emu_pararow.py`, gate step `pararow`) writes each ANALOG 2 or JUNO voice's row into its own frame words: halfword i in frame slot 50 + i (50..61).
  These are FM TONE's records (SYN group); none of our machines reads them (ours: 25..49 and the velocity's 62).
  Stock voices are not written (the v0.14..v0.19 lesson above: only our machine types' voices).
- The DSP's pass copies a looked-at slot's frame words into its row (`_row_from_frame`) and reads the row as before.
  A note-on and its chord now come in the same frame. Should a row ever come later, the slot keeps waiting for it
  (AWAIT kept while the row shows no chord).
- The link no longer carries rows (`csrc/sampler/link.c` back to its shape before PARA).

**Checks added.**
- Model: a row 1 and 3 blocks after the note-on still makes the chord; the frame slots are none of ours.
- Runner (`sharc_para_step.py`): every note's fundamental in the leader's render (Goertzel, 4 x PARA OFF's, a tenth
  of the leader's own), with the row on time and 3 blocks late (PVL).
- Gate step `parachord` (`scripts/emu_coupled_para.py`): a 3-note PARA chord on JUNO and on ANALOG 2 through both
  processors; one slot, the row, every note heard. On a8fbf921 it fails (no row).

## 10. Chords that never ended, members a frame long, key-ups that matched nothing (2026-11-18)

**On the unit** (v0.59.1, read-only telemetry and PEEK, `scratch/unit-now/para-cpu/`): after playing, all 16 `pv_ch`
on T1 read live with nothing held, and every frame `pv_final`, `pv_on`, stock's 0x4002a3a6 and `pv_row` ran for them:
about 10.5 % of the CPU at rest. `pv_nets` equalled `pv_joins` (57 of 57, later 65 of 65) and `pv_rels` stayed 0;
in a held 4-note chord only the leader's place read HELD.

**Causes, measured** (`scripts/emu_coupled_paralive.py` on main f9d570db, the ColdFire's own UI, ISR and allocator,
the KEYBOARD's trig keys):
- stock's 0x4002a3a6, which `pv_final` took for "a key is held on track t", tests the ARP's key list (0x4059d868 +
  4 t). 0x40029cd4 adds a key to it only when the sound's ARP is on (byte 351); with the ARP off it stays empty while
  keys are held (measured: 0; with byte 351 set, the list holds the keys while held). So the safety net ended every
  joined key-held note at the next frame; its key-up then found nothing held (`pv_rels` 0); the chord then held only
  its leader, and the leader's key-up sent the whole chord's note-off while the other keys were still down.
- `pv_final` cleared `pv_cur` when a chord's last note ended but never its `live`: only a new note on its slot ended it.
- `pv_dirty` was set everywhere and read nowhere since the rows left the TDM link (section 9).

Not reproduced: the unit's 4-note chord that gave 1 start + 2 joins (chord3). Every chord here, 3, 4, 6 and 8 keys
pressed 0, 1, 5 and 20 ms apart, gave 1 start and N - 1 joins; on the unit the fourth note-on never reached the
allocator's hook (starts + joins counted 3), so it was lost before PARA's code (not found).

**The fix** (`csrc/para/one.c`):
- a joined key-held note ends by its own key-up (`pv_rel`); the net runs only with the ARP on (its key-ups go to the
  ARP's list, 0x40029fa6, never to the allocator's key-up call), when that list is empty;
- a chord with nothing held, its note-off sent, RELEASES (`live` 2): its row stays as it is, so the DSP plays its
  notes through the release tail; it ends (`live` 0, its row zero, the DSP's shadows fade and free their pool blocks)
  once the DSP's reports (`smp_tlm_cost`, one a period) say its slot is quiet 48 times in a row (32 ms), each report
  fresh and made at least 8 periods after the release. Quiet: at most 8,000 cycles a block, the telemetry's own
  "sounding" line (link.c TLM_SOUNDING). On the unit an ANALOG 2 PARA slot at rest after its chord read 166..230
  (/ 16), a held 3-4 note chord 1,446..2,807 with single dips to ~309; a chord of two notes or more costs 11,631
  cycles and up until the DSP rests the voice, one note alone ~6,272 (under the line, but with no other note to keep).
  LOAD_TAIL (2,000 cycles) is under the unit's rest cost: it would never have ended a chord. No report (the telemetry
  stopped): the chord stays releasing, as main kept it. Stop-all, PARA off or the slot lost end it at once, as before;
- `pv_dirty` removed;
- the row (the User, 2026-11-18: the same work every frame): `pv_out` writes every ANALOG 2 / JUNO voice's row
  straight into its frame words, each place by masks without branches, bit for bit the row as before; `pv_final`
  reads a chord's sound once and calls stock's 0x4002a3a6 only with the ARP on.

**ColdFire instructions per audio frame** (the ISR's every instruction counted in the emulator, by function; the
chord table written before each frame so main and the fix see the same state):

| | main f9d570db: ISR / PARA's | the fix: ISR / PARA's |
|---|---|---|
| at rest after 17 chords played (16 slots' chords left live on main) | 44,612 / 9,597 | 38,191 / 3,331 |
| every track ANALOG 2, no chord | 39,712 / 4,697 | 38,295 / 3,321 |
| 4 chords of 4 notes held | 40,686 / 5,769 | 38,833 / 3,929 |
| 16 chords of 8 notes held (the worst case) | 45,332 / 10,329 | 41,378 / 6,329 |

On the unit, main's PARA functions at rest with 16 stale chords measured about 10.5 % of the CPU and about 5.1 % with
none live (after a power cycle); at the same rate per instruction (an estimate, not measured on the unit) the fix's
3,321..3,331 are about 3.6 % of the CPU, and the worst case's 6,329 about 6.9 % (main's 10,329: about 11.3 %).

**Checks**: gate step `paralive` (`scripts/emu_coupled_paralive.py`, ColdFire): 131 checks, 65 fail on main f9d570db (A held, B key-ups, C end, D). `paravoice`
check 8 now says the ARP rule (the ARP off: held over 30 frames; on: ends once its list is empty).

## 11. The DSP's pool leaked: chords without their members (2026-11-18, v0.59.2)

**On the unit** (v0.59.2 = section 10's fix, read-only, `scratch/unit-now/para-cpu/rec592a.jsonl`): chords sounded
fewer notes than the keys held. On the ColdFire every member joined and stayed HELD, every key-up matched, every chord
ended; but the chord slot's DSP cost (its telemetry) was the same for 1, 4 and 5 notes (~1,460 / 16), where the
coupled emulator, with a fresh pool, measures 449 for one note and 1,590 for five (all five pitches heard).

**Cause** (read in the DSP's program, proven in its model): a shadow's pool block is freed only when its fade reaches
the end, and the fade moved on only inside its leader's render (`add_places`). After its release the voice RESTS
(MNM_QUIET_BLOCKS of silence after the DN2 AMP: no render at all), so the shadows of a released chord stayed fading
with their blocks taken until that slot's next note. Stock's allocator hands the next chords other slots: after about
5 chords the 16 blocks were gone and later chords played their leader's note alone (LOST). Section 10 made it certain
(the row ends only once the DSP reports the slot quiet, after the rest); v0.59.1 leaked the same way (its chords never
ended).

**Fix** (`dnfw.engines.analog2.para` `_shadow_kept_one`, the per-block pass): a shadow that no longer plays and whose
leader rests is freed at once (the leader's sound has died away after its AMP: nothing of it can be heard); else it
fades as before. The pass reads the leader's rest count (`program.py` passes `RESTS_OFF` and the rest's count, since 2026-12-19
`MNM_REST_AT`: [rest-rule.md](rest-rule.md)). Cost: a
test and a branch per fading shadow per block in the pass, nothing in a voice's render.

**Check**: `test/test_a2_para.py::test_chord_after_chord_each_released_to_rest_renders_every_member` (both engines, the
gate's `unit` step): 24 chords of 3..6 notes on 8 slots in turn, each held, let go, its AMP closed, the voice left to
rest, its row ended: every member has its shadow, nothing LOST, the pool whole between chords. On main-next ce8e92c9
it fails: the pool is empty from the 5th chord and the chords on fresh slots get no member.

## 12. UNISON: a copy of the chord on each unison voice (2026-11-25)

**The User**, v0.71.1-vb1 on the DN2: chords and PARA work; "unison is not working when para is on (but works fine when
para is off)". Until now `pv_pre` set a PARA track's UNISON count to one for the allocator's call (section 8). The
User's decision: **each unison voice carries a copy of the whole PARA chord, with its own detune and SPREAD, as stock's
UNISON does for one note**; DSP cost = UNISON x the chord's, and the VOICE BUDGET prices it so. On the pool (below):
"para has a cost, unison multiplies the voices. we run what fits on cpu. and that's it."

**What stock does for UNISON** [D, stock 1.12's disassembly this session]: the VOICE SETUP's UNISON (kit voice setup,
5 bytes a track: +2 bit 7 clear = ON, its low bits V.AMNT, clamped 1..15 by 0x40029252; +3 SPREAD) is copied once a
tick into the allocator's per-note count, 0x4059da00[t] = V.AMNT + 1 when ON (0x4002a600..0x4002a612: 2..16 voices),
and SPREAD into 0x4059dad8[t] / 0x4028884c + 1036 t. The note-on gives each of the U slots a copy index's value,
0x4058f894[k] (0x40026ad2: from table 0x401d5f80 by U, times the copy); every frame 0x4002736c scales it by the track's
SPREAD (0x4002b16a) into the voice's pitch offset (0x8000dd60[k]) and its pan (+212 of its voice block). Both are per
voice slot: the DSP's note cell of the slot (NOTE_CELLS, which our engines read as "pitch") and stock's output stage
0x1c244d (each voice's mono buffer panned into its track's stereo block) carry them.

**The change** (`csrc/para/one.c`):
- `pv_pre` no longer touches the UNISON count: stock's allocator gives the first note its U slots as for any note.
- `pv_post`: each slot given starts its own chord, a COPY (`start`): place 0 the note, its row in its own frame words
  (`pv_out`), its own shadows on the DSP. `pv_cur[t]` is the first, `pv_grp[t]` all of them.
- A joining note joins every copy still held (`copies_held`: live, the track's, its slot still the track's, a note
  held); a key-up reaches every chord of the track (`pv_rel`, as before); each copy's gate timers, release, end, steal
  and "slot lost" are its own, as a slot's are. A copy whose slot is taken leaves the group (the others play on).
- **DSP**: nothing per copy changes: each copy is a PARA slot whose shadows render at its own slot's pitch plus the
  place's offset (so at its own detune) and sum into its own slot's buffer before its filter and AMP (so stock pans it
  with the copy's SPREAD).
- **VOICE BUDGET** (`csrc/load/load.c`, unchanged code): a PARA note that reaches `load_pre` asks PER_NOTE x a chord of
  one (U x (voice + LOAD_PARA_BASE)); each copy's slot is priced by its own chord (`para_notes`), so a chord sounding
  on U copies costs U x the chord.
- The VOICE key's LED stays magenta on a PARA track and the overview shows PAR (UNISON on or not).

**The shadow pool** (the User, 2026-11-25: "we run what fits on cpu"). Every chord's joined notes share the DSP's pool,
one 1 KB block a sounding joined note; U copies of an N-note chord hold U x (N - 1). It was 16 blocks
(0x200EA000): UNISON 4 fitted 5 notes. Now **32 blocks in two banks**: 16 at 0x200EA000 and 16 at 0x200F5000 (the
rest of the User's L2 reserve after the bus FDN8 diffusers; 0x200F9000..0x200FA000 stays free; 32 so FREE stays one
word; `dnfw.engines.analog2.para` `POOL2`, `block_at`, `dsp.PARA_POOL2_L2`). Estimate [E, from section 8's costs and the
voices' room the 2026-11-25 coupled sweep measured at idle, ~135,000]: with chords of 8 the CPU holds about 31 JUNO or
25 ANALOG 2 joined notes before the pool's 32. Where the CPU would hold more (a lighter kit), the pool counts in "fits",
as the CPU does: a join that needs more blocks than are free (`pool_room`, before the note joins) steals
- a releasing chord first (its release tail; the oldest release), then the oldest held chord of another note (its slot
  released as the VOICE BUDGET releases a voice: stock's one-slot note-off), never a copy of the joining chord;
- and when only the joining chord's copies hold blocks, each copy drops its oldest joined note (PARA's "drop the
  oldest"), so every copy still sounds the same notes.
A copy is never left without a note it holds. A block freed so is free once its shadow's fade ends (~2 ms) or at once
when its leader rests; the new note's shadow takes it as it frees, so at the pool's limit a joined note may start up to
about that much later in some copies [E: from FADE_HALVES, not measured]. Cost: counting the pool is a loop over the
live chords' places at each joining note (in the audio ISR, only when a note joins).

**What the 32 blocks cost** [M, the model, `scripts/gen_load_table.py` / `para_cost.py`, regenerated into
`src/dnfw/load/table.json`]: a leader looks at every block of the pool each block (its shadows' renders, `add_places`
each half, the pass), so a chord of 2 notes or more costs ~2,120 cycles a block more than with 16 blocks, whatever its
size: ANALOG 2 ADD[2] 8,103 -> 10,221, ADD[8] 48,642 -> 50,760; JUNO ADD[2] 6,262 -> 8,380, ADD[8] 34,800 -> 36,918
(a chord of one note, BASE, unchanged). Not skipped when the second bank is empty (the worst frame, every block used,
needs the loop anyway: no idle skips). The DSP upload: 1,048,542 of 1,048,575 bytes (main with FILTER 2: 1,048,466);
the pass now clears the 32 blocks' META words in a loop, not 32 stores.

**Checks** (2026-11-25):
- `scripts/emu_para_onevoice.py` (gate step `paravoice`): 15..22, UNISON 3: stock's three slots exactly, a copy each;
  a join into every copy with stock's state byte for byte; nine notes; key-ups and LEN in every copy; the leader's
  key-up and the copies' note-offs; a copy's slot lost; the rows; the stack. 23..25 the pool: UNISON 5 x 8 notes
  (each copy drops its oldest, the same notes everywhere), another note's held chord taken, a releasing one first.
- `scripts/emu_load_budget.py` 20, 21: a PARA note with UNISON 3 asks 3 x (voice + BASE); three copies of a chord of 4
  cost 3 x (BASE + ADD[4]) over the same slots PARA OFF.
- `scripts/emu_coupled_para.py --unison U` (gate step `paraunison`, ANALOG 2 with UNISON 3, JUNO with UNISON 2, SPREAD
  100, set by stock's own VOICE SETUP setters): U voice slots each with its row of the 3 notes; every note heard in
  every copy; each copy's pitch (its slot's note cell in the DSP) that of stock's UNISON copy of one note of the same
  rank, and each joined note's shadow at that pitch plus its offset; each copy's (L, R) gains in the track's stereo
  block those of stock's copy of the same rank.
- `test/test_a2_para.py`, `test/test_dsp_claims.py`: the pool's two banks.

**Measured on the test files** (DN2wishes_v0.71.1-pu1_86dce987, and pu2_038b9588 on main ac39f627 with the kit stored at the resume, the coupled emulator, SPREAD 100) [M]: ANALOG 2 with
UNISON 3, three copies of the 3-note chord, each copy's pitch -31.25 / 0.00 / +30.86 cents, exactly stock's three
copies of one note PARA OFF; JUNO with UNISON 2, -31.25 / +30.86, the same as stock's; every joined note's shadow at
its copy's pitch plus its offset to 0.00 cent; every note heard in every copy. The pan: each copy's (L, R) gains in the
track's stereo block are stock's copy's, but in this emulator stock's own copies are not panned apart either (L = R =
11.63 x the voice for every copy, PARA ON and OFF): SPREAD's pan is not seen here, only that PARA leaves it as stock
has it; to hear on the DN2.

**parachord's reference** (2026-11-25): its PARA OFF run now presses the leader's key alone. With the three keys the
leader's slot did not always hold its one note (JUNO's note-65 band read 0.00057 there on lp6, vf2 and pu1, 0.00022 on
other runs), so the check passed or failed by run. On pu2 with the kit stored: JUNO and ANALOG 2 every note 30 x or
more over the leader alone. A coupled run needs the stock ui1200M.snap beside the build's snapshot (emu_coupled.py
stores the kit at the resume from it); without it, ANALOG 2's sound was not the kit's and its band 65 read only 2.9 x.

## 13. The first note pressed again, and stop-all (2026-12-18)

The User, on the DN2, 1.1.0 and 1.1.1: ANALOG 2, PARA ON; hold C, hold E, release C, press C again, release C, release E:
the note hangs. One STOP leaves it sounding; a double STOP ends it, then every later note on the track is silent until
PARA is switched OFF and ON. Two faults, both in `csrc/para/one.c`:

1. **The first note's later press had no end.** The same note again takes its own place. For the chord's first note that
   is place 0, whose hold was stock's alone (its slot's key-up and gate, in the frame's note-off word). A joined note is
   nothing to stock, so once the first press had ended, no key-up (`pv_rel` looked at places 1..9), gate timer or ARP net
   (`pv_final`, places 1..9) reached place 0: held for ever, every later note joining that chord. The same fault lost a
   press in the frame of the key-up before it, and cut a trig that came over the running gate at the first one's end.
2. **Stop-all was never seen.** `STOP_ALL` was 0x4058E550, 1.11's word; the 1.12 image never refers to it and uses
   0x4058F550 [D]. The emulator checks wrote the same wrong address, so they passed. On a double STOP stock's interrupt
   resets the allocator and lets every voice go (0x400273fe..0x40027420); a chord held at that moment lived on in
   `pv_ch`, and the track's notes joined it on a slot whose envelope was over. With fault 1 the chord was always held.

**The fix.** Place 0 pressed again carries `PV_AGAIN`: that press is ours, and ends by its key-up, its gate or the net as
a joined note's does. `PV_STOCK` beside it says stock's own hold of the first press still runs; the note is held while
either is (a trig on top of a held key lasts to the key-up, as before). A first note dropped for a ninth and pressed again
takes a joined place: the DSP never brings a dropped place 0 back (`_chord_of`'s fade). Stop-all lets a chord go as its
last key-up does, its row left for the release tail: stock's notes ring out there too. PARA OFF or the slot lost in that
same frame (a kit or project load): the chord is cut, as without a stop-all.

A chord whose first note is not pressed again has the same flags, row and note-offs as before: old and new code compared
over 400 random sequences, 76,084 frames (keys, gates, the ARP, PARA OFF, UNISON, dropped notes), identical [M].

**Cost** (instructions in the allocator emulator, old -> new; not CPU percent, and caches are not modelled) [M]: a frame with
no chord 228 -> 225, 16 held chords of 10 notes 3,780 -> 3,649, the same with gates running 4,788 -> 4,801; a note joining
1,178 -> 1,142, the ninth 1,567 -> 1,623, a joined note again 610 -> 672. The two rare cases are routines of their own, so
the frame's loop does not pay for them; the loop stays in `pv_final`'s place in the hot code and the hot routines after it
keep their addresses (`dnfw.waverider.cpage` HOT).

**Checks.** `emu_para_onevoice.py` 26..33 (step `paravoice`), on ANALOG 2 and JUNO, with random key sequences against a
model of the held keys; `emu_coupled_paralive.py` F and G (step `paralive`), with the panel's keys and the STOP key.

## 14. One STOP and the sequencer's notes (2026-12-18)

**What stock does at one STOP** [D][M, the STOP key in the emulator]. The key's handler (0x40025594) empties every ARP key
list (0x40029c72) and sets the word 0x4058F55C. The next audio interrupt, after its note events:
- releases the ARP's slots of every track with an empty list (0x40026f68), their gates running or not;
- with the word set (0x40026fd6..0x40027064, where it clears it), releases every slot whose note came from the sequencer
  (the allocator's 6th argument, kept in the slot's record at +4: 1 the sequencer, 2 a key), whatever its length. A slot
  with a note-on in that same frame goes on.
So a trig of LEN 14, 100 or INF ends at once, with PARA OFF and for a chord's first note alike; a held key's note goes on.

**The fault.** A joined note has no slot, so the pass never reached it: it played the rest of its length, an INF one for ever,
every later note joining that chord. The same for the first note's next trig in a held chord, and for an ARP's joined note.

**The fix.** `join` marks a note the sequencer plays `PV_SEQ`, but not one a key holds already: stock keeps a held key's slot
from a trig [M], so that note goes on. The pass's last instruction (the `clr.l` of the word,
0x40027064, `PV_STOP_SITE`) calls `pv_stop_hook`: it clears the word and runs `pv_stop`, which applies stock's rule to the
joined notes and to the first note's later press. `pv_final`, later in the same frame, ends a chord that holds nothing any
more, as by its last key-up. The hook runs on a STOP alone: no frame without one executes anything new.

**Cost** (instructions in the allocator emulator, old -> new) [M]: every frame the same (no chord 225, 16 held chords of 10
notes 3,649, their gates running 4,801); a note joining 1,142 -> 1,115, the ninth 1,623 -> 1,582, a note again 780 -> 776; the
frame of a STOP 159 with no chord, 3,759 with 16 chords of 10 notes. The hot routines keep their addresses. 80 random
sequences without a single STOP (keys, trigs, the ARP, UNISON, stop-all): the same state after every step, but the mark [M].

**Checks.** `emu_para_onevoice.py` 34..36 and `emu_coupled_paralive.py` H (real trigs, PLAY and STOP, PARA OFF as the control).

## 15. Every 16th chord played its first note alone (2026-12-18)

The DN2, 1.1.1 (f752d90a and a8ed6707), recorded over USB: C and E held together on a PARA track; in the 16th and the 32nd
chord after a restart E is missing for the chord's whole length. C is normal.

**The fault.** A chord's number in its row's halfword 0 (bits 8..11) ran 0..15. The DSP adopts a row whose number is not the
one it holds (`_chord_of`). Once a chord has ended, its row is 0 and the slot's `CSEQ` is 0: no chord. The next note-on keeps
the number held before, which then reads 0, and waits (`C_AWAIT`) for a row with another number. A chord numbered 0 was
taken for the one before: never adopted, no shadow taken, its first note alone (the slot's own render). The chord before has
to be over: while it still releases, `CSEQ` holds its number (15) and 0 is adopted [M]. That is why a chord soon after
another was not hit, and why the repeats of a note in a chord do not count (they raise the place's number, not the chord's).

The number 0..15, the wait for another number and 0 for "no chord" are all from 2026-11-16; chords end by the DSP's report
since 2026-11-18 (section 10). So every build since can show it, when a chord is over before the next note-on. 1.1.0
(d550ce40) does, on ANALOG 2 and JUNO [M, both processors together: chords 14 and 15 whole, the one numbered 0 without its
joined note].

**The fix.** `start` gives a chord 1..15, never 0. The DSP is as before. A place's number still runs 0..15: a shadow compares
it only within a chord it already plays, its block in use (`M_USE`) [M, every value].

**Cost** (instructions in the allocator emulator, old -> new) [M]: a chord's first note 2,336 -> 2,339 (2,340 when the number
wraps), with UNISON 3 3,262 -> 3,267 (3,270), with UNISON 16 7,524 -> 7,542 (7,558); a joining note and every frame the same;
the hot routines keep their addresses.

**Why no check saw it.** `parachord` and `paraunison` play one chord a run, so its number was 1; the rows the DSP-only checks
write by hand had the number 1 too; `paravoice` and `paralive` play more chords but never looked at the DSP's side.

**Checks.** `emu_para_onevoice.py` 37 (the numbers, 18 chords a slot, UNISON 3); `emu_coupled_paralive.py` I (40 chords in a
row and four more rows of 18, on both engines: every frame the ColdFire writes goes through the DSP's own PARA pass, each
joined note must have its shadow); `emu_coupled_para.py` (`parachord`, `paraunison`) plays the chord after number 15 on both
processors; `test_a2_para.py` the DSP's side through every number.

## 16. A note let go stops while the others go on (2026-12-18)

The User: a released note of a chord stops while the other notes go on, in 1.1.1 already. Until then a note whose hold had
ended sounded until the chord's last key-up: only its `HELD` went, never its `SOUND`, and the DSP reads `SOUND` alone.

**The rule.** When a note's hold ends (its key-up, its gate, one STOP, the ARP's net) while another note of the chord is held,
it sounds 64..79 frames more (43..53 ms), then fades alone over 2 ms, as a dropped note does (`FADE_HALVES`). The others go on
at their level. It holds for the chord's first note (place 0, the slot's own render) as for a joined one, in every copy of a
UNISON chord.
- **The last held note keeps the chord's release tail.** Its key-up lets the chord go as before. The notes still in their
  wait stay in that tail, so a chord lifted by hand, its keys 10..30 ms apart, keeps its whole tail. Only a note let go more
  than 43 ms before the last one has no part in it.
- **Every end of a hold waits, the sequencer's and the ARP's too.** Each note of a trig has its own LEN and micro timing in
  stock's note pool (`docs/research/coldfire/lp-research.md` Q3). A chord recorded live ends note by note, often one step of LEN
  apart (11.6 ms for short notes), and a gate that faded at once would cut its tail. Notes with the same LEN and timing end in
  the same frame. So a sequenced note sounds up to 53 ms into the next one.
- **UNISON:** each copy has its own turn, so a note's copies fade up to 15 frames (10 ms) apart.
- **Pressed again** in its wait the note goes on, held; after it, it sounds anew. The first note then takes a joined place (the
  DSP never brings place 0 back in a chord).
- **A ninth note** drops a note that is let go and still sounding before a held one. A note that has gone does not count.
- **ANALOG 2's width goes with the first note.** The stereo side (SWRM's copies spread by WDTH) is the first note's alone. It
  fades with that note, and the chord then has no width until a new chord starts, also when the first note is pressed again.
- **Nine keys, the first note dropped for the ninth:** stock still holds that key's slot, so the chord is not let go before
  that key is up, whatever the other keys do. As before this change.

**How.** `pv_final` looks at one chord a frame (slot `pv_now & 15`, `turn`): the first turn that finds a note let go and still
sounding marks it `PV_WAIT`, the fourth after it takes its `SOUND`. A chord being released has no turns. On the DSP a note that
has no `SOUND` was already faded; new is that place 0's fade takes the side with it (`analog2._own_side`).

**Cost on the ColdFire** (instructions in the allocator emulator, old -> new) [M]: a frame with no chord 225 -> 239; 16 held
chords of 10 notes 3,649 -> 3,817; the same with gates running, the dearest frame, 4,801 -> 4,681 (the frame number and the period
are read once a frame now); the ninth note 1,582 -> 1,665; a key-up 763 and a note again 746 as before. The hot routines keep
their addresses.

**Cost on the DSP** (the model's instructions a block, 8 notes on one slot, ANALOG 2 with WDTH up / without / JUNO) [M]: the
dearest block, the chord's note-on, 53,023 / 34,171 / 25,647 as before, and every block with all notes held as before. The
first note's fade, 2 ms: 43,410 -> 43,620 / 23,912 -> 23,916 / 17,701 as before; with a ninth note joining in that block
49,027 -> 49,237 with WDTH up. Once it is out, 43,242 -> 42,500 a block with WDTH up.

**The same as before** [M, old and new code compared]: 116 cases on the ColdFire (a single note, a chord lifted together or within
30 ms, equal gates, one STOP, nine notes, UNISON 3, both engines), every row and note-off word of every frame; on the DSP a
single note and a chord let go together, with WDTH up and without, every output and side word.

**Checks.** `emu_para_onevoice.py` 38..43, and 33's random key sequences now check which notes sound; `emu_coupled_paralive.py` J
(the panel's keys, the rows through the DSP's own PARA pass); `test_a2_para.py` (each note's level when one goes, the side's
fade).

## 17. ANALOG 2's PARA chord plays at 0.75 (2026-12-20)

ANALOG 2 lost its own filter on 2026-12-20 (the track's FILTER 1 / FILTER 2 filter it now), so its chord, the notes
summed at full level before the AMP envelope, came out louder: the SHARC runner's 8-note chord (`sharc:mnm-para-a2`,
run PV8_a2) peaked at 4.91, over the 4.0 every run but TB303's keeps (one note, PARA OFF: 0.63). The User: "PARA sum
x0.75", a single voice unchanged. `analog2._out` (b = 2 b before the amplitude): on a chord's leader (`PARA.RROLE` =
LEADER, its shadows summed into b) b = 1.5 b (`PARA_SUM_GAIN` 0.75 of 2 b, bit for bit with 2 b x 0.75); PARA OFF and
a chord of one (no shadow, no LEADER role) 2 b as before (`b x 2.0`, bit for bit with the old `b + b`). JUNO (its own
filter kept) is unchanged. The level moves by -2.5 dB when the second note joins and back when the chord is down to
its first note alone (the role follows the shadows): to hear on the DN2. `test_a2_para`'s reference applies the same
x 0.75 after the leader's `_out`. Expected in the runner: PV8_a2 near 3.7 (4.91 x 0.75), PV_a2 and PVL_a2 x 0.75,
PV_a2_off unchanged (not run yet: the batch's one run).
