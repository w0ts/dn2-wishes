# Knob notches and slow turns (2026-11-19)

The User: "make the knobs less reactive when I turn them slower, to make very slow movement more precise. Sometimes
it is very hard to reach zero, or maybe we lack 'virtual' notches on our knobs (for instance in our modulation
matrix)." Decided (stage 1, `scratch/knob-precision.md`): a virtual notch at the zero of every bipolar value, ours and
stock's; p-locks notched too; nothing shown but the exact 0; stock's own acceleration and rest guard left as they are;
our popups turn finer when slow. Code: `csrc/knobs/` (knob.h holds every constant), hooks in `rec.c`, `fmt.c`, the
two ParameterSet vtables, `routes_pop.c`, `dest_pop.c`, `env2_page.c`. Gate: `knobnotch` (`scripts/emu_knobnotch.py`),
host test `test/test_knob_c.py`.

## Counts, not detents

The encoders have no physical detents (the User). The panel sends **counts**: the panel task sums each encoder's
counts and sends them every 4 ticks of the 60 Hz timer wheel (about 15 records a second, each clamped to ±30). All
the rules below are in counts per record, so a record's size is the turning speed (counts per 1/15 s). Stock's
integer knobs move one step every 3 counts (the knob step `0x4011364e`, divisor 3), so a "small move" is 3 counts.
How much rotation a count is depends on the panel's controller and cannot be measured in the emulator; the User can
set the feel by the constants after trying it.

## The notch

A knob-driven write that crosses a bipolar value's centre, or lands on it, from elsewhere is written as the centre:

| constant | value | meaning |
|---|---|---|
| `KN_HOLD` | 9 counts | once caught, the next 9 counts turned the same way keep it there (3 small moves); the 10th moves on |
| `KN_PASS` | 12 counts | a record of 12 counts or more (180 counts a second) passes the notch: a fast sweep goes through |
| `KN_HOLD_END` | 2,250 frames | a pause of 1.5 s ends a hold |

- A turn back releases at once. Another value under the knob (another page, row or record) has no hold.
- Starting at the centre moves at once (no hold from rest).
- **Knob-driven** means: written while the UI loop handles a knob's item (`rec.c smp_ui_pop` -> `kn_item`; cleared
  when the loop waits for its next item) and by the UI loop's own task (the running TCB `0x4664bcdc` is the one that
  took the item). CC, NRPN, Overbridge, loads, the sequencer and our own code never are, so they are never notched.
- Where: stock's sound values (the setter's write, `fmt.c smp_quant`), kit values (the kit setter's write,
  `fx_type_quant`: delay WID, SCF, ext-in BAL / LPAN / RPAN), p-locks (the sound and kit ParameterSets' LOCK_SET,
  vtable slots `0x401dbc50` and `0x401dbcd8` -> `kn_lock_snd` / `kn_lock_kit`: the old value is the step's lock, or
  the base when it has none), the routes and DEST popups' depths (their 0 deletes the route, as before), ENV2's H.
- The values (stock 1.12's bipolar formatters, `kn_centre`): at 64 (0x4000) chord NOT2..4, EQ GAIN, filter ENV, BAL,
  PAN, LFO1-3 SPD, FADE and DEP (the attenuverter), delay WID, ext-in BAL, LPAN, RPAN, SCF, FM MIX, COFF / AOFF /
  B1OF / B2OF, the FM macro offsets 227..234, TUNE (238, 242, 263, 293), retrig VFAD; HARM at 63; MIDI PB at 32.00;
  WAVETONE OFS1 / OFS2 at 50.00; the euclid rotations at 127. On our machines (records 238..260 mean their own
  controls) only the sample machines' TUNE, at its record's centre. The attenuverters' ±100 % are their travel ends
  (DEP +63..+63.99 and 0; ENV2 H 127 and 0), always exact; they get no notch (the User, D3).

## Our popups' turns

The routes popup, the DEST popup and ENV2's 0..127 knobs take raw counts. Before 2026-11-19 a count was a unit at
every speed, and a depth that had touched the top (0x7FFE) kept its fraction for good, so it never reached exactly 0
again and could not be deleted by turning. Now (`kn_units`, `kn_whole`):

| constant | value | meaning |
|---|---|---|
| `KN_POP_SLOW`, `KN_POP_DIV` | 4, 3 | a record of at most 4 counts moves 1 unit every 3 counts (the leftover kept 2 s, dropped on a turn back) |
| (between) | | 1 unit a count, as before |
| `KN_POP_FAST`, `KN_POP_FAST_MUL` | 12, 2 | a record of 12 counts or more moves 2 units a count |

Depths are kept on whole units (the first turn drops a fraction); the top end stays 0x7FFE (100 %).

## Cost

Per UI item: a type test. Per knob-driven write: a table lookup and a few compares. Nothing per frame, nothing on the
DSP. RAM: 8 x 32 bytes of knob state and nine counters, in our image's .data.

## FUNC + turn: as stock (the User, 2026-12-10: "i want our pages to work as stock!")

2026-12-07's steps of 4 and 10 % are gone. With FUNC held, a knob-driven turn on our pages does what stock's pages do
(`kn_func_rec`, `kn_func_dep` in notch.c). Stock 1.12, measured in the emulator (`scripts/emu_func_turn.py`,
`scripts/emu_func_trace.py`, stock's page knob handler 0x4006750c..): each record id has a kind (0x4243425C + 68 x id);
its knob step (0x4011364e, table at kind + 16) gives a step about every 20 counts, never a plain one, and with FUNC held
each step goes to the kind's jump (kind + 64, called on kind + 52 with the value, the step's sign, min, max, default):

| stock jump | what a FUNC + turn does | stock knobs (measured) |
|---|---|---|
| 0x400bbd32 default | to the record's default, then stays | FLTR DEC SUS REL ENV, RES; AMP ATK HOLD DEC REL; FLTR 2/2 D E F; SYN 2/2, 3/3 levels |
| 0x400bbddc / 0x400bbe1e middle | min / centre / max, in the turn's way | AMP PAN, LFO FADE SPH DEP, FLTR G |
| 0x400bbd20 end | min or max, by the turn's way | |
| own stops | FREQ octaves (48 60 72 84 127), LFO SPD and MULT, VOL 0 / 100 / 127, SYN ratios by 12 or 40 | |
| choices | one a step | LFO WAVE MODE, AMP 0..1 |
| none | the plain turn / nothing | FLTR A (FUNC + A is another parameter), DEL |

Ours, each from its stock record:

| our page | record whose jump it uses |
|---|---|
| ENV2 (AMP 2/2) | its stock AMP record (62..66, 73, 74); H (the attenuverter) LFO1 DEP's (83): 0 %, then -100 % / +100 % |
| LFO 4 (MOD 4/4) | LFO1's records, place by place, as on LFO1's page |
| FILTER 2 (FLTR 3/4, 4/4) | the place's stock record (`f2_page.c` REC, `f2_rec_*` by type); MIX and DRIV, PAN's (71); DEL turns as ever |
| a route's depth (routes popup, DEST popup) | LFO1 DEP's: 0 (the route deleted, as a turn to 0), then -100 % / +100 % |
| our machines' plain controls (func_kind NONE) | FLTR DEC's (46): to the control's default, as stock SYN's plain knobs (`KN_REC_DEF`; the User's choice, 2026-12-10) |

- The guard is the notch's (`kn_funcing`: a knob item handled, by its own task, FUNC held). CC, NRPN, Overbridge, loads
  and the sequencer are never stepped. With FUNC held the notch has no hold.
- The rate is stock's: `KL_STEP` on our knob state (the list rows' rest, refilled at stock's knob tick).
- Left as they are: stock's ids, TUNE of the sample machines, the existing FUNC meanings (FUNC + G FILTER 2 SEL, FUNC + E /
  H zero crossing, FUNC + E slice grid, FUNC + pushed knob, choices, FM+ ratios, FX page 2, FLEX R.LEN).
