# Envelope followers: FOL1 and FOL2 (2.2.0)

Two envelope followers a sound. Each one follows the level of one audio source (or several: CUST) and is a matrix
source: a route from FOL1 or FOL2 moves any destination a route from an LFO or an envelope can move. This is our own
re-implementation from the description in Overtone 2.3's README. No code, text or values were copied from it.

State: done on the ColdFire and in the emulator (the record field, the levels from the DSP's levels packet, the frame's
follower, the matrix sources, FOLLOW (the MOD key's page), the routes popup's FOL1 / FOL2 rows, the gate steps). Not
tried on the DN2 yet.

## What a follower does

- **SRC**: one of the shared source selector's 24 choices (`dnfw.srcsel.CHOICES`): OFF, T1..T16, MAIN, IN, CUST, USB,
  CHO, DEL, REV. CUST follows the loudest of a mask of the selector's 22 taps, set in the CUST picker
  (`csrc/srcsel/pick.c`).
- **ATK** (0..127): how fast it rises toward a louder level. **DEC** (0..127): how fast it falls toward a quieter one.
  Both are one-pole steps: 0 follows the level at once. Each 12 steps halve the speed. At 127 a step is 42/65536 of the
  distance, about 1,560 frames to rise 63 % (about 1 s at 1,500 frames a second [E]).
- **THR** (0..127): THR × 2^24 is taken off the level, so quiet parts give 0.
- The follower's value (1.31, 0..full scale) is what a route reads. Like ENV1's level, it has no attenuverter. A route's
  depth is applied as for ENV1 (not negated).

## The levels: the DSP's levels packet (no DSP change)

The SHARC program already measures every channel the mixer meters show (`program.py` `levels()`): each block, each
channel's peak, kept (the largest) until the levels packet takes them. The packet (`LV_MAGIC`, 25 units, 1.0 = 0x4000)
replaces every 4th idle packet (375 a second), but only while the ColdFire asks for it (`LV_WANT`). A follower uses
exactly those levels:

- `meter/mixer.c` `mix_poll` asks for the packet while a MIXER page is up **or a follower has a source** (`fol_want`,
  set by `fol_poll`). Asking costs what the mixer page already costs: those idle packets carry levels, not play
  positions.
- `mix_lvl_in` (link.c's call, in the TDM interrupt) hands each packet to `fol_lvl_in`, which makes the 22 taps
  (0..0x7FFF, a full-scale peak or louder 0x7FFF): T1..T16 the tracks' channels (units 0..15), MAIN the larger of the
  analog outputs and Overbridge / USB main (19, 20, 22, 23), IN the input (21), CHO / DEL / REV the send returns (18, 16,
  17: the return blocks from `LV_RET_B` by `LV_RET_STRIDE` are the delay's, the reverb's and the chorus's,
  `srcsel.RET_*`). **USB has no channel in the packet: it reads 0** (a 26th unit would be a DSP change).
- Then each follower's level: the loudest of its taps. To keep that the same work for any mask (every follower CUST
  included), each packet first makes, for each group of four taps, the loudest of each of its 16 subsets; a follower is
  then six lookups. 3,215 instructions a packet whatever the masks [M, emulator], about 1.2 M instructions a second.

Because the SHARC code does not change, the `stockout` step is bit identical by construction (followers on or off).

## Where it lives

| Part | Where |
|---|---|
| The record | the sound's wishes record, tag `WT_FOL` 0x001D: 15 bytes, version 1, then SRC ATK DEC THR M0 M1 M2 for FOL1 and FOL2 (M: CUST's 22-bit mask, low byte first). No field means both followers are OFF. A later version, a short field or a value out of range is read as OFF / 0 (`fol_poll`). Nothing was ever saved with the 9-byte layout of the first branch build. |
| The layout | `fol_poll` (each UI pass, from `wr_poll`), again whenever the kit or any record changes (`wish_edits`): each follower's settings, its taps' mask (`fol_mask_of`), `fol_want`; an OFF follower's level is cleared at once |
| The levels | `fol_lvl_in` (above): `fol_tap[22]`, then each follower's level `fol_x` |
| The frame | `fol_frame`, from `fol_pre`, which `hooks.S` mod_eval calls in place of `mod_eval_pre` (it calls `mod_eval_pre`, then `fol_frame`; `mod_eval_pre`'s hot pin had no room for a call), before stock's evaluator and `mx_eval`: 32 followers toward their levels, then each voice's row from its track (`VTRACK`) |
| The rows | `fol_rows`, 16 voices × 32 bytes (env_out's stride), FOL1 at +0 and FOL2 at +4 |
| The matrix | sources 5 and 6 (`MX_SRCS` 7). A route's source is a byte offset from the voice's env_out row, so FOL's offset is `fol_rows - env_out` (`src_of`). FOL routes use the LFO routes' pool (8 heard, 11 in the pool with the three first routes), so `mx_eval`'s cost and code do not change. |
| The editors | `routes.c` / `mxedit.c` / `routes_pop.c`: `MXR_POOLED` counts FOL routes in the LFOs' pool. A FOL route always goes in the record, never into an LFO's controls (1..24). The routes popup has FOL1 and FOL2 as rows 11 and 12, after MOD SETUP's six (so every row before keeps its number), counted in the LFOs' pool, one-way bars as ENV1's. |
| The page | FOLLOW (`csrc/follow/page.c`), below |
| The host model | `dnfw.follow` (`step`, `coef`, `mask_of`, `taps_of`, `level_of`, `encode` / `decode`) |

Old projects load unchanged: a sound without the field has both followers OFF. A build before 2.2.0 skips sources 5
and 6 (`src >= MX_SRCS`), so a project saved with FOL routes plays on it without them. Total Recall carries the field
with the rest of the sound's record.

## FOLLOW, the page

The MOD key's last page on every sound track: MOD (4/4), or MOD (5/5) when the track's LFO 4 is on (LFO 4's page is then
MOD (4/5)). `csrc/matrix/l4mod.c` keeps the MOD view's page list ours on every sound track ({4, 5, 6, 6}, or {4, 5, 6,
6, 6}); both extra pages are drawn over LFO3's, as LFO 4's always was. Stock steps, wraps, numbers and dots the pages.

    A SRC1  B ATK1  C DEC1  D THR1     FOL1
    E SRC2  F ATK2  G DEC2  H THR2     FOL2

- SRC moves a choice a detent (its word in the value's place); ATK, DEC, THR are dials, 0..127 at our knobs' rate.
- SRC at CUST: its knob pushed and let go with no turn opens the CUST picker on that follower's mask.
- Every change goes into the sound's record at once (saved, copied and loaded with the sound). Not lockable and not
  destinations: a held trig changes nothing here.
- NO goes back to LFO3's page (MOD 3/n), as on LFO 4's. Every knob and knob push is ours while the page is up (LFO3's
  page is under it); the page keys and the arrows stay stock's.

## Cost

- `fol_frame`: 1,137 instructions a frame with no follower set, 1,107 with every follower on [M, emulator]: the same
  work whatever is set (an OFF follower's level is 0).
- `fol_lvl_in`: 3,215 instructions a packet, whatever the masks [M, emulator], 375 packets a second while asked.
- `mx_eval`: unchanged. A FOL route takes an LFO route's place in the table. Its source is in DDR (`fol_rows` is in the
  code's BSS), not in on-chip SRAM like env_out, so one such route may cost a few cycles more than an LFO route [E,
  not measured on the DN2]. If the frame guard needs it, `fol_rows` can move into the SRAM pool next to env_out.
- UI pass: `fol_poll` runs only when the kit or a record changed: 16 × `wish_get`.

## Gate

`follow` (`scripts/emu_follow.py`, ship_gate step 6m2d5c), the build's own code:

- `exact`: FOL1 / FOL2 routes and a follower field in every sound (every SRC choice, CUST masks too); each frame a levels
  packet's units go through the build's `fol_lvl_in`, then the evaluator call. Every frame: each follower equals
  `dnfw.follow`'s model, each voice's row its track's two values, each routed cell the matrix's route of that value; a
  track with routes but no field adds nothing.
- `packet`: the same, the levels coming as the DSP sends them, a packet every 4th frame through `mix_lvl_in` (link.c's
  call): each packet's taps as `dnfw.follow.taps_of`, `fol_want` set.
- `cost`: `fol_frame` the same with every follower on as with none, under 2,500; `fol_lvl_in` the same for any masks,
  under 4,000.
- Negative controls, each must FAIL: `--control` (the model reads FOL1's taps one tap off) and `--no-feed` (no packet:
  nothing may move).

`lfo4page` (`scripts/emu_lfo4_page.py`): the MOD key's page lists with FOLLOW, and its `follow` scenario: FOLLOW is MOD
(4/4) without LFO 4 and 5/5 with it, drawn, A / B / F write the field and nothing else of the sound, CUST's push opens the
picker, NO goes back to LFO3's page.

Host tests: `test/test_follow.py` (fol.c against the model: the field, the masks, the packet's taps, the frame),
`test/test_mixmeter.py` (each packet goes on to the followers; `fol_want` asks the levels), `test/test_matrix_c.py`,
`test/test_mxedit_c.py`.

## Still to do

1. USB as a follower's source: the levels packet has no USB input channel (a DSP change: a 26th unit).
2. Try it on the DN2.
