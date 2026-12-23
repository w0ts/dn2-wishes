# 88 MATRIX EDIT and 89 MATRIX NOTICE: a host edits the modulation routes

2026-12-17, for Wishes 2.0. Code: `csrc/matrix/mxedit.c` (the command), `csrc/matrix/routes.c` (the edits, shared with
the DEST popup and the routes popup), `csrc/inserts/ins.c` `ins_route_ok`. Tests: `test/test_mxedit_c.py` (the C on the
host), `tools/dn2tools/tests/test_mxedit.py` (the host's wire, `dn2tools.mxedit`, and the simulator's model,
`dn2tools.sim_matrix`). Gate step `mxedit` (`scripts/emu_mx_edit.py`).

## 1. Why

The User's Mac app (dn2-app) shows a track's modulation matrix and should edit it while the DN2 plays: add a route,
turn its depth, mute it, remove it. Only our five sources are edited (LFO1-3, ENV1, ENV2 / LFO 4); stock's MOD SETUP
entries are not.

## 2. The User's choices (2026-12-17)

1. REMOTE CONTROL is **not** required. Status 7 is never sent.
2. **One set of rules.** The popups' add / depth / mute / remove are now `routes.c`'s (`mxr_add`, `mxr_depth`, `mxr_turn`,
   `mxr_mute`, `mxr_remove`, `mxr_add_kind`, `mxr_dest_ok`); the DEST popup, the routes popup and command 88 call them.
   The routes popup now has the DEST popup's limits too: until now it checked only the LFO pool (11), so with an LFO's
   DEST in use it could make a 9th LFO route of the record, which the frame never hears (`matrix.c mx_lay` lays out 8).
3. Our five sources only.
4. A DN2 popup (DEST or routes) open on the edited track: the edit is refused (reason 12).
5. Whether the kit read (Overbridge `0e`) carries an edit before a SAVE was measured on the DN2 by the main session with
   dn2-app (2026-12-17, 13:07-13:17, the 2.0 build): **it does, within one read (2 s or less), with no SAVE.** Adding a
   first route changed the sound's stored LFO1 DEP byte (0x40 to 0x60) and its link; adding a record route changed the
   link (record length 0x10 to 0x18) in the next read. So stock re-serialises the sound (or our link reaches its mirror)
   soon after the edit. LIST stays the app's way to read the routes: it is the one that names them.
6. Built as designed (the stage-1 design), with the DEST popup's dead LFO4 branches (the old LFO4, records 324/329,
   removed 2026-11-29) taken out on the way.

## 3. The wire (v1)

Our family `F0 00 20 3C 7D 01`, the body packed 7 to 8, `u16 seq` (bit 15 MUST be 0: the transfer pause bit), `u8 88`,
`u8 op`, then the op's arguments. All u16 big-endian (as live control's). Reply: `u16 seq, u8 0xD8, u8 status, data`.

| op | args | answer |
|---|---|---|
| 0 LIST | `u8 track` (255: the active one) | the track's routes (below) |
| 1 ADD | `u8 track, u8 src, u8 dest, u16 depth, u8 base_gen` | queued: a ticket |
| 2 DEPTH | `u8 track, u8 src, u8 dest, u16 depth, u8 base_gen` | queued; depth 0x4000 removes the route |
| 3 MUTE | `u8 track, u8 src, u8 dest, u8 on, u8 base_gen` | queued |
| 4 REMOVE | `u8 track, u8 src, u8 dest, u8 base_gen` | queued |
| 5 NOTICES | `u16 lease_s` (0 off, 1..3600) | `ver, op, u16 lease_s, u8 on` |

- `src`: 0..2 LFO1-3, 3 ENV1 (the AMP envelope), 4 ENV2, or LFO 4 on a track whose ENV2 is OFF (LIST flags bit 0).
- `dest`: the record's code: 1..100 a sound slot (1..24 the LFOs' controls), 0xC0 + 7 j + i insert slot j's knob i,
  0xCF..0xDA FILTER 2's places, 0xDC SPREAD, 0xE0..0xE7 ENV2's (LFO 4's) knobs.
- `depth`: 0..0x7FFE, 0x4000 = none (the centre). ADD at 0x4000: status 2.
- A route is (`src`, `dest`), the first one found (an LFO's first route, then the record's order).
- `base_gen`: the track's generation from the LIST the host edits from; 0xFF: no check. A run of the host's own edits on
  one LIST keeps passing (the generation they moved is the host's own); any other change of the track makes it stale.

**Edit reply** (status 0): `ver 1, op, ticket (1..255, never 0), queued, track`. The edit is applied by the DN2's next UI
pass (four a pass at most); its result is LIST's (the last 8 tickets).

**LIST reply** (status 0; at most 131 data bytes, 135 with seq / cmd / status):

| bytes | |
|---|---|
| 0, 1 | version 1, op 0 |
| 2, 3 | track, generation (0..254; moves on any change of the track's routes, by anyone) |
| 4 | flags: bit 0 LFO 4 on, 1 not editable now (bits 2, 3, or a MIDI track), 2 the record not read yet, 3 locked, 4 a DN2 popup open on it, 5 converted (DEP is the LFOs' attenuverter), 6 NOTICES on |
| 5 | edits queued |
| 6, 7, 8, 9 | the LFO pool in use (of 11: the DESTs and the record's LFO routes), the record's LFO routes (8 heard), ENV1's (4), ENV2's (4) |
| 10..25 | the last 8 results, `{ticket, reason}`, newest first (ticket 0: none) |
| 26 | n |
| 27.. | n × `{src | 0x80 muted | 0x40 first route | 0x20 silent, dest, u16 depth}`: the first routes (LFO order), then the record's in its order |

"Silent" is a record route the frame does not lay out (`mx_lay`: past the 8 LFO routes or an envelope's 4 in record
order, muted ones counted, or a destination it does not take). Marks (a muted first route's) are not listed: the first
route is, with bit 0x80.

**Status**: 0 ok (an edit: queued), 2 bad arguments, 5 ask again (the queue of 8 is full, or LIST's snapshot of that
track is being made: ask again after a few ms), 6 not now (ERASE MOD DATA). 7 is never sent.

**Reasons** (results; `routes.h MXE_*`, never renumbered): 0 done, 1 a MIDI track (or no sound), 2 the destination is not
offered to this source, 3 an LFO control (only as that LFO's first route, and its DEST is in use), 4 ENV2 / LFO 4 into
its own knobs, 5 full (the LFO pool 11, 8 heard, an envelope's 4, the record's 16), 6 ADD: the route is there, 7 no such
route, 8 a first route into an LFO control cannot be muted, 9 the record is not read from the +Drive yet, 10 locked,
11 the record or the table is full, 12 a DN2 popup open on that track, 13 stale generation, 14 dropped (the kit changed
between the request and its turn: a project or kit switch), 15 not now (ERASE MOD DATA started).

**89 MATRIX NOTICE** (a push, only while NOTICES' lease runs): `u16 push seq` (live control's shared push sequence),
`0xD9, 0` (status), then `ver 1, u16 changed-track mask, 16 × u8 generation`. At most one each 200 ms, changes
gathered; the first one after NOTICES carries every track. Sent from the UI pass through live control's `lc_push` (its
USB room and transfer-descriptor checks); without room it waits for a later pass.

## 4. How it runs

- **MIDI task** (`link.c smp_rx` → `mxe_rx`): checks the ranges, queues an edit with the kit it was meant for, answers
  LIST from the UI pass's snapshot. It never reads a sound or the record (`wish_get` takes no lock).
- **UI pass** (`page.c wr_poll` → `mxe_poll`, before `mx_poll`, not during a sample transfer): applies up to four edits
  (each through `routes.c`, after the checks: the kit, ERASE, a popup on the track, the record readable, the generation,
  `mxr_dest_ok` for ADD), keeps each track's generation, makes the snapshot LIST asked for, sends the notice.
- What crosses between the two (the queue, the results, the snapshot) is copied with the interrupts off.
- **Generations**: a track's routes are its stock DEST and DEP cells (read every pass: 96 words) and its record (the
  routes, the LFOs' first depths, the read / locked / converted flags, LFO 4 on: hashed again only when `wish_edits` or
  the kit moved). Any difference moves the generation.
- **Idle**: generations are kept only while a host is active (a request in the last 10 s, or NOTICES' lease); otherwise
  `mxe_poll` is one compare. When a host comes back every track is looked at again: what changed meanwhile moves.
- The first route is stock's DEST and DEP, set through stock's `setValue` (`mxr_stock_set`) on the edited track, the
  active one or not (`emu_mx_edit.py` checks another track's).

## 5. The edits (routes.c, one set)

- **ADD**: an LFO whose DEST is free takes the route as its first route (DEST and its depth, any old mark dropped), if
  the slot is 1..100; else a record route at its end. Refused: the LFO pool (11), the record's LFO routes (8), an
  envelope's (4), the record's 16 (and its buffer); an LFO control (1..24) when the LFO's DEST is in use (it can only be
  a first route); ENV2 into 0xE0..0xE7.
- **DEPTH**: the first route's depth (`mxr_first_set`: the record's WT_MX_LFO on a converted sound, stock DEP on one not
  converted) or the record route's; 0x4000 removes.
- **MUTE**: a record route's MUTED bit; a first route's mark (DEST and DEP kept: a stock unit plays it). A record route at
  depth none is no route (7); a first route into an LFO control cannot be muted (8).
- **REMOVE** (and DEPTH to 0x4000) of a first route: `mxr_drop_first`: DEST 0, the first route's depth none
  (`mxr_first_set(NONE)`), then `mxr_settle` moves the LFO's next record route into 25..100 (muted ones as the mark)
  into DEST and its depth. On a sound **not converted** that depth is stock DEP: DEP goes to 0x4000 and then to the
  promoted route's depth. On a **converted** sound DEP is the LFO's attenuverter and is not touched; the stored DEP is
  written at SAVE as the first route's heard depth (`atten.c mxa_save`). The DN2 measurement of 2026-12-17 (DEP back to
  0x40 when the first route was deleted, the record route promoted at once) agrees with this when the promoted route's
  depth reads 0x40 in its high byte, or when the read caught the stored sound between the two writes of one pass; the
  promoted route's depth was not recorded, so which one is open (section 7).
- **Destinations offered** (`mxr_dest_ok`, for ADD): 1..24 an LFO's control from an LFO on stock's DEST list of that LFO,
  never its own; 25..100 a sound page's parameter (record page 0..15, the routes popup's rule) or one on the source's
  stock list (the DEST popup's); an insert knob its type routes (`ins.c ROUTE_OK`, MIX always); FILTER 2's 0xCF..0xDA (not
  TYPE 0xCE, retired, nor the pad 0xDB); SPREAD (the remote's always; the DN2 offers it with UNISON on); ENV2's knobs from
  any source but ENV2.

## 6. Cost and memory

About 600 bytes of `.data` (the queue 8 × 16, the snapshot 132, the generations and hashes 16 × 10). The UI pass, idle:
one compare. Active: 96 stock cells read and hashed a pass; the 16 records hashed again only after a record changed.

## 7. Open

- The DEP value after deleting a first route on the DN2 (section 5): which depth the promoted route had.
- Other tracks' link lanes changing on almost every `0e` read with nobody editing (the DN2 measurement): not from this
  command (nothing runs while no host is active). From code reading only, not measured: `table.c wish_save` writes a
  sound's link only when it holds the table's lock (`take()`); when the lock is busy (the UI pass or the +Drive writer
  inside the table) at the moment stock serialises a sound for the read, that sound's lane stays as stock wrote it
  (zeros), and the next read has the link again. Whether the lanes alternate between zero and the link would tell.
