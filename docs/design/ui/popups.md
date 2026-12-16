# The list popup (OS 1.12, 2026-11-09; on v0.47 2026-11-10)

A parameter whose value is a list of names shows that list round its value while its knob
turns, as Optimist's list popup does (the User's own firmware, `op_preset.c` pop_kind 3,
GPL-3.0-only: its behaviour borrowed with credit). Stock OS 1.12 has no such popup (its lists,
`MachineListView` and `ModDestListView`, are modal menus opened with a key; `PopupWindow` is a
message box), so it is drawn by our code over the page: `csrc/waverider/popup.c`.

## Behaviour

- Opens on the knob's turn, on the page that draws that knob's place as a list. The knob sets
  the value as before; the popup only shows it.
- The turn that opens it moves nothing (2026-11-11, the User: "for all list popup that open on
  knob twist for first knob twist only open the popup"): `rec.c` smp_ui_pop asks
  `wpop_first_turn` before noting the turn and drops that whole item (2026-11-30; before, one detent
  was taken off it).
- With it up (drawn), its knob's turns and LEVEL/DATA's move the list at stock's SETTINGS rate
  (2026-11-30, below: "The list rate") through the list's own move (the arrows' path), and the item
  goes no further (`wpop_turn`); not with a [TRIG] held (the page then shows the trig's p-lock: the
  knob's own path, as before). "Opens" means the place was
  offered as a list in the last draw that reached `wpop_draw` and its popup is not up (another
  knob turned last, 1.5 s gone, or a key pressed since). Lists with no popup (POPUP_MIN) are not
  touched; TRIG page 2's slides (E, F) keep their own detents.
- (2026-11-30, the User: "list items: can you make them all 2 columns") MACHINE SEL's grid
  (`msel.c` msel_grid): two columns of six cells under the title bar, the screen of twelve that
  holds the value, its cell lit, an icon beside each name when the list has them (INSERT M.SEL's,
  the FUNC + G filter lists'), the scrollbar. The title bar: the label, the place ("9/12") and the
  lit entry's tag (PERC's family, "N VOICES"). It covers the page under it, left panel included.
- Goes 1.5 s after the last turn, or at once on any key press except FUNC, an encoder's push, the
  16 [TRIG] keys and the arrows (2026-11-12). Another knob turned shows that knob's list, or none.
- The [TRIG] keys (the User: "the list menu should not close when I press one of the 16 track
  buttons (to preview the sound)"): the popup stays and the key does what it does (the track
  plays). MACHINE SEL is stock's view and already stays open while a trig plays.
- The arrows (the User: "up and down keys should navigate in the open list (whichever kind);
  left/right page one page up/down"): UP / DOWN move the value one entry, LEFT / RIGHT five (the
  popup's rows; 2026-11-30: a column, six), stopping at the ends, and keep it up as a turn does (`wpop_arrow`). Each list
  says how it moves: stock lists write the entry's value; our machines' choice controls (the
  Monomachine-family lists, the sample machines' PLAY / MODE) take one click each through
  `smp_quant`'s "one choice a click" (a retired choice stepped past, MONOMACHINE's engine
  started as on the knob); PERC's TYPE the middle of the machine's band; INSERT M.SEL through its
  own knob code. Not with a [TRIG] held (the page then shows that trig's p-lock): the arrows close
  it as before.
- A trig held: the page shows the trig's p-lock, and so does the popup.

## Two parts, each its own switch

`src/dnfw/waverider/cpage.py`: `POPUP_OURS`, `POPUP_STOCK` (the C build's `WPOP_OURS`,
`WPOP_STOCK`). Either ships alone. `POPUP_MIN` (4, the User): a list shorter than that (2 or 3
entries: XDLY's and FDN8's TYPE, RSET, the switches) gets no popup.

**Ours** (`wpop_offer`, from each page's own draw):

| machine / FX | parameter | list |
|---|---|---|
| PERC (page 2, H) | TYPE | the 34 Machinedrum machines, each with its family (TRX-RS RIMSHOT) |
| SOPHIE (G) | MODL | FUSE STAK SPLT SHRD PIPE BOOM KICK |
| PLAITS (G) | MODL | the 12 engines; GRAN's retired slot left out, as the knob steps past it |
| INSERT pages (FX 2/3 and 3/3, A) | M.SEL | OFF FUZZ TAPE FOLD CHOR WIDE HARM FDN8 XDLY |
| Delay page (G) | TYPE | XDLY STOCK (2: no popup with POPUP_MIN 4) |
| Reverb page (G) | TYPE | FDN8 STOCK LONG (3: no popup with POPUP_MIN 4) |
| sample machines | PLAY, MODE | their four modes |

Not lists (left as they are): SOPHIE has no FBMD; TB303's WAVE is a continuous saw..square
blend; PLAITS' TUNE / FINE and the ROM waves S01.. are numbers; the sample machines' SAMP has
its own list (smp_page.c).

**Stock** (`popup_stock.c`, from `page.c` wr_cell, after every stock cell): a record whose range is
whole steps of 0x100, POPUP_MIN to 64 entries, and whose own formatter (record + 0x34) names every entry
(none starts as a number does). Emulator-checked: WaveTone MOD (Off .. Hard Sync), RSET (Off On
Random: 3, none with POPUP_MIN 4), LFO WAVE (TRI SINE SQR SAW EXPO RAMP RAND), LFO MODE (FREE TRIG HOLD ONE HALF). Left
alone: two-way switches (TBL1/2, AMP MODE, FX PRE/POST), numbers (FM algorithm, MULT, speeds),
the multimode filter's TYPE (a continuous record), LFO DEST (stock's own modal list, unchanged).
Pages stock draws without its cell routine (if any) are not reached.

## A list to pick from: the filter type on FUNC + G (2026-11-11)

The User: "we could switch filter one type with FUNCT + G (with list popup)", "FUNC + turn G opens
the list". On the FLTR page (stock's view class `0x401E24C4`, measured), FUNC held and knob G turned
opens a list of the filter types in the same box (`wpop_modal`, `csrc/msel/msel.c` `flt_pop`):

- FILTER SEL's rows and names (`dnfw.waverider.msel`: MULTI-MODE, LOWPASS 4, LEGACY LP/HP, COMB -,
  COMB +, EQUALIZER, ANALOG SVF .. ANALOG MS-20 as the build carries them), names up to 12
  characters, the header `FLT1` and the place; the track's own type lit when it opens.
- The first turn opens it; each further turn moves it, stopping at the ends.
- FUNC let go, YES or G pushed: that type. NO, another key or another knob: the type stays. The
  key the list took (YES, NO, G pushed, an arrow) is the list's down to its release.
- UP / DOWN one row, LEFT / RIGHT five, a held arrow on (LIVE SELECT: committed once it rests, as
  on the knob). A [TRIG] key leaves it up; with FUNC held that key is stock's FUNC + TRIG (no
  note).
- The pick is MACHINE SEL's filter page's YES (`0x4005bbbe`): stock's commit
  `0x40031a56(model, track, type, 1, 1)`, only when the type changes, with the model MACHINE SEL
  holds (the UI owner's +0xF4) and the current track.
- Only G of the FLTR page: FUNC + turn on any other knob or page is stock's, as is FUNC + push G
  while the list is shut. Closing it ends the knob popup too, as a key press does.

## The list rate (2026-11-30)

The User: "can you use the same speed as is used by the main setting stock menu (setting button) when
turning level/data encoder ? this is THE reference for list of item + encoders". Measured in the stock
1.12 emulator (SETTINGS opened, LEVEL/DATA turned by records of known counts, stock's own calls logged):
the menu's item handler `0x4011c304` sends LEVEL/DATA (encoder 9) on a row without a value to
`0x401137b6`, which calls stock's knob step `0x4011364e(state, encoder, counts, 0x44508dec, pushed)`
(counts x 8 while the encoder is pushed); MACHINE SEL's LEVEL/DATA is the same call (`0x4005b22a`).
The data encoders A..H do not move the SETTINGS list. The table `0x44508dec`, unpushed: no acceleration
(its multiplier 0), 6 counts a row. Per record of D counts:

- the counts are added up the way they turn; a turn back starts again from nothing;
- the knob's rest: while it is above 24 the record moves nothing and takes 3 x |D| off it (floor 0);
- else sum / 6 rows (toward zero); a row drops the leftover and adds 48 to the rest;
- the rest refills by 1 a knob tick (measured: one per 12 panel ticks, 10 a second on the unit) up to
  48; a knob left alone is at 48.

So from rest a list moves first after 8 + 6 counts in small records, then about every 22 counts
(16 eaten, 6 moved) less what the rest refilled meanwhile; one record of 30 counts moves 5 rows once
the rest is used. Measured runs (SETTINGS, from rest, records about 0.1 s apart, the rest refilling
meanwhile): +1 records first move at the 21st; +8 records: nothing, nothing, a row, nothing, nothing, a row; +30: nothing, 5 rows,
nothing, 5 rows. The counts one physical detent sends on the DN2 are not known here (the emulator's
panel sends what it is given).

Ours run stock's own step and its tick (`0x40113594`) on a state of ours with stock's table
(`csrc/knobs/notch.c` kn_list_rows, one state: one list is up at a time; the host tests run a model of
it): the list popup (its knob and LEVEL/DATA), the FUNC + G filter list (G and LEVEL/DATA), INSERT SEL
(A and LEVEL/DATA), FILTER 2 SEL (LEVEL/DATA: before, stock's hidden filter cursor under it moved) and
FX 1/3's swap list (its knob and LEVEL/DATA; it moved a row every 3 counts). Each opening is a knob
left alone. MACHINE SEL and FILTER SEL are stock's view: LEVEL/DATA is already this rate there.
Checked by `scripts/emu_lists.py` (the gate's `lists`), `emu_fx1_swap.py`, `emu_f2_page.py` and
`livesel`.

## Every list of items in the grid: the audit (2026-12-01)

The User (2026-12-01): the engines' two-column list "everywhere there is a list of items (synth, filters, FX, ...), not
the modulation matrix; icons on the left wherever possible". In the grid (msel.c), at stock's SETTINGS rate:

- MACHINE SEL, FILTER SEL, FILTER 2 SEL, INSERT SEL, FX 1/3's swap list (icons); the list popup on our machines' and
  FX's list parameters (INSERT M.SEL with icons) and on stock's (LFO WAVE and MODE, a filter's or FX's mode ...:
  popup_stock.c); the FUNC + G filter list (icons) -- 11-30;
- the tunings (2026-12-01, tune.c): TUNING's A (TUNE) and KB SETUP's H (TUNE, OFF first) as a list popup; no icons
  (none exist for tunings). `lists` step 5.
- LFO 4's WAVE (E) and MODE (G) on MOD (4/4) (2026-12-10, re-audit): the page draws LFO1's records 79 and 82 as its
  own, so stock's popup on them was taken away on 12-06 (it moved LFO1's values, c41e55db) and the two showed one value
  at a time. Now offered by `env2_page.c` itself (LFO1's records' names through `popup_stock.c` wpop_stock_name, its
  own move `l4_turn`): WAVE's list starts with ENV2, the knob's place below the first wave (RESET: ENV2's page again).
  `lfo4page` scenario `popup`.
- Lists drawn as one name on a 0..127 knob (2026-12-10, re-audit; the 12-01 audit missed them): GATER's PATN on the
  INSERT pages (16 patterns, `ins.c` patn_move: the middle of the pattern's band through the knob's own turn) and the
  A2 filters' MODE and MOD2 (LP12 LP24 BP HP NTCH, record 38 and 44: filter 1's FLTR pages, `page.c` flt_cell, the
  record written as the knob writes it; FILTER 2's ANALOG pages, `f2_page.c` list_move, FILTER 2's own byte; both the
  middle of the mode's band, `page.c` wr_flt_mode_step). `lists` steps 6, 7, 8.

Re-audit 2026-12-10 (every list since 12-01: LFO 4 and ENV2's pages, JUNO back on type 57, CUE's screen, upstream
v0.88 .. v0.94, and every unit text of ours, md_page.c unit_text_of): no other list of items is left; ENV2's MODE (2),
RSET (3), JUNO's MODE I / II / I+II (3), the sampler's L+R / L / R (3) and the switches are shorter than POPUP_MIN;
GATER's RATE (1/2 .. 1/64) is numbers (left alone as stock's speeds are); LFO 4's DEST is a destination (the matrix's,
left out).

Left as they are, and why:

- the sample list (SAMP) and the +DRIVE browser: files, not types: names up to 21 characters with a marquee, the slot
  each plays from, marks, folders, an action menu; twelve characters a cell would cut every name. The User's call;
- SLICE's menus, the browser's action menu, ERASE's: actions ("CREATE LINEAR LOCKS"), not items;
- the JANK page: drawn line by line by the USB host (live control stage 9), not ours to lay out;
- PERFORM's MODULATION SETUP: five targets in columns (the macros agent's screen, claude/macros); its G is the LFO
  destination, as the modulation matrix's (left out by the User);
- stock's sound and preset browser: stock's own view (engfilt.c only filters its rows); drawing over it is not safe
  without its cursor and scroll mapped;
- Multitone's stage-1 menu (slots, PLAY): stage 1's own code in the flash, the Multitone session's.

## Plumbing

- `rec.c` smp_ui_pop: the knob turned (`smp_knob_code`, `smp_knob_at`) and the order of the last
  turn and the last key press (`smp_knob_seq`, `smp_key_seq`: the frame counter can stand still
  between two items, and stands still in the emulator until the audio tick runs).
- `page.c` wr_screen: `wpop_begin` before the draw, `wpop_draw` last (before the meter);
  wr_poll: `wpop_poll` asks for a redraw on each turn (so a list's end still opens it) and when
  it goes.
- Emulator checks: dn2mk2-scratch/popups (scen.sh; the frame counter moved on with `addl` to
  close it).
