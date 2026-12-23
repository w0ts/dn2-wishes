# Wide machines with 5 pages / 40 knobs (Wishes 2.0)

Stage 1 (sections 1-8) was the design before the work; stage 2 (section 9) is what was built and measured.

The User, 2026-12-20: in 2.0. Why: TERRAIN (terrain-dn2's `em/terreno` 3.3.1, lampised on `claude/lampise`) has 40
parameters on 5 pages, one for each machine frame slot 25..64 (its DSP reads the slot words directly). Today a class 3 / 4
description holds 32 knobs on 4 pages. Tags: [M] measured or read in the code / the stock 1.12 image this session,
[I] inferred, not run.

## 1. Where the limits are: all in Wishes, nothing in Multitone [M]

| limit | place |
|---|---|
| 32 knobs, 4 pages, 856 B | `src/dnfw/waverider/lampdesc.py` `KNOBS3_MAX`, `PAGES3_MAX`, `BYTES3_MAX`; `csrc/sampler/lamps.c` `DESC3_KNOBS` (`desc3_bad`); `MACH_DESC3_BYTES` (cpage.py); `src/dnfw/waverider/lamp.py` `DESC3_BYTES` (the Python intake); `test/test_lampdesc3.py` |
| page 5 not drawn | `csrc/msel/mgenie.c` `mg3_page` (`page > 3`), `mg3_desc[MG3_ALL][4][11]` |
| records a knob may name | `lampdesc.MACHINE_RECORDS` (25 WaveTone + 15 FM Tone), lamps.c `knob3_bad` bitmaps `MACH_REC3_LO/HI` (ids 208..271 only) |
| records a wide type owns | `src/dnfw/waverider/coldfire.py` `slot_shim` (param_set_slot_to_id) and `canon_valid` (the "is this record mine" test) |

The lamp file format (`WLMP`), the entry table, the class 4 wide word and the owner numbers do not change. The
Multitone submodule has no lamp or description code (searched: no `WLMP`, `WDSC`, class 3); Multitone's registry only
gives owner numbers. **No new Multitone stage 1, no flash-layout change.** The change is base (guest) code and the
Python packers.

## 2. The FM Tone slot shim already exists for wide types [M]

The FM Tone note in plugins.md ("needs the base's slot shim, page work") was out of date (fixed in stage 2). Since 122c7a92 (2026-12-18), `slot_shim` and `canon_valid` treat
the wide runtime types 64..95 like RIFT's types: slots 50..64 resolve to FM Tone's records 208..211 and 227..237
(`_rift_test` covers `RIFT_TYPES` and `WIDE_SLOTS`). `page.c wr_names` already labels FM Tone records for any class 3
machine. A wide knob on 227 can be saved, loaded and p-locked through the same code RIFT uses, and RIFT was tested on the
DN2. No emulator check yet turns a wide machine's knob on an FM Tone record (widesel turns A and B, both WaveTone).

## 3. The real problem is record ranges, not record count [M]

There are exactly 40 records for 40 slots, but stock clamps each record to its own range. From the 1.12 parameter
table (0x401f83d8):

- full 0..0x7f00 (or 0x7ffe): WaveTone 241 245 252..258 260..262 (12), FM Tone 227..237 208..211 (15): **27**
- narrower: 238 242 (0x400..0x7c00), 239 243 (..0x7800), 240 244 246 250 (..0x6400): 8
- almost no range: **247 TBL1 0..1, 251 TBL2 0..1, 248 MOD 0..3, 249 RSET 0..2, 259 TYPE 0..2** (slots 27, 33, 37, 39, 46)

TERRAIN needs 34 full-range parameters, 3 tunes (0x400..0x7c00), BANK 0..7 and WAVX/WAVY 0..3. On today's records it
gets **at most 36 of 40** (only 248 can hold a WAV; no TERRAIN parameter has 2 or 3 values), and several more lose
part of their range. **Widening the format alone does not fit TERRAIN.**

## 4. Proposal: a slot -> record map for wide types (base, ColdFire) [M for the table, I for the cost]

Each frame slot has a record in every stock machine. For wide types only, `slot_shim` answers each slot from a fixed
40-entry table (the machine whose record covers the slot best), and `canon_valid` accepts that table's records. RIFT's
types keep today's map. Proposed table: WaveTone where its record is full or fits (25 TUN1 keeps TERRAIN's tune range,
26, 30, 34, 36, 38, 40..45, 47..49), FM Tone on 50..64 (today's) and on the narrow slots below:

| slot | WaveTone today | wide record |
|---|---|---|
| 27 | 247 TBL1 0..1 | FM Drum 265 SDEP 0..0x7f00 |
| 28 | 246 OFS1 ..0x6400 | FM Drum 270 FOLD 0..0x7f00 |
| 29 | 240 PD1 ..0x6400 | Swarmer 295 0..0x7f00 (FM Tone's and FM Drum's are narrow) |
| 31 | 242 TUN2 ..0x7c00 | FM Tone 206 DTUN 0..0x7f00 |
| 32 | 243 WAV2 ..0x7800 | FM Tone 207 FDBK 0..0x7f00 |
| 33 | 251 TBL2 0..1 | FM Drum 271 0..0x7f00 |
| 35 | 244 PD2 ..0x6400 | FM Tone 212 0..0x7f00 |
| 37 | 248 MOD 0..3 | FM Tone 214 0..0x7f00 |
| 39 | 249 RSET 0..2 | FM Tone 216 0..0x7f00 |
| 46 | 259 TYPE 0..2 | FM Tone 223 0..0x7f00 |

With it, all 40 TERRAIN parameters sit on their own slots at full range, so the lampise shim needs no remapping.
`MACHINE_RECORDS` for class 4 becomes the table's 40 records. The record bitmap in `knob3_bad` must reach id 300.
`page.c`'s FM-record labels widen to the borrowed records. To check during the work: each borrowed record's
modulation mask (FM Tone 235..237 are 0: no LFO destination) and its stock value format on the grid.

## 5. The pages: stock steps and draws any count [M, static; the emulator check comes first in the work]

- The SYN page setter (0x400168c8) clamps the page (view +144, a long) to `count - 1`, with no other limit. The count
  comes from `wr_count` -> `mg3_npages` (the description's pages byte).
- The page dots (0x4006598a) loop over `count`, spaced and centred on y 30, at x 126. 5 dots fit the 64-row screen.
  The title " (n/m)" is stock's.
- Ours: `mg3_page` allows page 4 and `mg3_desc` becomes `[5][11]`. `[SYN]` and FUNC+SYN go through the same setter.
  First check of the work: an emulator run on a 5-page description, SYN pressed 6 times (pages 1..5 then 1), the dots
  photographed.

## 6. Old lamps and sounds [M by reading]

- The limits only grow: every ≤32-knob description stays valid as it is (pages = ceil(n / 8) still holds). RIFT's
  descriptions and pages (its own drawing, RIFT types only) do not change.
- Wishes 2.0 is not released, so no shipped lamp uses the swapped records. lampise's PLUCK uses 241, 253..258 and 260:
  no change. The test lamp `pack-widetest` puts CONTOUR's description on wide machines, and CONTOUR's records may
  include swapped ones (240, 244, 246, 250, 251…). Its page must be checked against the table, or given its own records.
- Sounds: one sound has one machine. When a track changes machine, rec.c resets each class 3 knob's record to its
  default (as for RIFT). A wide sound saved before this change with a knob on a swapped record would read that slot's
  new record. Only test sounds exist.
- p-locks and LFO routes store the record id. A borrowed FM Drum or Swarmer record behaves like RIFT's FM Tone
  records: the lock stays with the record when the machine changes.

## 7. Size, CPU, room [I, not built]

- Description: 856 -> 936 B at most (24 + 10 x 40 + 8 x 64). `DESC3_POOL` (24 KiB) unchanged. A full pool already
  refuses the extra descriptions one by one (`W_DESC`), as today.
- RAM: `mg3_desc` +44 B for each class 3 type, 44 types: about +1.9 KiB of .data. Alternative: one shared `[5][11]`
  for the active machine (the title is already shared), which saves about 6 KiB. ColdFire room not measured yet.
- Code: the shim table (40 B) and a lookup in `slot_shim` and `canon_valid` (a few instructions, wide types only).
  No change to the audio interrupt or the DSP.
- Checks in the work: test_lampdesc3, the lamp intake test, widesel extended (a knob on 227, on 265, page 5, SAVE /
  LOAD / p-lock of a borrowed record), the RIFT steps (shim unchanged for them). Relevant steps only, no full gate (the
  2.0 batch's single gate covers it).

## 8. Decisions waiting

1. Take the slot -> record map (section 4) as part of the 40-knob work. Without it TERRAIN fits only 36 parameters.
2. Which machine borrows slot 29 (Swarmer 295, or keep PD1 0..0x6400).
3. `mg3_desc`: widen it for each type, or share one for the active machine.

## 9. Stage 2: built (2026-12-20, branch claude/wide40) [M unless marked]

Decisions (the coordinator, for the User's goal "TERRAIN with all 40 knobs"): the map is in; slot 29 borrows Swarmer 295;
`mg3_desc` is ONE `[5][11]` for the active machine (mg3_page already read `act_type()`, never its argument; nothing found
that the shared copy breaks: widesel, riftpick and obmachine pass on it).

**Limits.** A class 3 / 4 description: 1..40 knobs, pages = ceil(n / 8) = 1..5, 936 B at most (`lampdesc KNOBS3_MAX`,
`PAGES3_MAX`, `BYTES3_MAX`; lamps.c `DESC3_KNOBS` from cpage's `MACH_DESC3_KNOBS`; lamp.py `DESC3_BYTES`). A wide
machine's (class 4) knobs name only its own 40 records (`lampdesc.WIDE_RECORDS`, lamps.c `MACH_WREC0..2`, bits from
206); every other type keeps `MACHINE_RECORDS`.

**The map** (`dnfw.engines.machines WIDE_RECORD_MAP`, slot -> record; FM TONE 0, WAVETONE 1, FM DRUM 2, SWARMER 3).
Against the stage-1 table, slots 26 and 34 are swapped too (WaveTone's 239 ..0x7800 and 250 ..0x6400 were narrow):

| slot | rec | slot | rec | slot | rec | slot | rec |
|---|---|---|---|---|---|---|---|
| 25 | 238 WT TUN1 (0x400..0x7c00) | 35 | 212 FM | 45 | 258 WT | 55 | 232 FM |
| 26 | 264 FD STIM | 36 | 245 WT | 46 | 223 FM | 56 | 233 FM |
| 27 | 265 FD SDEP | 37 | 214 FM | 47 | 260 WT | 57 | 234 FM |
| 28 | 270 FD FOLD | 38 | 252 WT | 48 | 261 WT | 58 | 208 FM |
| 29 | 295 SW MIX | 39 | 216 FM | 49 | 262 WT | 59 | 209 FM |
| 30 | 241 WT | 40 | 253 WT | 50 | 227 FM | 60 | 210 FM |
| 31 | 206 FM | 41 | 254 WT | 51 | 228 FM | 61 | 211 FM |
| 32 | 207 FM | 42 | 255 WT | 52 | 229 FM | 62 | 235 FM |
| 33 | 271 FD DEC A | 43 | 256 WT | 53 | 230 FM | 63 | 236 FM |
| 34 | 272 FD END | 44 | 257 WT | 54 | 231 FM | 64 | 237 FM |

All 0..0x7f00 (208..211 0..0x7ffe) but slot 25. The borrowed records' modulation mask is 0x1e00 (LFO destinations),
as WaveTone's; 235..237 have 0 (no LFO destination: unchanged, they were FM Tone's before). Their value formats (stock's
formatter, what the page shows): 206, 212, 214, 216, 223, 265, 295 "%d"; 207, 227..234 -64..63; 264 "%d.%02d"; 270
"v.00"; 271, 272 "%d.%01d"; 208..211 FM Tone's ratio offsets. **`top` is not enforced on a wide machine**: a turn writes
the record's whole range; `top` only sets the default at a machine change (rec.c `mg3_word`). A lamp whose DSP wants a
narrower range (TERRAIN's BANK 0..7, WAVX / WAVY 0..3, the tunes) scales or clamps it itself.

**Code.** `coldfire.py`: `slot_shim` answers a wide type's slots 25..64 from `wide_slot_mach` (40 B), `canon_valid` owns a
wide type's 40 records from `wide_rec_mach` (90 B, -1 for every other record); RIFT's types keep their path. `msel.py`
labels the borrowed records (page.c `wr_names`). `page.c rift_steps`: on a wide machine with its description, 208..211
and FM DRUM's fine 264, 270, 271, 272 turn as record 257 (6 counts moved them 6/256 before; measured by the new check).
`dn2lamps.py pack-widetest` and `emu_ob_machine.py` move RIFT pages onto wide machines by slot (`lampdesc.knobs_on_wide`).

**The emulator check** `scripts/emu_wide40.py` (gate step `wide40`), on the build's own snapshot: SYN pressed 6 times
walks pages 1..5 then 1, 2 (knob A moves slot 25 + 8 x page each time), 5 dots at x 126, the page's a 3 x 3 block,
title " (5/5)" on page 5 (pictures beside its JSON); each of the 40 knobs moves its own slot by 2 whole units (the tune
up and down) and no other; every slot given its own value, SAVE then LOAD on a track that was on ANALOG 2: the wide
machine with all 40 words, none clamped, and SAVE gives the same 359 bytes; a p-lock on each borrowed record and on 227
and 208: the lock on the knob's record, the sound's word unmoved. 31 s, peak 1.9 GiB (1 CPU, the script alone).

**Room.** The C image ends at 0x46ae8994, before 0x46aea504: 7,024 B less (the shared `mg3_desc`; text +76 B, rodata
+46 B), 30,316 B left below the MD graphics (0x46af0000). The machines chunk's code ends at 0x4670fa58 (+166 B), 1,448 B
left before 0x46710000.
