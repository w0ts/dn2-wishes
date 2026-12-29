# Deja vu LFO waves and the arp's SHUF, RAND, TM (Digiwerk's, 2.2.0)

The User, 2026-12-27: Digiwerk's random-melody LFO and its Turing arp go into 2.2.0, as additions next to stock's
waves and modes ("we can replace stock with knob"). Ported from naturarum/dn2-cfw (`examples/lfo-dejavu-dn2` 0.2,
`examples/arp-modes-dn2` 0.4; GPL-2.0-or-later, used under GPL-3.0: `THIRD-PARTY.md`). The sources are in
`csrc/dwmods/` (`dw2.h` has the credits); CMP3, Digiwerk's third tool, is a separate port (`csrc/cmp3`).

## What the User gets

**LFO WAVE 14..23**, after stock's seven and lfowaves' seven, on all three LFO pages:

| WAVE | name (short) | what it plays |
|---|---|---|
| 14 | DV-F (DVF) | a loop of random steps, 16 a cycle: MODE is the loop's length (0..4: 2, 4, 8, 16, 32 steps), SPH how it changes (64 locked; below 64 values replaced, 0 always; above 64 steps swapped, 127 always) |
| 15 | DV-T (DVT) | DV-F, and a trig starts the loop again from its first step (the values kept) |
| 16..22 | PMAJ PMIN HIRA WTON DORI LYDI OCTA (MAJ MIN HIR WTN DOR LYD OCT) | DV-F, rounded to that scale from TUNE 0 when the LFO's DEST is the machine's tuning: FM TONE's PITCH, WAVETONE's TUN1 / TUN2 / MAST, FM DRUM's and SWARMER's TUNE |
| 23 | KEY | DV-F rounded to the pattern's KEYBOARD SETUP (scale and root; the track's own when its per-track switch says so), counted from the note the voice plays |

On any other DEST the scale waves and KEY play DV-F's values unrounded. Each track keeps 4 loops (LFO 1, 2, 3 and the
4th LFO); they are not saved with the project (a power-on starts new loops).

**Arp MODE** (the ARP menu's knob A): OFF TRUE UP DOWN CYCL, then **SHUF** (every note of the range once a cycle, a new
order each cycle), **RAND** (a random note of the range each step) and **TM** (a Turing Machine loop of LEN steps
over the held notes' range in the key). In TM knob E is **LOOP CHANGE** 0..100 (0: the loop repeats; 100: a new
note every step) in place of the step offset, and the step graph shows the loop's notes. MODE is stored as 5, 6 and
7 + LOOP CHANGE (7..107), so the sound and the project carry it.

## How it is hooked

- `lfo_fast` (`csrc/modulation/hooks.S`): its WAVE clamp table `lf_wave` goes to 23. WAVE 14..23 call `dv_wave_s`
  (no MODE-as-trig-mode for them: MODE is the loop length); the first route's DEST write calls `dv_quant_s` for
  WAVE 16..23. The MIDI tracks' evaluator (stock's B, `dv_mode_b`) and the LFO page's glyph (`dv_glyph`) show RAND
  for 14..23.
- `lfowaves` raises WAVE's max (records 79, 89, 99) from 13 to 23 when the three WAVE formatters are ours
  (`dv_fmt`), so a build without this port keeps 13.
- The arp: the step's dispatch at `0x4002a13c` jumps to `am_mode` (stock's DOWN and CYCL, `am_pick` for SHUF/RAND
  into stock's tail `0x4002a376`, so the arp's offsets in key (inkey's arpscale) apply; `am_tm` to the step's return
  `0x4002a39c`); MODE's five bounds go to 107; the ARP menu's name, knob A, knob E, draw and tick as Digiwerk's.
  `dnfw.waverider.coldfire` checks every site stock before it writes it.

## Where Wishes differs from Digiwerk (on purpose)

- WAVE numbers: Digiwerk's + 7 (after lfowaves' 7..13).
- The machine type is read from the playing kit (Wishes' copy of the machine records keeps only the bytes it reads).
- KEY's key: arp-modes 0.4's reading for both features (SCALE, ROOT and MODE each from the track by its own bit;
  CHORD MEMORY has no scale), where lfo-dejavu 0.2 took the root with the scale.
- 4 loops a track (the 4th LFO), Digiwerk 3.
- ARP OFS IN SCALE (Digiwerk's PERSONALIZE row) is not ported: inkey's arpscale already does it.
- Limits: the rounding is at the LFO's first route (its DEST); matrix routes of a Deja vu LFO add its raw value. MIDI
  tracks play RAND for 14..23.

## Checks

- `test/test_dwmods_c.py`: the host build of `csrc/dwmods` against Digiwerk's own C (`test/fixtures/digiwerk`,
  unchanged) on the same inputs, bit for bit: every wave value and loop state frame by frame, every rounding, every
  arp step (note, octave, loop, order), plus the rounding's own property and the key reading.
- Gate step `dejavu` (`scripts/emu_dejavu.py`): the loops through the build's own frame path, the rounding on
  WAVETONE's TUN1, the names and WAVE's max; controls: WAVE 13 (what main plays), DV-F on TUN1, a MIDI track.
- Gate step `tmarp` (`scripts/emu_tmarp.py`): the arp stepping with C4 E4 G4 held: SHUF, RAND, TM at LOOP CHANGE 0
  and 100; control: UP.
- The list popup (`popup_stock.c`) takes `dv_fmt` as a stock formatter: LFO 1..3's WAVE keeps its list popup and LFO
  4's page (`env2_page.c`) names the 24 waves (`dejavu` checks the names; `lfo4page` caught the first build).

## Cost [M]

`emu_dejavu.py --scenario cost` (emulator instructions a frame, 48 LFOs at full speed on every voice row, SPH 0, the
matrix's share out; the build's own snapshot), main 439618df against this branch:

| 48 LFOs on | main | this branch |
|---|---|---|
| TRI on TUN1 | 8,879 | 9,215 (+336: the wave and DEST tests every LFO pays) |
| WTB3 on TUN1 (main's dearest) | 10,415 | 10,751 |
| DV-F on TUN1 | - | 11,420 |
| PMAJ on FREQ (no rounding) | - | 14,012 |
| PMAJ on TUN1 (rounded) | - | 15,788 |
| KEY on TUN1 (rounded; the key read once a track a frame) | - | 17,376 (22,633 before the key cache) |

The worst frame grows by 6,961 instructions (17,376 - 10,415). With the matrix doc's ratio (+456 instructions a frame
about 0.8 % of the CPU) that is about 12 % of the CPU [E], and only with every one of the 48 LFOs on KEY on a tuning
row; a wave every LFO pays costs +336 (about 0.6 % [E]).
