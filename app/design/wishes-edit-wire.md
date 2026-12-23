# Command 90 WISHES EDIT: the final wire (from wishes, 2026-12-17)

Sent by wishes' build agent ("wishes: command 90 final wire"). This supersedes the v1 in `wishes-edit-command.md`
where they differ: the places marked CHANGED differ from v1. Wishes' own full text: dn2-wishes
`docs/design/live-control/wishes-edit.md` on branch `claude/wedit`. Version 1, LC_PROTO 19.

## Frame
- Request: `F0 00 20 3C 7D 01 pack7(u16 seq [bit15=0], u8 90, u8 op, args) F7`.
- Reply: `pack7(u16 seq, 0xDA, u8 status, data)`. u16 values are big-endian.
- A build without command 90 answers status 2. Stock firmware gives no answer.

## Ops
- **0 READ** `u8 track` (0..15, or 255 for the active track). Answer: the 88 data bytes below.
  - Status 5 means the snapshot is being made: ask again after a UI pass. This happens on the first READ of a track, or after its generation moved (as 88's LIST does).
- **1 SET** `u8 track` (0..15, or 255 for active; any value for area 5), `u8 area`, `u8 item`, `u16 value`, `u8 base_gen` (0xFF = no check).
  - Answer: `ver 1, op 1, u8 ticket (1..255), u8 queued, u8 track` (track = 255 for area 5).
  - base_gen is the track gen (READ byte 3) for areas 0..4, and the kit gen (READ byte 4) for area 5.
  - The host's own run of SETs on one READ is not stale (as 88).
- **2 NOTICES** `u16 lease_s` (0 = off, 1..3600). Answer: `ver 1, op 2, u16 lease left, u8 on`.

## Areas and items
A value outside the item's static range gets status 2. A range that depends on the type or mode is checked when the
SET is applied, and a value outside it gets reason 2. Nothing is clamped.

**Area 0 FILTER 2** (WT_FLT2; item = the byte's index)

| item | name | range |
|---|---|---|
| 0 | TYPE | 0..11, applied as a FILTER 2 SEL pick: RES and G may take the new type's defaults |
| 1 | G | 0..127 static; at apply 0..f2_g_top[TYPE] (LP4: 0; LEGACY: 0..2) |
| 2, 4, 5, 7 | DRIV, ENV, MIX, RES | 0..127 |
| 10..14 | ATK, DEC, SUS, REL, DEL | 0..127 |
| 16, 17 | BASE, WDTH | 0..127 |
| 3 | KEY.T | 0..100 |
| 6, 15, 18 | PAR, RSET, BW.RT | 0..1 |
| 8 | FREQ | 0..0x7F00, the stored word (both bytes) |
| 9, 19, 20+ | — | status 2 |

**Area 1 ENV2 / LFO 4** (WT_MX_ENV; item = byte 0..7)
- Static ranges: items 0..5 0..127, item 6 0..2, item 7 0..127.
- **ENV2** (byte 6 < 2):

  | item | name | range |
  |---|---|---|
  | 0..4 | ATK, HOLD, DEC, SUS, REL | 0..127 |
  | 5 | MODE | 0..1 |
  | 6 | RSET | 0..2; 2 = ENV2 OFF, LFO 4 on |
  | 7 | H knob | 0..127; 64 = 0; stored as 127 − v |

- **LFO 4** (byte 6 = 2):

  | item | name | range |
  |---|---|---|
  | 0 | SPD | stock LFO1 record 75's range |
  | 1 | MULT | record 76's range |
  | 2 | FADE | record 77's range |
  | 3 | WAVE | record 79's range |
  | 4 | SPH (SLEW while WAVE = RND) | record 81's range (80's for SLEW) |
  | 5 | MODE | record 82's range |
  | 6 | RSET | 0..2; 0 or 1 = ENV2 again |
  | 7 | DEP knob | 0..127 |

  CHANGED: these ranges are the records' ranges, as LFO 4's page turns them, not fixed numbers.

**Area 2 FX 1/3 swap** (WT_FX1)
- Item: 0 = A (BR), 1 = B (OVER), 2 = C (SRR).
- Value: 0 = stock, or FUZZ 1, TAPE 2, FOLD 3, HARM 6, SUB 9, DIST 10, GATR 11, RING 12, RECT 14, FLNG 15, FILT 16.
- Static range 0..16. A value that is not offered now gets reason 2.
- FILT also sets the stock knob to 64, as the list does.

**Area 3 FX 1/3 amount**: item 0 = A (record 301), 1 = B (304), 2 = C (302); 0..127, through stock's setValue.

**Area 4 INSERT**: item = `slot << 4 | field`. Slot 0 only; slot 1 gets status 2.

| field | name | range and rules |
|---|---|---|
| 0 | TYPE | 0..16, must be listed (else status 2). Applied as an INSERT SEL pick: MIX 0, AUTO off, FDN8/XDLY instance or FULL. |
| 1..6 | K1..K6 | the type's STORED fields 0..5. The field must be on one of the type's pages (else 2). A switch takes only 0 or 127. |
| 7 | MIX | 0..127 |
| 8 | AUTO | 0..127 static. The type must have an AUTO. Only 0 or 127. |
| 9 | TAPE PGAIN | 32..95 static (CHANGED: below 32 is status 2). TAPE only, else 2. |
| 10..15 | — | status 2 |

**Area 5 KIT FX** (the track is ignored)

| item | name | values |
|---|---|---|
| 0 | Chorus TYPE | 0 STOCK, 1 JUNO |
| 1 | Delay TYPE | 0 XDLY, 1 STOCK |
| 2 | Reverb TYPE | 0 FDN8, 1 STOCK, 2 LONG |
| 9..12 | Delay page 2 B..E (SLEW, KNEE, WDTH, INPT) | 0..127 |
| 16..18 | Reverb page 2 A..C (DIFF, WDTH, FREZ) | 0..127 |

- CHANGED page 2 numbering: item = 8 + place for Delay page 2, 16 + place for Reverb page 2.
- Everything else gets status 2: 8 is stock's TIME; 13..15 and 19..23 are empty places.

## READ data (88 bytes)
CHANGED from v1's 89: v1's table summed to 87, and a flags byte is added.

| byte | content |
|---|---|
| 0 | ver 1 |
| 1 | op 0 |
| 2 | track |
| 3 | track gen (0..254) |
| 4 | kit gen (0..254) |
| 5 | flags: b0 WT_FLT2 present, b1 WT_MX_ENV present, b2 WT_FX1 present, b3 not editable, b4 record not read, b5 locked, b6 a DN2 list open on this track, b7 PRESET preview pending on it |
| 6 | queued |
| 7..22 | the last 8 {ticket, reason}, newest first |
| 23..42 | FILTER 2's 20 bytes as the page shows them. CHANGED: the field, or FILTER 2's defaults (OFF) when b0 = 0; never zeros. |
| 43..50 | ENV2/LFO 4's 8 bytes. CHANGED: the field, or stock's ENV2 defaults when b1 = 0. Byte 7 as stored (127 − knob). |
| 51..53 | swap picks A, B, C, as the frame has them |
| 54..56 | stock amounts A, B, C (0..127) |
| 57 | INSERT type |
| 58 | INSERT state: 0 OFF, 1 MIX 0 sent as OFF, 2 runs, 3 FULL |
| 59 | INSERT MIX |
| 60..65 | K1..K6 = stored fields 0..5 of the current type (0 for OFF) |
| 66 | AUTO (0 if none) |
| 67 | TAPE PGAIN |
| 68 | Chorus TYPE |
| 69 | Delay TYPE |
| 70 | Reverb TYPE |
| 71..78 | Delay page 2 places A..H |
| 79..86 | Reverb page 2 places A..H |
| 87 | flags2: b0 NOTICES on, b1 LFO 4 on |

## Status and reasons
**Status**: 0 ok (SET queued); 2 bad args; 5 ask again (the queue of 8 is full, or a READ snapshot is being made);
6 not now (ERASE MOD DATA). 7 is never sent.

**Reasons**:

| reason | meaning |
|---|---|
| 0 | done (a value equal to the current one is also done; nothing is written then) |
| 1 | MIDI track or no sound |
| 2 | not offered now |
| 9 | record not read |
| 10 | locked |
| 11 | record or table full |
| 12 | a DN2 list is open on that track (areas 0..4: MACHINE SEL / LIVE SELECT, FILTER 2 SEL, INSERT SEL, the FX 1/3 swap list) |
| 13 | stale gen |
| 14 | dropped (the kit changed) |
| 15 | not now (ERASE) |
| 16 | superseded (a newer SET of the same track, area and item took its queue place) |
| 17 | PRESET preview pending on that track (areas 0..3) |
| 18 | NEW: stock's setter could not be reached (no parameter set now); nothing written |

## Push 91 WISHES NOTICE (only while the NOTICES lease runs)
- Content: `u16 push seq` (live control's shared sequence), `0xDB`, `0`, `ver 1`, `u16 changed-track mask`, `u8 kit changed (0/1)`, `16 x u8 track gen`, `u8 kit gen` = 25 bytes.
- At most one per 200 ms, with the changes gathered.
- The first one after NOTICES is turned on names every track and the kit.

## Other rules
- LC_PROTO 19 means 90 and 91 are present.
- U3 A: a SET never writes a p-lock.
- No popup or message appears on the DN2.
- W2 advice from wishes: skip the app's periodic `0e` kit read while a drag runs, and read once after the release. A record cell is made per stock serialisation, not per SET.
