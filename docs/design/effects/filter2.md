# FILTER 2 (stage 3, in progress)

**2026-11-26 (the User: "the same as filter 1, plus OFF"; worktrees/f2same-design/DESIGN.md). The ColdFire half**
(`csrc/filter2/f2.c` values, field, words; `f2_page.c` the pages; `f2.h`):

| piece | what |
|---|---|
| TYPE | 0 OFF, 1..6 filter 1's types 0..5 (MULTI-MODE, LOWPASS 4, EQUALIZER, COMB -, LEGACY LP/HP, COMB +), 7..11 filter 1's ANALOG types 7..11 (`dnfw.filter2.design.cf_type`). G is the type's third knob (MULTI-MODE TYPE, EQUALIZER Q, the combs' LPF, LEGACY's TYPE 0..2, ANALOG's MODE; LOWPASS 4 none); RES is RESO / GAIN / FDBK by type. Every value is filter 1's record value >> 8; KEY.T 0..100 % as filter 1's. |
| FILTER 2 SEL | 12 rows (LEGACY LP/HP dropped and back the same day, 2026-11-26): OFF, then filter 1's types with filter 1's names and icons in filter 1's list order (`msel.f2_rows`: stock's MULTI-MODE, LOWPASS 4, LEGACY LP/HP, COMB -, COMB +, EQUALIZER, then the ANALOG ones). A pick writes TYPE; when the new type's RES or G means something else than the old type's (EQUALIZER's GAIN 64, the combs' LPF 127, LEGACY's TYPE 0..2), they take the new type's defaults; FREQ and the rest are kept. The FLT2 popup lists the same rows. |
| FILTER 2 OFF: 2 pages | (the User, 2026-12-11: "can we have only 2 pages when filter 2 is off ?") With FILTER 2 OFF on the track (TYPE 0) the FLTR page is stock's alone: 1/2 and 2/2, stock's two dots and titles, [FLTR] 2/2 -> 1/2 and DOWN on 2/2 as stock's (`f2_page.c f2_pages`, `f2_fltr_ours`, `f2_dots`). FILTER 2 is picked as before with RIGHT (FILTER 2 SEL); with a type, 1/4 .. 4/4 as below. Picked OFF on 3/4 or 4/4 (the FLT2 list, once it has closed: `msel.c msel_fp_open`): ours closes, stock's 2/2 shows as "(2/2)". Gate steps: `f2page` 0 and 12, `pagedots` (FLTR walked with 2 and with 4). |
| the pages | FLTR 3/4 = filter 1's FLTR 1/2 for the type, 4/4 = its 2/2, drawn by stock's own cell widget (the FLTR view's +180) with stock's record ids and FILTER 2's values, then stock's envelope drawing (`0x400654AC`), the type's response curve as stock's switch at `0x4006ECA8` (ANALOG: Multi-Mode's, as filter 1's ANALOG page), on 4/4 the BASE / WDTH band (`0x400665DC`). The title bar's icon on 3/4 and 4/4 is FILTER 2's type's (2026-11-26: `f2_page.c f2_title_type`, `ins.c ins_title_icon` kind 4, `msel_icon_of`; f2page check 11). While they draw, `f2_field_drawn` makes `page.c wr_cell` skip every hook (filter 1's ANALOG MODE, the lists, the routes popup's places, the moving lines), and `page.c wr_flt_as` gives the records FILTER 2's type's names and value texts (an ANALOG type's MODE; else stock's, also when filter 1 is ANALOG). An ANALOG type's 3/4 C and D are empty (2026-12-20, the User: one ANALOG filter; FRQ2 RES2, its second filter's, were there); filter 1's stock FLTR page keeps SUS REL there, read by nothing on an ANALOG type. MOD2's place (record 44, stock's DEL) is DEL on every type since, filter 1's FLTR 2/4 A and FILTER 2's 4/4 A, each its own filter's envelope delay (the ANALOG envelope waits stock's delay table's samples before its attack). 4/4's B is empty and C is DRIV (a plain dial): stock's empty places. **(2026-12-20, the User) ROUT and MIX are on stock's FLTR 2/4, B and C, while FILTER 2 is on (TYPE != 0; OFF: stock's empty places, the two-page FLTR as before)**: B = ROUT, FILTER 2's PAR byte (WT_FLT2 byte 6, `V_PAR`; a turn right PARALLEL, left SERIAL; drawn as a choice box SER / PAR, label ROUT: the full words do not fit), C = MIX, FILTER 2's MIX (byte 5, `V_MIX`, kind `K_MIX`, 0..127, locks as FILTER 2's knobs: matrix destination `0xCE + 7`). Neither is a stock record: `f2_page.c stock2_draw` draws them over stock's page and `stock2_turn` takes encoders B and C there. FUNC held on 3/4: A is DEL (stock's FLTR 1/2 does the same). A turned knob shows its record's own value text in its label place. Gate step `f2page`: for each of filter 1's types FLTR 3/4 and 4/4 equal stock's FLTR 1/4 and 2/4 pixel for pixel with the same values (but 4/4's B and C, and on the ANALOG type 3/4's C D); stock's 2/4 B (ROUT) and C (MIX) turned with FILTER 2 on. |
| storage | WT_FLT2 20 bytes: TYPE G DRIV KEY.T ENV MIX PAR RES FREQhi FREQlo ATK DEC SUS REL DEL RSET BASE WDTH BW.RT VERSION (3 since 2026-12-20, 2 before) (the 16 before with TYPE in MODL's place, G in MODE's). **(2026-12-20, the User: "Reset DEL to 0 on load") a version 2 field of an ANALOG type had its second filter's MOD2 in DEL's place: `f2.c get_len` reads it with DEL 0 and version 3, and `f2_poll` writes it once (counted in `f2_converts`); a version 2 field of another type keeps its DEL (version 3 when next written). Filter 1 has no version of its own: a sound whose filter 1 is an ANALOG type (sound+0xDF 7..11) and whose wishes record has no `WT_A1F` field (0x001B, 1 byte, version 1) is an older build's: `f2.c a1f_poll` (one track a UI pass) sets its DEL (record 44, value slot 70) to 0 through stock's setter and writes the mark (`f2_a1f_dels` counts the resets); `msel.c flt_commit` marks a sound committed to an ANALOG type, so a DEL set in this build is never reset. Gate step `f2page` section 9b.** Old fields convert once (`f2.c convert`, written as 20 bytes by `f2_poll`): MODL 1..5 -> TYPE 6 + MODL (filter 1's ANALOG machine: one A2 filter with filter 1's ANALOG envelope; two in series 2026-11-26 .. 2026-12-20); MODE m -> G 13 38 64 89 114; KEY.T k -> min(100, round(200 k / 127)) (**above 63 clamped** to filter 1's 1x); ENV e -> 64 + round((e - 64) x 128 / 126); FREQ RES DRIV MIX PAR ATK DEC RSET kept; SUS REL DEL set to 127, 0, 0 on an ANALOG type (its second filter's FRQ2 RES2 MOD2 until 2026-12-20, read by nothing since); BASE 0, WDTH 127, BW.RT PRE. A 10-byte field first takes filter 1's envelope (as before). No field = OFF. An older build reads a 20-byte field's first 16 bytes (TYPE as a MODL clamped to 5). |
| locks, routes | Kind 0 TYPE (MODL's id 218 / 0xCE) stays retired. Kind 1 is G (MODE's lock id 219, head 0x63, destination 0xCF, revived; clamped per type at the frame): a MODE lock or route of a build before 2026-11-25 is heard again, as G. BASE, WDTH, BW.RT, RSET, PAR are the track's: no lock, no route (no new ids). B's push is SER / PAR, so MIX has no routes popup on its page (its routes still sound). |
| the words | design.pack_slot: 4 a slot (w0 FREQ RES G RSET BW.RT, w1 ENV KEY.T DRIV MIX TYPE, w2 ATK DEC SUS REL, w3 DEL BASE WDTH) at `design.slots_off` (64 words), the header (MAGIC 'F4' \| counter, ON \| PAR) at the READY page + 0x130. `link.c` sends the slots' packet first, then the header's, on a change (every 2 periods at most, every 4 during a sample job, the heal every 2 s while a voice is ON). |
| VOICE BUDGET | `load_f2[TYPE]` a voice slot (dnfw.load table "f2", 12 rows: 2026-12-09, issue #7, every TYPE measured as FILTER 2 itself in the SHARC runner, `scripts/sharc_f2_cost.py` -> `scripts/dsp_cost_fx.py F2_RUNNER`, the dearer of steady and note block, PAR RES 127 DRIV 127: 5,236..6,930 the stock types, 8,194..12,816 the ANALOG ones, x 1.15) **(2026-12-21, the 2.0 release: measured again on the 2.0 tree with FILTER 2's units LIVE, `sharc_f2_cost.py` loader.preloaded; the 2026-12-20 rows of 7..11 had been derived, and every row was 44..90 a slot under the build's cost: now 6,652..8,065 the stock and the four lighter ANALOG types, SVF 12,759, with the margin; SVF at LP24 runs two SVF stages, as filter 1's)** and `LOAD_F2_ON` once while a track has FILTER 2 ON (584 a block measured; 3,543 before, the envelopes' part counted twice). An ON slot costs the same with no note (measured: DIOD 9,302 / 9,301), so `csrc/load/load.c` prices it on every slot of the track, quiet ones too, and on top of the DSP's measure of a voice (which never holds it); a voice released for a heavy note frees its voice, not its FILTER 2. A stock machine's note still never steals (2026-11-23). |

**2026-11-25 (the User: "FILTER 2 like filter 1", design `worktrees/f2like1-scratch/design.md`, branch
`claude/f2like1`).** FILTER 2 is picked and edited as stock's filter 1 is; the tables below describe the build before
it where they differ, and this section what changed:

| piece | what |
|---|---|
| FILTER 2 SEL | MACHINE SEL's third page (`csrc/msel/msel.c f2s_*`, drawn by MACHINE SEL's own code): RIGHT on the filter page opens it, LEFT goes back, FUNC + SYN cycles the three pages. 26 rows: OFF, then SVF LADDER OTA DIODE MS-20 each in LP12 LP24 BP HP NOTCH (`dnfw.waverider.msel.f2_rows`; row = 1 + 5 (MODL - 1) + MODE). A pick writes MODL and MODE only (`f2.c f2_sel_pick`): the other values stay. YES: a new row picked, the list stays; the same row: MACHINE SEL closes through stock's YES. LIVE SELECT as MACHINE SEL's; its NO puts the FILTER 2 field back too. FUNC + turn G on FILTER 2's pages: the same list as a popup, `FLT2`. |
| the pages | FLTR 3/4: A ATK B DEC C SUS D REL / E FREQ F RES G DRIV H ENV; FLTR 4/4: A DEL B - C - D KEY.T / E MIX F - G ROUT (SER / PAR) H RSET (OFF / ON). Stock's pages show as 1/4 and 2/4. [FLTR] steps 1/4 -> 2/4 -> 3/4 -> 4/4 -> 1/4; DOWN 2/4 -> 3/4 -> 4/4, UP back. No MODL / MODE knobs. |
| the envelope | One a slot on the DSP (`f2.asm`, dnfw.filter2.program `_envs`), stepped every block for every slot whatever its ON bit, whenever the ColdFire's words carry the MAGIC (so also with every slot OFF: measured 2026-11-29 in the SHARC runner, wr_f2's span 1,820 a block with MAGIC and no ON bit against 111 with no words, 1,709 for the 16 envelopes; kept so by the User's decision, 2026-11-29), from stock's own filter-envelope trigger (+38) and gate-off (+40) masks. Its law is stock's filter envelope's, read in section 7 (the step 0xb80896 and its four stage handlers: delay counted in samples, a linear attack, an exponential decay to SUS and release, RSET from 0), with stock's own tables in L1 (`design.T_ATK` 0x26AD80, `T_CO` 0x26AF80, `T_DEL` 0x26B180), read where stock keeps them: no table bytes of ours, the same float operations, bit for bit (gate step `f2env`: 3 runs x 90 blocks x 16 slots, level and stage equal to stock's every block). One of stock's ways, measured in the runner and kept: a frame's trigger and gate off are taken a block after the frame reaches the DSP. **(2026-12-25) With DEL 0 FILTER 2's ATK had no effect until now** (the attack was the whole step at once): copied from the runner, which wrote stock's one-word store of the stage at a trigger (`0xb808b3`) as two words, the second over ATK (`sharc_dn2_fixups` G20). Stock's code uses ATK from the trigger on, and so does FILTER 2 now; not heard on the DN2 yet. The cutoff's ENV depth now moves FILTER 2's own envelope. |
| storage | WT_FLT2 16 bytes: the 10 before, then ATK DEC SUS REL DEL RSET. A 10-byte field reads with the sound's filter 1 envelope (its value slots 70..75) and is written once as 16 bytes (`f2_poll`). An older build reads a 16-byte field as none (FILTER 2 OFF). |
| locks, routes | 13 lock kinds (ids 218..230, heads 0x62..0x6E; MODL / MODE retired: never set, ignored at the trig); the lock list's tail 76 bytes at 1,560. Destinations 0xCE..0xDA (cells 22..34; MODL / MODE unheard). |
| the words | 50 (MAGIC 'F3', ON / PAR, three a slot: `design.pack_slot`). |
| VOICE BUDGET | FILTER 2's pass with no slot ON (the 16 envelopes, 1,709 a block, measured 2026-11-29) is in the load table's fixed part. |

A second filter on every machine, after stock's filters (the User, 2026-11-22). Design and the User's decisions:
`scratch/filter-pages/stage2.md` (git-ignored; sections 1-8). This page records what is built.

## The DSP half (built, branch `claude/filter2`)

**2026-12-10 (branch `claude/comb`): the combs make sound.** On the User's DN2 (main's build 482cbbb2, FM TONE's track)
FILTER 2 COMB - and COMB + gave exactly -180 dBFS, every note. The comb arm (`stock._comb_arm`) kept its clamped FDBK in
`C[gout]` a moment, and `_mix` reads `C[gout]` after the filter as the output gain: the comb's output left as X x FDBK,
0.0 at FDBK 0 (the combs' default), too quiet at any other FDBK. Measured in the SHARC runner on main: the comb's state
equal to filter 1's comb's on the same notes (but the signal's own words) and finite with FILTER 2's DDR zero, NaN or
random, its render writing sound into X, the slot's block 0.0 at `wr_f2`'s exit. `f2stock` compares X before `_mix`,
`f2switch` only checked for finite words: neither saw it. The FDBK now stays in R12 to the setup's call; `f2switch`
slots 7 and 8 (COMB - / COMB + alone, notes) must reach at least 0.25 x the RMS of filter 1's same comb on the same notes
(slots 9 and 10). -8 B of section 7 (1,048,534 of 1,048,575: 41 B left).

**2026-12-10 (branch `claude/silence`): no NaN out of FILTER 2.** On the User's DN2, FILTER 2 SEL's preview went OFF ->
MULTI-MODE -> LOWPASS 4 -> LEGACY LP/HP -> COMB - on FM TONE's track with no note playing; then the whole unit was silent
(the three FX returns and the analog outputs stamping a clip every block) until a restart, FILTER 2 OFF or not. Stock's
inits write only some of a type's state words; its render (and LEGACY's crossfade, whose start words `LEG_XF + 4` and
`+ 0x20` are "the last block's a and b") reads others, which stock's boot leaves zero. FILTER 2's one state a slot
(`design.STOCK_DDR`) held whatever the slot's DDR held: another type's words, or the unit's memory. The SHARC runner with
those words 0xffffffff (`scripts/sharc_f2switch_step.py --fill nan`, gate step `f2switch`): LEGACY's first block is NaN on
all 32 words (with only its ten crossfade words NaN, too), two of the three send returns' blocks are NaN from that block
and stay NaN to the run's end; a COMB alone is NaN every block from its first rendered one. Now (a) a new TYPE zeroes the
slot's whole 0x130 B state before stock's init (`stock._go`), as stock's own state is at its boot, and (b) `_mix` writes
0.0 for any word that is not finite (`x - x` not equal to itself; a finite word untouched, so every bit-for-bit step is
unchanged): FILTER 2 can no longer hand the sends a NaN or an infinity. +58 B of section 7 (33 B of the upload left).

**2026-12-06 (issue #7, branch `claude/fix5`): a deadline test per ON slot.** On the User's DN2 (FM TONE, FILTER 2 = ANALOG
DIODE, a chord at velocity 60) D went 74 % (off) -> 76 / 83 / 96 / 100 % at 1 / 4 / 8 / 16 notes, while a2f's and the
inserts' passes, which have a deadline, were stripped to make room for this code. `wr_f2` now tests each ON slot before its
filter: the frame's deadline (`INS_DEADLINE`, no add-back: the earlier end) against `EMUCLK - MARK0` plus the slot's bound
(`design.F2_BOUND_STOCK` 8,000, `F2_BOUND_ANALOG` 16,000 cycles; the worst case, never the last cost: no idle skipping). A
refused slot is left as it came, filter 1 and FILTER 2 together (`INS_SKIPS` + 1), and its hold (slot state word 0,
`design.HOLD`) is set to `F2_HOLD` blocks; a slot with a hold left waits until it ends, so it does not flip block to block.
No deadline known (`INS_DEADLINE` 0: the runner, an unmeasured frame) = as before. +128 B of section 7 (1 B of the upload
buffer left). Gate step `f2dsp` R5; `stockout` is unchanged. Stock tracks' admission (the VOICE BUDGET) is not part of this.

**2026-11-26 (the User: "the same as filter 1, plus OFF"; branch `claude/f2full`).** Per ON slot, its TYPE (w1 bits
28..31) picks the filter; every TYPE first makes the slot's record floats from its words as stock's unpack makes them
(`dnfw.filter2.stock.floats`, `design.REC_SH`: FREQ RESO ENV / 32768, G (and an ANALOG type's ATK DEC; FRQ2 RES2 MOD2 until 2026-12-20)
x 1/32512, KEY.T / 25600 with the unpack's Newton step), at the record's own places (+0x1c8 .. +0x208).

| TYPE | what runs | proof (gate step `f2stock`) |
|---|---|---|
| 0, 12..15 | nothing (the slot as it is) | `f2dsp` R0/R3, host tests |
| 1..4, 6 | stock's own setup arm (our copy: MULTI-MODE 0x1c9253, LOWPASS 4 0x1c9753, EQUALIZER 0x1c9722, the combs 0x1c977b / 0x1c984e), its init on a new type (as the boot's loop 0x1c8d26..), its reset on a new type and a block after a note (as 0x1c9642), its render, on FILTER 2's own state in DDR (`design.STOCK_DDR` + 0x130 s); the cutoff from FILTER 2's own envelope by stock's law (0x1c9158..). SER: X = the block x (1 + DRIV); PAR: `F2_IN` x CHAIN_GAIN x (1 + DRIV); out = block + MIX (X - block) | output and state == filter 1's, bit for bit, every block from block 0 (a note, the envelope, the note's reset) |
| 5 LEGACY | its setup arm (0x1c97d9: TYPE -> the crossfade's gains), init, reset, render into `LEG_SCR`, stock's crossfade 0x1c9c0f..0x1c9c44 into X (claude/f2full 2c7cdd9b; dropped for room and back 2026-11-26, claude/f2open, with the room below) | output and state (and the crossfade words) == filter 1's, LEGACY's TYPE 0, 1, 2 |
| 4, 6 COMB | the 16 slots' 32 KB rings are zero from the DSP image's load at power-on (`dsp._f2_rings`, as stock's rings, which stock's boot clears once) and never cleared again; a voice taking a comb type runs the comb's init 0xb80575 without its 8,192-word clear at once (`stock._comb_init`: the same stores and its call of 0xb80e82) and its reset. Until 2026-12-10 a new comb type cleared the ring 512 words a block, the slot dry 16 blocks (10.7 ms): a click on each voice's first comb note on the User's DN2 (−5..−23 dB; −61 dB after the change, as OFF). The comb's LPF defaults to 127 on a FILTER 2 pick; filter 1 keeps its previous TYPE value (often 0): at the same LPF the two combs measured within 0.6 dB below 2 kHz on the DN2 | equal from block 0, output and state; a comb taken on block 0 changes its ring every block with sound (never dry) |
| 7..11 ANALOG | filter 1's ANALOG machine (SVF LADR OTA DIOD MS20): a2f.asm's slot work (`analog2.filters.program.slot_work`: the controls from a record, its attack-decay envelope, one A2 filter: 2026-12-20, the User, "analog filters should be one filter"; two in series, FREQ RES MODE + FRQ2 RES2 MOD2, until then), its one copy `wr_a2f_slot`, entered by a2f's own slots and by wr_f2 with FILTER 2's record floats (G = MODE, w2 = ATK DEC; SUS REL and DEL unread), its own state (`design.A2_STATE` + 64 s, a2f's layout, afresh on a new TYPE) and X. SER: X = the block x IN_GAIN x (1 + DRIV), out x OUT_GAIN; PAR: `F2_IN` x (1 + DRIV). FILTER 2's own one-filter A2 path is gone | output (PAR, X = a2f's input) and the state == a2f's for filter 1, bit for bit, every block, each model |

Known: on the block a TYPE changes, filter 1 renders nothing of its new type (measured in the runner, stage 1: stock
takes the new type's render a block later), FILTER 2 renders the new type at once; from the next block they are equal
again (a comb keeps a one-block offset in its ring index). A one-block transition on a user's type change, stock's own
timing; not changed.

**The DSP upload (2026-11-26).** After the merge with main (the link watchdog, the voice fade after FILTER 2) the
upload was 724 B over. LEGACY dropped, and wr_f2's own words addressed as `DM(k, I5)` (I5 = `design.BASE` from its
entry; the displaced `I5 = DM(-24, I6)` gives the chain its own back at the exit; stock's C functions and a2f's slot
work keep I5; `program._base_text`): 4 bytes an access instead of 6, the same words and operations (216 accesses; the
DAG1 registers' own saves stay absolute: hardware rule DAG-SAME). 156 B free.

**The base-width band (2026-11-26, claude/f2open).** Every ON slot of TYPE 1..11 runs stock's own band on 8 words
of its own (`design.BW_DDR` + 0x20 s), as the chain runs filter 1's (measured in the runner: setup 0xb813e8 every block
for every slot, (words, BASE, WDTH) as the record's floats; render 0xb81368 (words, block, 32) before the type filter
when BW.RT is PRE, after it when POST; reset 0xb8135a, words 6 and 7, a block after a note): `program._band_setup`
(reset also on a new TYPE), `_band_render` on X before the filter (PRE) or after it, before the crossfade (POST). Gate
step f2stock: each slot's band, given filter 1's band input, == filter 1's, output and words, every block, at the
same place. f2dsp: the model takes the band's output from a first run of the same case and checks its input.

**The room for LEGACY and the band (2026-11-26, claude/f2open; `docs/design/dsp-load/dsp-room.md`).** 784 B freed bit
for bit: one register restore copy in fdn8, xdly and jsend; FILTER 2's input and crossfade one copy for every type. LEGACY +452 B, the band +288 B: 201 B free.

| piece | where | what |
|---|---|---|
| `wr_f2cap` | `csrc/waverider/sharc/f2cap.asm`, L2 `0x20088400` (sw `0xBC4200`; until 2026-11-23 L1 block 2 `0x31A000`) | our chain: a2f -> wr_f2cap -> PING. Each slot with its ON and PAR bits: its block copied to `F2_IN[s]` (the render as it enters stock's chain). No PAR bit: one test, then PING. |
| `wr_f2` | `csrc/waverider/sharc/f2.asm`, L2 `0x20088600` (sw `0xBC4300`) | entered from ampsw's hook A (sw `0x1c99b4`, after base-width and the type filter, before the AMP stage): `wr_asw_aout` JUMPs here instead of replaying the displaced instructions. Saves R0-R14, I0-I4, I12, ASTAT (R15: the displaced load sets it); runs the pass; restores; replays `R15 = DM(-33, I6); I5 = DM(-24, I6);`; `JUMP 0x1c99b8`. |
| the A2 models | `a2f.asm`'s one copy, `wr_a2f_half` | `models.half_copy` / `half_call`: a2f's two filters and wr_f2 enter the same code with the return address in I12 (kept in a2f's state span's last word while it runs). A second copy (~4 KB) does not fit the DSP upload. |
| data | L1 block 2 `0x31B000..` | 16 slots x 8 words of state, `F2_IN` (16 x 128 B), the filter's block, scratch, the save area. Zeros at boot (a fill block). The models' scratch words are a2f's own (a2f has finished by then). |
| the ColdFire's words | pool READY page + `0x130` (`design.pool_off`), 34 words | MAGIC 'F2' \| a counter; ON bits 0..15, PAR bits 16..31; two words a slot (`pack_slot`). K_READY zeroes the page at every boot: no MAGIC, every slot off. |

**Where the code runs (2026-11-23, the User).** In L2 just above the stock image, below dsp.py's floor (`dsp.L2_LOW`:
FILTER 2's code alone may sit there; complex-ping's mods ran code at 0x20088400.. on units). It first ran from L1 block
2, the block holding the DSP's PM data cache, where ADI's SHARC+ manual says code should not be placed with data caches
on; the DN2 stopped its DSP soon after FILTER 2 first turned ON there (v0.69.2-f2), which no emulator reproduced. The
data stays in block 2 (as PERC's P-I delay lines). `test_dsp_claims.py`: no code of ours in L1 block 2.

Per slot with its ON bit and MODL 1..5: the model and mode, the cutoff = FREQ + KEY.T x (note - 60) + ENV x stock's
FILTER envelope level (`-DM(0x2502B8 + 0x30 s)`, measured, stage2.md 7b), DRIV, then the crossfade
`out = (1 - m) filter-1 + m x 0.0991 x F2(in)` (SER: in = the block x 10.09; PAR: in = `F2_IN`).

Cost with FILTER 2 OFF everywhere (corrected 2026-11-29, measured in the SHARC runner on main b55f0c12, dsp_cost's scale): with no words (no MAGIC) the save/restore and the word test, 111 a block; with the ColdFire's words and no ON bit, as a running DN2 sends them, 1,820: the 16 envelopes step every block (above, "the envelope"), 1,709 more. One slot ON (MULTI-MODE) 6,669, sixteen 75,264.

**Proofs:** `f2dsp` (scripts/sharc_f2dsp_step.py, a gate step): no words / no MAGIC leave every slot as it reached
wr_f2; SER and PAR equal the model (`dnfw.filter2.program` run on the DSP's memory) bit for bit; wr_f2 gives back every
register; the chain's M6 = M14 = 1 and L0-L4 = L12 = 0 at its entry; 16 slots DIOD at RES 127 finite. `stockout`
declares it (awaiting the User's approval). `a2f` (the runner) holds a2f with the shared copy bit for bit.

## The ColdFire half (built, branch `claude/filter2`)

| piece | where | what |
|---|---|---|
| the page | `csrc/filter2/f2.c` | FLTR 3/3 over stock's FLTR page (kept on its 2/2 underneath): A MODL (OFF SVF LADR OTA DIOD MS20), B MODE (LP12 LP24 BP HP NTCH), C DRIV, D KEY.T, E FREQ, F RES, G ENV (64 = 0), H MIX. **H pushed: SER / PAR** (the label under H says which; H has no routes popup). Stock's FLTR 1/2, 2/2 show as "(1/3)", "(2/3)" with three page dots. |
| the keys | `f2.c f2_pop`, `csrc/inserts/ovw.c` | Stock's FLTR view keeps its sub-page in word +0x90 (0 = 1/2, 1 = 2/2; measured, `scripts/emu_fltr_subpage.py`). [FLTR] on 2/2 or on ours is held back and its tap played (as FX's): the played press opens ours (eaten) or, on ours, goes on to stock (2/2 -> 1/2) and ours closes. DOWN on 2/2 opens ours, UP on ours closes it, DOWN on ours does nothing. NO or a leaving key closes it. Held a second: the FLTR overview as before. |
| storage | `WT_FLT2 0x0015` (`csrc/wishes/wish.h`) | MODL MODE DRIV KEY.T ENV MIX PAR RES FREQ(u16, x 256): 10 bytes. No field = OFF (the defaults are written as no field). Not WT_MUST: an older build skips it. |
| locks | `csrc/slides`, `dnfw.slides` | 8 kinds, stored ids 218..225, RAM heads 0x62..0x69 (past 100: stage2.md 4f's study; the three conditions in `slides.py`). The lock list's tail grew to 64 bytes (`EXT_OFFSET` 1,568). A trig held + a knob turned sets the lock; a trig held + a push clears it. Trig copy / paste does not carry them (it carries ENV2's alone). |
| routes | `csrc/matrix/matrix.c` | Destinations 0xCE..0xD5 (MODL .. MIX), the voice knob row's cells 22..29. A push on our page (not H) opens the routes popup for that knob ("FILTER 2 <knob>"). |
| per voice | `f2_prep` / `f2_frame` (from `mx_eval`) | Each frame: a voice's SET = its track's knobs (the UI pass's `f2_tcell`) with its last trig's locks over them, copied into its cells; the routes add. Half the voices' cells are packed a frame (every voice every 2nd frame, the same work every frame) (`design.pack_slot`, slot s = voice s) into the 34 words; ON = MODL not OFF on a voice that plays one of the kit's sounds, PAR from the track. |
| the link | `csrc/sampler/link.c` (`is_f2`) | The 34 words to the pool READY page + 0x130 when they moved: at most every 2 periods, every 4 while a sample job runs, again every 2 s while a voice is ON. After the inserts, TAPE, the meters and AMP ON/OFF; before the job data. |
| VOICE BUDGET | `csrc/load/load.c`, `load_f2[MODL]` | A voice's cost adds its track's FILTER 2 (`scripts/dsp_cost_fx.py` rows "F2 <model>", PAR, LP24 RES 127). A stock machine's note takes stock's allocation, FILTER 2 ON or not (2026-11-23, accepted by the User: checked as ours, over the room it could only steal a held stock slot, which frees nothing: every trig on one slot on the DN2); FILTER 2's cost is in the track's slot cost, so every other note is judged with it. |

Not done: FILTER 2 as an LFO's DEST in the DEST popup lists (routes only from our page's popup), moving lines under
our knobs, the trig copy / paste of FILTER 2's locks.
