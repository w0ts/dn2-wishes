# 90 WISHES EDIT and 91 WISHES NOTICE: a host edits Wishes' own values

2026-12-17, for Wishes 2.0. Built from the app session's design (dn2-app `design/wishes-edit-command.md`, v1) with the
User's answers U1..U7 (below). Code: `csrc/livectl/wedit.c` (the command), the setters it calls in the pages' own files
(`f2.c`, `env2_page.c`, `fxs.c`, `ins.c`, `fxp.c`). Tests: `test/test_wedit_c.py` (the C on the host), gate step `wedit`
(`scripts/emu_wishes_edit.py`).

## 1. The User's answers (2026-12-17)

- **U1 A**: everything: FILTER 2, ENV2 / LFO 4, the INSERT slot, the FX 1/3 swaps and their amounts, the send TYPEs
  (Chorus, Delay, Reverb) and the Delay / Reverb page 2.
- **U2 A**: no REMOTE CONTROL needed (status 7 is never sent).
- **U3 A**: a SET writes the sound's (or project's) value, never a p-lock, even with a trig held on the DN2.
- **U4 A**: a DN2 list open on the track (MACHINE SEL with LIVE SELECT, FILTER 2 SEL, INSERT SEL, the FX 1/3 swap list)
  or a PRESET preview pending on it: refused (reasons 12, 17); the DN2 keeps control.
- **U5 A**: one command 90 with areas, one push 91.
- **U6 A**: the stock values (FX 1/3 amounts, Delay / Reverb TYPE) through 90 too, by stock's own `setValue`, so the app
  needs only the MIDI link. No Overbridge path for TYPE.
- **U7 A**: no notice on the DN2's screen for an app edit.

Every edit is applied in the UI pass through the function the DN2's own page calls (never a RAM poke from the USB
interrupt): the same rules, the kit (or project) unsaved afterwards, nothing saved.

## 2. Command numbers

On `claude/v2-next` (`csrc/sampler/link.c smp_rx`): 1..32 sample link; 33..43 test channel; 44..65, 67..69 live control
(47, 63, 66 pushes); 70, 71 Multitone; 72 PRESET; 73..76 live control; **77 MOVE, 78 MOVE FOLDER (sample link)**; 79
STEP PUSH (push); 80 debug monitor; 81, 82 TAILS; 83 PEEK; 84, 85 lamps; 86 STORE PROBE; 87 USB MODE; 88 MATRIX EDIT
(89 its push); **90 WISHES EDIT, 91 WISHES NOTICE (push)**; 100 DEBUG LOG. Free: 92..99, 101..127. Reply byte 0xDA,
push byte 0xDB (no other push uses them).

## 3. The wire (final, `ver 1`)

Our family `F0 00 20 3C 7D 01`, the body packed 7 to 8, `u16 seq` (bit 15 = 0), `u8 90`, `u8 op`, the op's arguments.
u16 big-endian. Reply: `u16 seq, u8 0xDA, u8 status, data`. A build without 90 answers status 2; stock does not answer.

| op | args (after seq, 90, op) | answer data (status 0) |
|---|---|---|
| 0 READ | `u8 track` (0..15, 255 the active one) | 88 bytes, below |
| 1 SET | `u8 track` (0..15, 255 the active one; any value for area 5), `u8 area`, `u8 item`, `u16 value`, `u8 base_gen` (0xFF no check) | `ver 1, op 1, u8 ticket (1..255), u8 queued, u8 track` (255 for area 5) |
| 2 NOTICES | `u16 lease_s` (0 off, 1..3600) | `ver 1, op 2, u16 lease left (s), u8 on` |
| 3 RECALL (2026-12-18) | none | `ver 1, op 3`, then 26 bytes (22 before the missing-lamp box was added): `docs/design/system/recall-records.md` section 6. A firmware before it answers status 2 |

`base_gen` is the generation from the READ the host edits from: areas 0..4 the track's (READ byte 3), area 5 the kit's
(READ byte 4). A run of the host's own SETs on one READ is not stale (as 88).

### Areas and items

Static ranges are checked by the MIDI task (over them: status 2). The ranges that depend on the current type or mode
are checked in the UI pass (outside them: reason 2). Nothing is clamped.

**Area 0 FILTER 2** (the sound's `WT_FLT2`; item = the field's byte index):

| item | | static range | at apply |
|---|---|---|---|
| 0 | TYPE | 0..11 (0 OFF, 1..6 MULTI-MODE LOWPASS4 EQUALIZER COMB- LEGACY COMB+, 7..11 SVF LADR OTA DIODE MS-20) | as FILTER 2 SEL's pick (`f2_sel_pick`): a type whose RES / G mean something else takes their defaults |
| 1 | G | 0..127 | 0..`f2_g_top[TYPE]` (LOWPASS 4: 0 only; LEGACY: 0..2) |
| 2 DRIV, 4 ENV, 5 MIX, 7 RES, 10 ATK, 11 DEC, 12 SUS, 13 REL, 14 DEL, 16 BASE, 17 WDTH | | 0..127 | |
| 3 | KEY.T | 0..100 | |
| 6 PAR, 15 RSET, 18 BW.RT | | 0..1 | |
| 8 | FREQ | 0..0x7F00, the stored word (high byte the knob, low byte the fine part) | |
| 9 (FLO), 19 (VER), 20+ | | status 2 | |

**Area 1 ENV2 / LFO 4** (the sound's `WT_MX_ENV`, 8 bytes; item = the byte). Byte 6 says which: 0, 1 ENV2 (RSET OFF /
ON), 2 ENV2 OFF and LFO 4 on.

| item | ENV2 (byte 6 < 2) | LFO 4 (byte 6 = 2) | static |
|---|---|---|---|
| 0 | ATK 0..127 | SPD: stock LFO1 SPD's range (record 75) | 0..127 |
| 1 | HOLD 0..127 | MULT: record 76's | 0..127 |
| 2 | DEC 0..127 | FADE: record 77's | 0..127 |
| 3 | SUS 0..127 | WAVE: record 79's | 0..127 |
| 4 | REL 0..127 | SPH: record 81's (SLEW, record 80's, while WAVE is RND) | 0..127 |
| 5 | MODE 0..1 (AHD, ADSR) | MODE: record 82's | 0..127 |
| 6 | RSET 0..2 (2 = ENV2 OFF, LFO 4 on) | 0..2 (0 or 1: ENV2 again, every byte kept) | 0..2 |
| 7 | H (DEP), the knob 0..127, 64 = 0 | DEP, the same | 0..127 |

Item 7 is the knob; the record stores 127 - knob (READ gives the record's byte, as stored). The LFO 4 ranges are the
records' own, as LFO 4's page turns them (`env2_page.c l4_range`).

**Area 2 FX 1/3 swap** (the sound's `WT_FX1`): item 0 A (BR), 1 B (OVER), 2 C (SRR); value 0 stock or an insert type
the list offers: FUZZ 1, TAPE 2, FOLD 3, HARM 6, SUB 9, DIST 10, GATR 11, RING 12, RECT 14, FLNG 15, FILT 16 (static
0..16). A type the list does not offer now (a genie whose lamp is missing, 4, 5, 7, 8, 13): reason 2. FILT picked also
sets the stock knob to 64, as the list's pick does.

**Area 3 FX 1/3 amount** (stock records 301 BR, 304 OVER, 302 SRR): item 0 A, 1 B, 2 C; value 0..127. Written by
stock's `setValue(set, record, value << 8, track, 0, 0, 1)`, as the FX 1/3 page's knob.

**Area 4 INSERT** (the project's insert slot of the track; item = slot << 4 | field, slot 0 only, slot 1 status 2):

| field | | static | at apply |
|---|---|---|---|
| 0 | TYPE | 0..16 (0 OFF; the type numbers of `dnfw.inserts.design`) | a type INSERT SEL lists (a genie without its lamp: reason 2); as INSERT SEL's pick: MIX 0, AUTO off, an FDN8 / XDLY instance or FULL |
| 1..6 | K1..K6 = the type's **stored fields** 0..5 (not page places: SUB's BAND is field 1, FLNG's DLY field 1) | 0..127 | the field must be on one of the type's pages (else reason 2); a switch (AUTO, WIDE's MODE) takes 0 or 127 only |
| 7 | MIX | 0..127 | |
| 8 | AUTO | 0..127 | the type has an AUTO (FUZZ, TAPE, FOLD, HARM, DIST, RECT ...), else reason 2; 0 or 127 only |
| 9 | TAPE's PGAIN | 32..95 (64 = 0 dB) | TAPE only, else reason 2 |
| 10..15 | | status 2 | |

**Area 5 KIT FX** (the track byte is ignored):

| item | | value |
|---|---|---|
| 0 | Chorus TYPE (the kit's wishes record, tag 0x0101) | 0 STOCK, 1 JUNO |
| 1 | Delay TYPE (stock record 122, kit slot 40) | 0 XDLY, 1 STOCK |
| 2 | Reverb TYPE (stock record 131, kit slot 48) | 0 FDN8, 1 STOCK, 2 LONG |
| 9..12 | Delay page 2 places B..E: SLEW KNEE WDTH INPT (the project's `fxp_v`) | 0..127 |
| 16..18 | Reverb page 2 places A..C: DIFF WDTH FREZ | 0..127 |
| other | (8 is stock's TIME, 13..15 and 19..23 empty places) | status 2 |

Delay and Reverb TYPE go through stock's `setValue` for the kit's record (Reverb's widened range 0..2 included).

### READ answer (status 0; 88 data bytes)

| bytes | |
|---|---|
| 0, 1 | ver 1, op 0 |
| 2, 3, 4 | track, track generation (0..254), kit generation (0..254) |
| 5 | flags: b0 `WT_FLT2` present, b1 `WT_MX_ENV` present, b2 `WT_FX1` present, b3 not editable (MIDI track or no sound), b4 the record not read from the +Drive yet, b5 locked, b6 a DN2 list open on this track, b7 a PRESET preview pending on it |
| 6 | SETs queued |
| 7..22 | the last 8 results `{ticket, reason}`, newest first |
| 23..42 | FILTER 2's 20 bytes as the page shows them (the field, or FILTER 2's defaults when b0 = 0: OFF) |
| 43..50 | ENV2 / LFO 4's 8 bytes (the field, or stock's ENV2 defaults when b1 = 0); byte 7 as stored (127 - knob) |
| 51..53 | the swap picks A, B, C as the frame has them (0 stock) |
| 54..56 | the stock amounts A, B, C (records 301, 304, 302: the sound's value, 0..127) |
| 57 | INSERT slot 0: type (0..16) |
| 58 | its state: 0 OFF, 1 MIX 0 (sent as OFF), 2 runs, 3 FULL: no FDN8 / XDLY instance left, or (since 2026-12-19) the pool has no room for it, POOL FULL; both pass dry (`ins_slot_state`) |
| 59 | MIX |
| 60..65 | K1..K6: the type's stored fields 0..5 (0 for OFF) |
| 66 | AUTO (0 when the type has none) |
| 67 | TAPE's PGAIN (32..95) |
| 68, 69, 70 | Chorus TYPE, Delay TYPE, Reverb TYPE (the kit's) |
| 71..78 | Delay page 2, places A..H (`fxp_v[0]`; A, F, G, H unused) |
| 79..86 | Reverb page 2, places A..H (`fxp_v[1]`; D..H unused) |
| 87 | flags 2: b0 NOTICES on, b1 LFO 4 on (ENV2 OFF) |

READ is answered from the UI pass's snapshot: the first READ of a track (or one after its generation moved) answers
status 5, ask again after a UI pass (tens of ms), as 88's LIST. An edit that is done takes the snapshot out of use
in the same step that puts its result in the list, so a result is never read together with the values before its edit.

### Statuses and reasons

Status: 0 ok (a SET: queued), 2 bad arguments (an op, area, item or value over its static range; slot 1; a short
request), 5 ask again (the queue is full, or READ's snapshot is being made), 6 not now (ERASE MOD DATA).

Reasons (a SET's result, in READ's results list; 88's numbers where the meaning is the same):

| | |
|---|---|
| 0 | done |
| 1 | MIDI track or no sound |
| 2 | the value is not offered now (G over the type's top, a type not listed, an LFO 4 range, a switch not 0 / 127, an insert field the type has not) |
| 9 | the sound's record is not read from the +Drive yet |
| 10 | locked (the record holds a field this build must not edit around) |
| 11 | the record or the table is full |
| 12 | a DN2 list is open on that track (areas 0..4) |
| 13 | stale generation |
| 14 | dropped: the kit changed between the request and its turn |
| 15 | not now (ERASE MOD DATA) |
| 16 | superseded: a newer SET of the same track / area / item replaced it in the queue |
| 17 | a PRESET preview is pending on that track (areas 0..3) |
| 18 | stock's setter could not be reached (no parameter set for that record now); nothing written |

A SET whose value equals the current one is done (0) and writes nothing.

### 91 WISHES NOTICE (a push, only while NOTICES' lease runs)

`u16 push seq` (live control's shared sequence), `0xDB, 0`, then `ver 1, u16 changed-track mask, u8 kit changed (0, 1),
16 x u8 track generation, u8 kit generation`: 25 bytes. At most one each 200 ms, the changes gathered; the first after
NOTICES on names every track and the kit. Any change moves a generation: a host SET, the DN2's knob, a load, a kit
change.

### Protocol

LIVE STATUS reports `LC_PROTO` **19**: 90 and 91 are there. Every 90 answer carries `ver 1`. A host asks only with
protocol 19 or more and still treats status 2 as "not here".

## 4. Where it runs

- **MIDI task** (`smp_rx` -> `we_rx`): static ranges (status 2), the queue (8 places, the interrupts off around it), the
  coalescing (a SET of a track / area / item already queued takes its place: the older ticket ends with 16), READ from
  the UI pass's snapshot. It reads no sound, no record and none of `ins.c`'s or `fxp.c`'s arrays.
- **UI pass** (`page.c wr_poll` -> `we_poll`, beside `mxe_poll`, while no sample transfer runs): up to 4 SETs a pass,
  each after the checks (kit unchanged, ERASE, a list or a preview on the track, the record read and not locked, the
  generation, the range for the current type), then the page's own function:

| area | applied by |
|---|---|
| 0 | TYPE `f2_sel_pick`; the others `f2_get`, the byte (FREQ both bytes), `f2_put` |
| 1 | `env2_host_set` (env2_page.c): `env2_get`, the byte, `wish_put(WT_MX_ENV)`; LFO 4 turned off while MOD 4/4 shows it: `l4m_off` as the page's E turn |
| 2 | `fxs_host_pick` (fxs.c): the list's pick (`fxs_set`, FILT's `filt_dry`) for any track |
| 3 | wedit.c `stock_put`: stock's `setValue` with the UI owner's parameter set (as `mxr_stock_set`, but a missing set answers reason 18), then the cell read back |
| 4 | `ins_host_set` (ins.c): TYPE as `ins_isel_pick` for any track (`picked`, `ins_changed_all`, `changed`); a value as `turn` (`ins_dirty`, `ins_hdirty` for MIX / AUTO / PGAIN / switches, `changed`) |
| 5 | `fxp_host_set` (fxp.c): item 0 the Chorus (`chr_set`, as the page's E), page 2 (`fxp_v`, `fxp_gen++`, `ins_edits++` as the page's `turn`); Delay / Reverb TYPE stock's `setValue` |

- **Generations**: a track's is moved by any change of its FILTER 2, ENV2 / LFO 4, swap field, its three stock amounts or
  its insert slot (type, state, MIX, K1..K6, AUTO, PGAIN); the kit's by the Chorus TYPE, the two stock TYPEs and
  `fxp_v`. Kept only while a host is active (a request in the last 10 s, or the NOTICES lease); idle, `we_poll` is one
  compare.
- **The screen**: after an applied edit `smp_overlay_dirty = 1` (page.c then marks the whole screen dirty, so stock's
  AMP / MOD / FX views and our pages drawn inside them draw again), as every page turn does. The stock records go through
  `setValue` with announce 1 (stock redraws its views by its own notice). No popup, no message line (U7), except LFO 4
  turned off under MOD 4/4, whose page goes back to MOD 1/3 with its title as the DN2's own E turn does.

## 5. Answers to the design's questions for wishes (W1..W6)

- **W1. Does a record-only edit survive power-off without SAVE?** Not known; not measurable in the emulator (the power-off
  mirror is stock's flash dump). What is known: 88's edits reached the kit read (`0e`) within one read with no SAVE
  (matrix-edit.md §2.5), so stock re-serialises the sound soon after a record changes; the INSERT and page 2 values move
  `ins_edits`, whose working copy is written 2 s after the last edit and survives power-off as stock's unsaved state does
  (inserts.md "Saving"); the Chorus TYPE is lost at power-off without SAVE (inserts.md). **The first DN2 test measures
  it** (§7 test 8): one edit of each area from the app, no SAVE, wait 10 s, power off with the switch, power on, READ:
  each area's value back or not, recorded per area.
  **Measured on the DN2, 2026-12-18 (build a69eedf5, slot 21):** after a real power-off with the switch and no SAVE,
  FILTER 2 FREQ and the stock amount A set from the app came back, and so did the control, a stock knob turned on the
  DN2 itself (T2 FM A envelope attack 6). A software restart (`mt_cli restart`) is not a power-off: it lost every
  unsaved sound and kit edit, the DN2's own knob turns included (FILTER 2, ENV2/LFO 4, FX 1 swap, stock amount, kit
  TYPEs), and kept only the INSERT and the send page 2 (`ins_edits`'s working copy). So 90's edits are kept exactly as
  the DN2's own are: no mirror of our own is needed (W1 B not done). Note: the generations do not restart from a fixed
  value at boot (T1 read 3, the kit 1 after the power-off); a host treats every boot as a fresh READ.
- **Fast drags and the results list.** READ keeps only the last 8 results. A drag of more than 8 SETs pushes the oldest
  tickets off the list before the host sees them (DN2, 2026-12-18: 10 SETs in 6 ms, tickets 1 and 2 of the run gone).
  A host counts a ticket missing from the list once a newer ticket of the same track / area / item has a result as
  superseded (16).
- **W2. +Drive cells while dragging.** A sound's wishes record is written to the +Drive only when stock serialises that
  sound (a kit read, the unsaved-edit mirror, a SAVE), 0.5 s after the last queued (wishes-record.md). A drag of a
  record value (areas 0..2) changes the record on every applied SET, but a cell is made only per serialisation: with the
  app's kit read every 2 s, at most one new cell per edited sound per read, i.e. 0.5 cells a second for a sound being
  dragged, whatever the SET rate; a 30 s drag at most 15. Areas 3..5 write no wishes record of a sound (the Chorus TYPE
  is the kit's record: the same bound). The app should skip its periodic `0e` while a drag runs and read once after the
  release: then a drag makes one cell. The emulator step counts `wish_puts` per applied SET (one each, none for a SET
  equal to the value) [M in `wedit`]; the cell count itself is a DN2 measurement (§7 test 10).
- **W3. ENV2 / LFO 4 redraw.** The DN2's own ENV2 turn is `env2_turn` then `smp_overlay_dirty = 1` (scope.c), and
  `page.c wr_poll` turns `smp_overlay_dirty` into `SET_DIRTY(screen)`: the whole screen draws again, stock's AMP view
  with it, which draws ENV2 through `env2_amp_draw`. A host SET does exactly the same, so no extra invalidate is needed
  [R]. The `wedit` step checks that a SET sets `smp_overlay_dirty` (W3's glass compare is left to the DN2 test 4).
- **W4. Protocol signal.** LC_PROTO 19 (90 / 91 present) plus `ver 1` in every answer.
- **W5. Reverb LONG through Overbridge `10 09`.** Not needed: U6 = A, TYPE goes through 90 (stock's setValue, whose range
  is the record's widened 0..2, `fdn8/ui.c` `RECORD_MAX`).
- **W6. The stale number table.** live-control.md's table updated: 77 / 78 are MOVE / MOVE FOLDER, 88 / 89 MATRIX EDIT, 90
  / 91 WISHES EDIT; free 92..99, 101+.

## 6. Safety

- Writes only through the functions in §4; only the tags 0x0015, 0x0011, 0x0016 of a sound and 0x0101 of the playing
  kit, the insert slot 0 arrays of the track, `fxp_v`, and stock records 301 / 302 / 304 / 122 / 131 through `setValue`.
  No address is computed from host data beyond these table indices. `wish_put` keeps every other field byte for byte;
  a locked record (10) is never re-spelled.
- Refused, nothing written: MIDI track (1), not read (9), locked (10), ERASE (15 / status 6), a kit switch (14), a list
  open (12), a preview pending (17), a stale generation (13), a range for the current type (2), stock's setter absent
  (18).
- Nothing new on the DSP side: every value reaches it through the existing words (inserts' packet, `fxp_words`, the
  frame). Nothing is written to the +Drive or the flash by 90 itself; the wishes record's own cell writer and the
  inserts' working copy do so as after a knob turn.

## 7. DN2 tests (after the batch's gate clears; Claude runs them with the app, the User listens)

1. READ shows per track what the pages show (FILTER 2, ENV2 / LFO 4, FX 2/2, FX 1/3, the send TYPEs).
2. FILTER 2 FREQ dragged from the app with FLTR 3/4 up: the page and the sound follow, no UI lag.
3. FILTER 2 TYPE from the app while FILTER 2 SEL is open on that track: reason 12, the list untouched.
4. ENV2 RSET 2 from the app with AMP 2/2 up: the page shows OFF; MOD 4/4 shows LFO 4; RSET 0: ENV2's values intact.
5. INSERT TYPE TAPE: MIX 0 (silent); MIX up: heard; a 9th FDN8: FULL in READ and on the page.
6. FX 1/3 A to FILT: BR's knob 64; the amount swept through area 3.
7. Chorus JUNO, Reverb LONG, Delay XDLY from the app: the send pages show them.
8. **W1**: one edit per area, no SAVE, 10 s, power off and on, READ: which came back, per area. Then SAVE and reload: all.
9. A knob turned on the DN2 while NOTICES runs: a 91 within 0.5 s naming that track.
10. **W2**: a 30 s drag at 25 SETs a second with the app's 2 s kit read on: `wish_reentered` flat, the UI pass unchanged,
    the +Drive cells made counted (expected at most 15).
11. USB unplugged mid-drag: nothing left queued, the DN2 works on.

## 8. Status (2026-12-17, branch `claude/wedit`)

- Host: `test/test_wedit_c.py` 44 tests pass (the wire, the static ranges, the queue and a drag's coalescing, every
  refusal, the generations and the own run, READ's layout, NOTICES and the 91 push), with the host tests of the files it
  touches (360 passed in the bench container).
- Emulator, on the build of `d079ee2f` (sha256 `c69c1a8d...`, the sandbox, `--only`, never a gate pass): `wedit` 32 checks
  PASS (21 s, 1.97 GiB); preflight (with rebuild, coldfire, overbridge), rammap, boot, engine, mxedit, and every live
  control step whose protocol check moved to 19 (livectl, livectl-edit, -rec, -chain, -jank, -chg, -link, -pages, -loops,
  cue, usbnote, presettrack) PASS. Not run: the full gate (the 2.0 batch runs ONE).
- The DN2: not yet (§7).
