# WISHES EDIT (proposed: command 90, push 91): the app edits Wishes' own values live

DESIGN, 2026-12-17. Nothing is built. The User decides on the new command (wishes session, 2026-12-17: "no Wishes
command writes any of these today; the only write path is the test channel's remote knob turns; the User decides on
new commands; propose a design like matrix-edit"). Modelled on 88 MATRIX EDIT (`design/matrix-edit-command.md`).

Marks: **[R]** read in source or doc (path given), **[I]** inferred, not measured. `W:` = `~/GitHub/dn2-wishes` at branch
`claude/v2-next` (316edfa5, 2026-12-17), read with `git show`; `A:` = `~/GitHub/dn2-app`.

## 1. Goal

The app edits, live from the Mac, what the DN2 shows on Wishes' own pages and what no Overbridge id reaches:

1. FILTER 2 (FLTR 3/4, 4/4 and FILTER 2 SEL);
2. ENV2 and LFO 4 (AMP 2/2, MOD 4/4);
3. the track's INSERT (FX 2/2: type, its knobs, MIX);
4. the FX 1/3 swaps (the "small" inserts on knobs A/B/C: which FX, and the knob's amount);
5. the send FX TYPEs (Delay STOCK/XDLY, Reverb STOCK/FDN8/LONG, Chorus STOCK/JUNO) and the Delay/Reverb page 2.

A host edit behaves exactly like the same knob turned on the DN2: the same code writes it, the kit becomes unsaved,
nothing is saved. Routes (ENV2's / LFO 4's DEST included) stay on 88 MATRIX EDIT.

## 2. What exists, what is missing

| item | where the DN2 keeps it | how the DN2's own UI writes it | host write today | host read today |
|---|---|---|---|---|
| FILTER 2 | sound's wishes record, `WT_FLT2` 0x0015, 20 B: TYPE G DRIV KEY.T ENV MIX PAR RES FREQ(u16) ATK DEC SUS REL DEL RSET BASE WDTH BW.RT VER [R W:csrc/filter2/f2.h] | `f2_page.c turn` -> `f2_set_knob` + `f2_put` (`wish_marks_out` then `wish_put`); TYPE by `f2.c f2_sel_pick` (resets RES/G to the new type's defaults, clamps G) [R W:csrc/filter2/f2.c, f2_page.c] | none | GET 13 by link hash (refuses a dirty record [R A:design/matrix-edit-command.md]); decoded by `obclient::wishes::FILTER2` [R A:crates/obclient/src/wishes.rs] |
| ENV2 / LFO 4 | sound's record, `WT_MX_ENV` 0x0011, 8 B: ATK HOLD DEC SUS REL MODE RSET H; RSET = 2 turns ENV2 OFF and LFO 4 on (the same 8 bytes become SPD MULT FADE WAVE SPH MODE 2 DEP); H/DEP stored 127 - knob [R W:csrc/matrix/env2_page.c header] | `env2_turn` / `l4_turn` -> `wish_put(sound, WT_MX_ENV)` [R same] | none (DEST: 88) | as FILTER 2 (`ENV2`, `LFO4` tables) [R A:wishes.rs] |
| INSERT (FX 2/2) | per **project**, not per sound: `ins.c` arrays (`ins_sel`, `ins_mod` = MIX, `ins_kv[t][j][type][6]`, AUTO, TAPE PGAIN), saved in the inserts' +Drive record per project slot, working copy record 128 written 2 s after the last edit (`ins_edits`) [R W:docs/design/effects/inserts.md "Saving"; csrc/inserts/ins.c] | M.SEL turn / INSERT SEL `ins_isel_pick` -> `picked()` (MIX 0, AUTO off, FDN8/XDLY instance) + `ins_changed_all` + `changed()`; a knob `turn()` -> value, `ins_dirty`, `ins_hdirty`, `changed()` [R W:ins.c 1041-1155] | none | **none** (not in the kit, not in any wishes record) |
| FX 1/3 swap pick | sound's record, `WT_FX1` 0x0016, 3 B (A BR, B OVER, C SRR): 0 stock, else an insert type number; all stock removes the field [R W:csrc/wishes/wish.h, csrc/fxswap/fxs.c] | list `close_list` -> `fxs_set` (`wish_put`); FILT picked also sets the stock knob to 64 through stock's `setValue` (`filt_dry`) [R W:fxs.c] | none | GET 13 (field not decoded by the app yet) |
| FX 1/3 swap amount | stock records 301 BR (slot 95), 304 OVER (98), 302 SRR (96): the swap's amount is the stock knob [R W:fxs.c header]; Overbridge ids 0x0127, 0x012a, 0x0128 [R A:design/params.json] | stock's knob | **Overbridge `10 05`** (sound parameter, allow-listed) [R A:design/protocol.md] | kit `0e` |
| Delay TYPE | stock record 122 (kit slot 40): 0 XDLY, 1 STOCK [R W:docs/design/effects/xdly.md]; id 0x0080 [R params.json] | stock's knob on our G place | Overbridge `10 09` (kit FX, allow-listed) [R protocol.md] [I: not tried for this id] | kit `0e` |
| Reverb TYPE | stock record 131 (kit slot 48), widened: 0 FDN8, 1 STOCK, 2 LONG (raw 0, 0x100, 0x200) [R W:docs/design/effects/fdn8.md, csrc/fdn8/ui.c] | stock's knob through our step hook `rvt_step` | `10 09` [I: whether Overbridge's path clamps to stock's 0..1, i.e. loses LONG, is not known] | kit `0e` |
| Chorus TYPE | **kit's** wishes record, tag 0x0101, u8 0 STOCK / 1 JUNO [R W:inserts.md "The chorus send"; csrc/fxpage/fxp.c `chr_set`] | `chr_set` -> `wish_put(kit, 0x0101)` | none | none |
| Delay / Reverb page 2 | per project, `fxp_v[2][8]` (XDLY SLEW KNEE WDTH INPT; FDN8 DIFF WDTH FREZ), saved in the inserts' record sector [R W:docs/design/effects/fxpage.md; fxp.c] | page 2 knobs -> `fxp_v`, `fxp_gen++`, `ins_edits` [R fxp.c] | none | none |

Notes:
- The brief's "send FX type swap (FX swap: FX 1/3 swap list)" names two different things in the source: the **FX 1/3
  swaps** (per track, knobs A/B/C) and the **send TYPEs** (per kit). This design covers both; question U1.
- INSERT 2 is gone since 2026-11-28 (`ins.c` PAGES 2, `migrate2`); slot 1 stays in the data and in the route codes
  0xC0 + 7j + i [R W:ins.c 77-86, 968].
- Every write above lives in the UI task: `wish_put` takes the table's lock, the inserts' arrays and `setValue` belong
  to the UI [R W:docs/design/system/wishes-record.md "Who may touch the table"; fxs.c `filt_dry` uses `UI_OWNER`].
- Host edits of records depend on the 2.0 lock fix (lanezero, 34f90112): before it the table's lock stayed taken on
  the DN2 and matrix edits never went live [R W:docs/design/system/wishes-lock.md].

## 3. Command numbers

Used on `claude/v2-next` (`csrc/sampler/link.c smp_rx`, whole dispatch) [R]: 1..32 sample link; 33..43 test channel
(39 USBBOX); 44..65, 67..69 live control (47, 63, 66 pushes); 70, 71 Multitone; 72 PRESET; 73..76; **77, 78 MOVE /
MOVE FOLDER (sample link, not live control)**; 79 STEP PUSH (push); 80 debug monitor; 81, 82 TAILS; 83 PEEK; 84, 85
lamps; 86 STORE PROBE; 87 USB MODE; 88 MATRIX EDIT (89 its push); 100 DEBUG LOG.
**Free: 90..99, 101..127.** live-control.md's table still says "77+ are free" (stale; the 100 DEBUG LOG note records the
77 collision) [R W:docs/design/live-control/live-control.md]. Proposed: **90 WISHES EDIT** (request), **91 WISHES
NOTICE** (push, reply byte 0xDB). 0xDA / 0xDB are no existing push's byte (0xAF, 0xBF, 0xC0, 0xC2, 0xCF, 0xD9 are) [R].

## 4. The wire (v1)

Framing as 87/88: `F0 00 20 3C 7D 01 pack7(u16 seq [bit 15 = 0], u8 90, u8 op, args) F7`; reply
`pack7(u16 seq, u8 0xDA, u8 status, data)`; big-endian [R A:crates/wishmidi/src/frame.rs, usb-mode-command.md].
A build without 90 answers status 2; stock does not answer (500 ms timeout) [R usb-mode-command.md].

| op | args | answer |
|---|---|---|
| 0 READ | `u8 track` (0..15, 255 the active one) | the track's values and the kit's (below) |
| 1 SET | `u8 track, u8 area, u8 item, u16 value, u8 base_gen` | queued: `ver 1, op, ticket (1..255), queued, track` |
| 2 NOTICES | `u16 lease_s` (0 off, 1..3600) | `ver, op, u16 lease left, u8 on` |

`base_gen` is the track's generation from the READ the host edits from (area 5: the kit generation); 0xFF no check.
The host's own edits keep passing on one READ (as 88) [R W:docs/design/modulation/matrix-edit.md §3].

### Areas and items (value u16; the DN2 checks the range again at apply time)

| area | item | value | applied through (UI task) |
|---|---|---|---|
| 0 FILTER 2 | the `WT_FLT2` byte index V_*: 0 TYPE, 1 G, 2 DRIV, 3 KEY.T, 4 ENV, 5 MIX, 6 PAR, 7 RES, 8 FREQ, 10 ATK, 11 DEC, 12 SUS, 13 REL, 14 DEL, 15 RSET, 16 BASE, 17 WDTH, 18 BW.RT (9 FLO and 19 VER refused) | TYPE 0..11; FREQ 0..0x7F00 (the stored word; FHI is the knob); G 0..`f2_g_top[type]`; KEY.T 0..100; PAR, RSET, BW.RT 0..1; others 0..127 | TYPE: `f2_sel_pick(t, v)`; else `f2_get`, `f2_set_knob` (FREQ: both bytes), `f2_put` |
| 1 ENV2 / LFO 4 | the `WT_MX_ENV` byte 0..7 | ENV2 (byte 6 < 2): 0..4 0..127, 5 MODE 0..1, 6 RSET 0..2, 7 H 0..127 (the knob, 64 = 0). LFO 4 (byte 6 = 2): 0 SPD, 2 FADE, 4 SPH 0..127, 1 MULT 0..23, 3 WAVE 0..6, 5 MODE 0..4, 6 back to 0..1, 7 DEP | `env2_get`, the byte (7: stored 127 - v), `wish_put(WT_MX_ENV)` as `env2_turn` / `l4_turn` |
| 2 FX 1/3 swap | 0 A (BR), 1 B (OVER), 2 C (SRR) | 0 stock, or an offered type: FUZZ 1, TAPE 2, FOLD 3, HARM 6, SUB 9, DIST 10, GATR 11, RING 12, RECT 14, FLNG 15, FILT 16 [R inserts.md numbers; fxs.c list] | `fxs_set` and, for FILT, `filt_dry` (the list's `close_list` path, made per track) |
| 3 FX 1/3 amount | 0 A, 1 B, 2 C | 0..127 | stock `setValue(set, rec 301/304/302, v << 8, t, 0, 0, announce 1)` as `filt_dry` (question U6) |
| 4 INSERT | high nibble slot (0 only), low nibble: 0 TYPE, 1..6 K1..K6 (the type's **stored** fields, not page places: FLNG's B is field 1 [R inserts.md]), 7 MIX, 8 AUTO, 9 TAPE PGAIN | TYPE 0..16 listed and built; K 0..127 (a switch: 0 or 127); MIX 0..127; AUTO 0..1; PGAIN 32..95 | a per-track form of `ins_isel_pick` (`picked`, `ins_changed_all`, `changed`) and of `turn()` with an absolute value (`ins_dirty`, `ins_hdirty` for AUTO / PGAIN / switches, `changed`) |
| 5 KIT FX | 0 Chorus TYPE, 1 Delay TYPE, 2 Reverb TYPE, 8..11 Delay page 2 A..D, 16..18 Reverb page 2 A..C | Chorus 0..1; Delay 0 XDLY / 1 STOCK; Reverb 0 FDN8 / 1 STOCK / 2 LONG; page 2 0..127 (Delay place A is stock's TIME: refused) | `chr_set`; records 122 / 131 by stock `setValue` (131 through `rvt_step`'s range); `fxp_v`, `fxp_gen++`, `ins_edits++` |

Track is ignored for area 5 (send 255). The DN2 writes nothing but these fields, these arrays and these five stock
records; no address is ever computed from host data beyond these table indices.

### READ answer (status 0; 89 data bytes, 93 with seq / cmd / status)

| bytes | |
|---|---|
| 0, 1 | version 1, op 0 |
| 2, 3, 4 | track, track generation (0..254), kit generation (0..254) |
| 5 | flags: b0 FILTER 2 field present, b1 `WT_MX_ENV` present, b2 `WT_FX1` present, b3 not editable (MIDI track or no sound), b4 record not read yet, b5 locked (`W_LOCKED`), b6 a DN2 list open on this track, b7 a PRESET preview pending on it |
| 6 | edits queued |
| 7..22 | the last 8 results `{ticket, reason}`, newest first |
| 23..42 | `WT_FLT2`, 20 B as stored (zeros when b0 = 0: the app shows `FILTER2` defaults) |
| 43..50 | `WT_MX_ENV`, 8 B as stored (byte 7 inverted, as the app already decodes [R A:wishes.rs `At::Inverted`]) |
| 51..53, 54..56 | the three swap picks; the three stock amounts (slots 95, 98, 96, high byte) |
| 57..67 | INSERT slot 0: type, state (0 OFF, 1 MIX 0 sent as OFF, 2 runs, 3 FULL: `ins_slot_state`), MIX, K1..K6, AUTO, PGAIN |
| 68..88 | kit: Chorus TYPE, Delay TYPE, Reverb TYPE, Delay page 2 [8], Reverb page 2 [8] (`fxp_v`, unused places 0) |

Record bytes go out raw, so the app keeps one decoder (`obclient::wishes`) for GET and READ. FX 1/3 page knobs' stock
values and the send pages' stock knobs stay on Overbridge (`0e`, `10 05`, `10 09`).

### Status and reasons

Status (as 88): 0 ok (a SET: queued), 2 bad arguments (an op, area or item that does not exist, a value over the
item's static top, track over 15, slot 1), 5 ask again (queue full, or READ's snapshot of that track is being made),
6 not now (ERASE MOD DATA). 7 is never sent if U2 = A.

Reasons (88's numbers where the meaning is the same; 3..8 are 88's own, never sent by 90): 0 done, 1 MIDI track / no
sound, 2 the value is not offered now (G over the type's top, an insert type this build does not run or list, an LFO 4
range while ENV2 is on), 9 record not read from the +Drive yet, 10 locked, 11 record or table full (`wish_put` < 0),
12 a DN2 list open on that track (FILTER 2 SEL, INSERT SEL, the FX 1/3 swap list, LIVE SELECT's kept state), 13 stale
generation, 14 dropped (the kit changed between request and turn), 15 not now (ERASE MOD DATA), **16 superseded** (a
newer SET of the same track/area/item replaced it in the queue), **17 a PRESET preview pending on that track** (its
DISCARD would put back a snapshot without the host's edit [R live-control.md stage 14]).

### 91 WISHES NOTICE (push, only while NOTICES' lease runs)

`u16 push seq` (live control's shared sequence), `0xDB, 0`, then `ver 1, u16 changed-track mask, u8 kit changed,
16 x u8 track generation, u8 kit generation`. At most one each 200 ms, changes gathered; the first after NOTICES
carries everything. Sent from the UI pass through `lc_push` like 89 [R W:matrix-edit.md §3].

## 5. Where it runs, and why

- **MIDI task** (`smp_rx` -> `we_rx`): static range checks (status 2), the queue (8 places, interrupts off around it),
  READ answered from the UI pass's snapshot. It never reads a sound, a record or `ins.c`'s arrays: `wish_get` takes no
  lock and the arrays are written by the UI (as `mxe_rx`) [R W:matrix-edit.md §4].
- **UI pass** (`page.c wr_poll` -> `we_poll`, beside `mxe_poll`, not during a sample transfer): applies up to 4 edits a
  pass, each after the checks (kit unchanged, ERASE, a DN2 list or a preview on the track, record read and not locked,
  generation, the item's range for the current type), through the very function the DN2's page calls (table in §4).
  Why the UI task: `wish_put` takes the table's lock and re-spells the record; `setValue` needs the UI owner; `picked()`
  hands out FDN8 / XDLY instances; the inserts' `ins_dirty` / `ins_hdirty` contract says "written by the UI, read by the
  audio interrupt" [R W:ins.c header]. 72 PRESET and 88 apply in the UI pass for the same reasons [R live-control.md
  stage 14; matrix-edit.md].
- **Generations** (as 88's): a track's is a hash of its `WT_FLT2`, `WT_MX_ENV`, `WT_FX1`, the three stock cells and
  its insert slot (type, MIX, the type's 6 knobs, AUTO, PGAIN); the kit's of the chorus tag, records 122 / 131 and
  `fxp_v`. Kept only while a host is active (a request in the last 10 s, or the lease); idle `we_poll` is one compare.
- **The DN2's own edits** go through the same functions, so the last write wins and the generation moves; the app
  sees it by NOTICE or the next READ. A host SET never writes a p-lock: with a trig held on the DN2 the host still
  writes the sound's own value (question U3).

## 6. The DN2's screen

- After an applied edit on the UI track while one of our pages or lists shows it: `smp_overlay_dirty = 1`, as every
  page turn does (`f2_page.c`, `ins.c changed()`, `fxs.c`, `env2_page.c`) [R]. The title bar's insert icon, the FX
  overview and FILTER 2's title type read the values at their next draw [R W:inserts.md "INSERT SEL and the FX
  icons"] [I: no extra call needed].
- The stock records (areas 3 and 5's TYPEs) go through `setValue` with announce 1: stock redraws by its own change
  notice ("undo, the kit and the frame all see it") [R W:fxs.c `filt_dry` comment].
- ENV2 and LFO 4 are drawn inside stock's AMP / LFO view draw (`env2_amp_draw`) [R W:env2_page.c]: whether
  `smp_overlay_dirty` alone makes that view draw again is not known (question W3).
- No popup on the DN2 for app edits (LC_APP rule, the User 2026-12-17: "No popup for the app") [R A:crates/wishmidi/src/live.rs].

## 7. SAVE and kit semantics

A host edit is a knob turn: the kit (or project) becomes unsaved, nothing is saved, the DN2's SAVE keeps it, a reload
drops it. The app never saves. Per item, what the source says about an unsaved edit:

- Sound records (areas 0..2): reach the stored sound at stock's next serialisation of it (a kit read `0e`, the
  unsaved-edit mirror, a SAVE): the matrix edit was seen in the next `0e` read on the DN2 [R W:matrix-edit.md §2.5].
  Whether such an edit alone (no stock parameter touched) survives a power cycle is **not measured** (question W1).
- INSERT and page 2 (areas 4, 5 page 2): `ins_edits` moves, so the working copy (record 128) is written 2 s after the
  last edit and survives a power cycle as stock's unsaved state does [R W:inserts.md "Saving"; fxp.c].
- Chorus TYPE: "a TYPE turn alone with no save after it is lost at power-off" [R W:inserts.md "The chorus send"]; a
  host edit is the same.
- Undo: Wishes' values have none (stock's undo covers CLEAR / PASTE only) [R W:live-control.md stage 15]; the stock
  records keep stock's own undo through `setValue` [R fxs.c].

## 8. Safety

- Ranges checked twice: statically in the MIDI task (status 2), against the current type / mode in the UI pass
  (reason 2). FREQ over 0x7F00, G over the type's top, LFO 4 ranges are clamped nowhere: refused.
- Writes only through the functions in §4; only the tags 0x0015, 0x0011, 0x0016 of the sound and 0x0101 of the playing
  kit; `wish_put` keeps every other field and section byte for byte [R W:wishes-record.md "Versioning", "Multitone's
  shared record"]. A locked record (unknown must-understand field) is refused (10), never re-spelled.
- MIDI tracks (1), records not yet read (9), ERASE MOD DATA (15 / status 6), a kit switch between request and turn
  (14), a DN2 list open (12), a pending PRESET preview (17): refused, nothing written.
- An insert pick does what the DN2's pick does: MIX 0 (no effect, no DSP cost until MIX moves), AUTO off, an FDN8 /
  XDLY instance or FULL; the voice budget counts it as the DN2's pick would [R W:inserts.md; fxs.c "VOICE BUDGET"].
- Nothing new on the DSP side: every value reaches it through the existing link words (inserts' packet, `fxp_words`,
  the frame) [R W:inserts.md "The values' way to the DSP"; fxpage.md]. The `stockout` step is untouched [I].

## 9. Rate: a host dragging a knob

- The app sends at most one SET per knob every 40 ms while dragging (25 a second) and always the final value on
  release [I: a UI pass is tens of ms; to be measured].
- The DN2 coalesces: a SET for a track/area/item already queued replaces the queued value; the older ticket ends
  with reason 16. So a drag never fills the queue; status 5 means the app waits one READ.
- Up to 4 applies a pass, one `wish_put` (or one setter) each.
- +Drive: cells are written only for a record stock serialises, 0.5 s after the last one queued [R W:wishes-record.md
  "How a sound keeps its record"]. If the app reads `0e` every 2 s during a drag, each read may make a new cell for the
  edited sound (content-addressed: every distinct record is a new cell) [I]; question W2.

## 10. What the app reads back, and how it confirms

- READ for the shown track when the page opens, after each NOTICE that names it, and once ~100 ms after a release.
- Confirmation: the SET reply's ticket, then READ's results list (reason 0 = applied; else show the reason by the
  knob and restore READ's value). While dragging, the app shows its own value and reconciles on release.
- Never GET (13) for live values (it refuses dirty records) and never the kit `0e` for these (it carries only the link)
  [R A:design/matrix-edit-command.md; protocol.md].
- App side: a new request type with its own allow-list (`wishmidi::wedit`, like `usbmode` and `live`, never
  `Request`); `wpages.rs` stays read-only on a DN2 whose READ answers status 2 [R A:crates/wishmidi/src/live.rs, wpages.rs].

## 11. Protocol number

LIVE STATUS reports `LC_PROTO` 18 on `claude/v2-next` [R W:csrc/livectl/live.c]. Proposed: **19** = 90 / 91 present,
and every 90 answer carries `ver 1` (question W4). The app asks only when proto >= 19 and still treats status 2 as
"not here".

## 12. Open questions

**For the User** (recommendation first):

- **U1. What "send FX type swap" covers.** A) both the FX 1/3 swaps and the send TYPEs with their page 2 (as above)
  (Recommended); B) the FX 1/3 swaps only; C) the send TYPEs only.
- **U2. REMOTE CONTROL.** A) not required, as 87 and 88 (Recommended); B) required (status 7 when OFF).
- **U3. A trig held on the DN2 while the app writes.** A) the app writes the sound's value, never a lock (Recommended);
  B) the app's write becomes the held steps' lock; C) refused while a trig is held.
- **U4. A DN2 list or preview open on the track.** A) refuse (reasons 12, 17), the DN2 keeps control (Recommended);
  B) apply and close the list (its NO would no longer restore); C) apply under it (its NO would undo the app's edit).
- **U5. One command or several.** A) one command 90 with areas, one push 91 (Recommended); B) one command per area
  (90..94); C) fold into 88 as new ops.
- **U6. Stock records (FX 1/3 amounts, Delay / Reverb TYPE).** A) also in 90 through `setValue`, so the editor needs
  only the MIDI link (Recommended); B) Overbridge `10 05` / `10 09` only (no firmware work, needs W5 answered for LONG).
- **U7. A notice on the DN2's screen when the app edits.** A) none, as LC_APP (Recommended); B) a short box (`lc_msg_local`).

**For wishes:**

- **W1. Does a record-only edit survive power-off without a SAVE?** A) measure on the DN2 in the first test (edit
  from the app, power-cycle, READ) (Recommended); B) have 90 also start stock's unsaved-edit mirror for that sound
  (needs that call found); C) accept it and say "SAVE to keep" in the app.
- **W2. +Drive cells while dragging.** A) count cells in the emulator: 100 SETs with a `0e` read every 2 s
  (Recommended); B) hold the record's re-spelling until 0.5 s after the last SET; C) no concern.
- **W3. ENV2 / LFO 4 redraw after a host write.** A) check the glass in the emulator with `smp_overlay_dirty` only
  (Recommended); B) add stock's view invalidate.
- **W4. Protocol signal.** A) LC_PROTO 19 plus `ver` (Recommended); B) `ver` only, the app probes for status 2.
- **W5. Reverb TYPE LONG through Overbridge `10 09`.** A) only matters with U6 = B: measure once in the emulator
  (Recommended); B) not needed (U6 = A).
- **W6. live-control.md's number table.** A) update it with 77..100 as in §3 when 90 lands (Recommended); B) leave it.

## 13. Test plan

**Emulator (one new gate step `wedit`, `scripts/emu_wishes_edit.py`, modelled on `emu_mx_edit.py` and
`emu_live_ctl14.py`; relevant steps only, no full gate per feature: it joins the 2.0 batch's single gate):**

1. Every frame through `link.c smp_rx`, not `we_rx` directly (the 77 lesson [R W:live-control.md "100 DEBUG LOG"]);
   READ on a build without 90 in the control run answers status 2.
2. Per area, the host's SET leaves exactly the state the DN2's own page leaves for the same end value, byte for byte:
   the sound's record (whole TLV), `ins.c`'s arrays and the inserts' packed words, `fxp_v` and `fxp_words`, the kit's
   record, the stock cells. FILTER 2 TYPE changes RES / G as `f2_sel_pick`; a swap to FILT sets the knob to 64.
3. Controls: the same value twice changes nothing (record hash and generation unchanged); a SET on track 2 leaves
   track 1 byte for byte.
4. Refusals, each with nothing written: MIDI track (1), out of the type's range (2), record not read (9), locked (10),
   a DN2 list open (12), stale generation (13), kit switched (14), ERASE (15), a preview pending (17); bad arguments
   (status 2); a full queue (status 5).
5. Coalescing: 20 SETs of one knob in one pass apply once, 19 tickets end with 16.
6. READ against the record and the arrays; NOTICE once per 200 ms at most, only while the lease runs, then silent.
7. With the cache model (`lockcache`): an edit, then a `0e` read carries the new link (lanezero's check with a host edit).
8. RAM guard as every step; cost: idle one compare (instructions counted), a drag of 25 SETs a second costs under the
   UI pass budget measured for a knob turn.
9. Screens: FLTR 3/4, AMP 2/2, MOD 4/4, FX 2/2, FX 1/3 and the Chorus page compared on the glass after a host SET
   with the same page after the panel's turn (W3).
10. +Drive cells counted during a drag with `0e` reads (W2).

**DN2 (after the batch's gate clears; Claude runs them with the app, the User listens):**

1. READ shows, per track, what the DN2's pages show (FILTER 2, ENV2 / LFO 4, FX 2/2, FX 1/3, the send TYPEs).
2. Drag FILTER 2 FREQ from the app with FLTR 3/4 on screen: the page follows, the sound follows, no UI lag.
3. FILTER 2 TYPE from the app while FILTER 2 SEL is open on that track: refused (12), the list untouched.
4. ENV2 RSET to OFF from the app: MOD 4/4 shows LFO 4; back to ON: ENV2 values intact.
5. INSERT TYPE TAPE from the app: MIX 0 (silent), MIX up: heard; a 9th FDN8: FULL in READ and on the page.
6. FX 1/3 swap FILT on A from the app: BR's knob 64, the dry; amount sweep through area 3.
7. Chorus JUNO, Reverb LONG from the app: the send pages show them.
8. No SAVE, power cycle: record which edits came back (answers W1); then SAVE and reload: all back.
9. The DN2's knob turned while the app's page is open: NOTICE arrives, the app follows within 0.5 s.
10. 30 s drag at 25 SETs a second: `wish_reentered` flat, UI pass time unchanged, cell count as predicted (W2).
11. USB unplugged mid-drag: nothing left queued; the DN2 works on; the app reconnects and READs.
