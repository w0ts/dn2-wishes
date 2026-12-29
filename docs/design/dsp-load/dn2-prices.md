# The DN2's own prices (2026-12-28): the READY calibration

What the DN2 measured on 2.1.0, and how READY and the points card use it. The data is
`src/dnfw/load/dn2_prices.json` (with `fx_costs.json` for the inserts). Every number here was measured on the DN2 [M]
unless it says "model".

## How it was measured

- Build 2.1.0 in slot 6 (code CRC 7a12c1bc), project 005 BENCH, the bench tools (`worktrees/bench-plan`,
  `bench_plus.py`): prime, idle, 16 voices held, then a bisect below 16. Clean = no voice skipped and every voice
  sounding. Runs: `worktrees/bench-plan/runs/rel210-177b2f96/KIT/TRACK`.
- A voice's price = (the DSP's peak at the most voices that played clean, minus the least idle, 251,905 cycles) / those
  voices. An extra (a filter, FILTER 2) = that, minus a plain FM TONE voice (11,756).
- RIFT at its worst: the 12-25 kits WORST A and WORST B. `worst_settings.py` says every RIFT and mnm entry is stale on
  2.1 code, so these may not be the true worst; KNOWN22 is searching again (its mnm kits came 12-28, not yet measured on
  the DN2).
- 1 point = 18,541 cycles (avail / 16). Ratio = DN2 / model.

## Stock machines and sample machines (a voice)

| Machine | DN2 | Model | Ratio | Note |
|---|---|---|---|---|
| FM TONE | 11,798 | 16,820 | 0.70 | FDBK 127 the same |
| FM DRUM | 10,798 | 12,648 | 0.85 | |
| WAVETONE | 8,839 | 11,477 | 0.77 | |
| SWARMER | 10,673 | 6,012 | 1.78 | the model is far too low |
| ONESHOT | 8,881 | 7,797 | 1.14 | stereo; mono 4,756 (0.61) |
| WERP | 9,798 | 7,783 | 1.26 | stereo; mono 5,339 |
| STRETCH | 11,631 | 10,302 | 1.13 | stereo; mono 7,714 |
| REPITCH | 8,881 | 7,504 | 1.18 | stereo; mono 4,756 |
| SLICE | 8,631 | 7,251 | 1.19 | stereo; mono 4,631 |
| GRID | 8,048 | 7,739 | 1.04 | stereo; mono 4,173 |

All played 16 clean. READY does not know mono from stereo, so a sample machine takes its stereo price.

## RIFT at its worst (a voice, the most voices clean)

| Machine | DN2 | Clean | Before (MAX) | Note |
|---|---|---|---|---|
| FASCIA | 105,365 | 3 | 2 | its defaults in the bench kit; the WORST A S/H knobs gave 14 clean at ~14,300 (suspect) |
| ORGAN S / H | 25,397 | 12 | 16 | |
| SILT S / H | 76,024 | 4 | 8 | |
| LIGATURE | 26,315 | 13 | 16 | |
| CONTOUR S / H | 26,564 | 12 | 16 | |
| SPALL S / H | 13,007 | 14 | 16 | 14: all the kit could sound (2 slots busy) |
| STRATA | 21,816 | 14 | 16 | same; the bench kit 14 too |
| JUNCTION KICK | 27,403 | 11 | 6 | |
| JUNCTION SNARE S / H | 41,127 / 48,016 | 6 / 6 | | |
| JUNCTION HAT S / H | 48,016 / 27,349 | 6 / 6 | | |
| JUNCTION CLAP S / H | 45,486 / 42,460 | 5 / 6 | | |
| JUNCTION CYMBAL S / H | 61,752 / 41,086 | 5 / 5 | | the dearest drum |
| JUNCTION TOM S / H | 26,490 / 36,109 | 7 / 7 | | |

CONTACT and CHORUS were not in the worst kits.

## Filters (an extra a voice)

| Item | DN2 | Model | Ratio |
|---|---|---|---|
| FILTER 2 MULTI-MODE | 2,917 | 4,885 | 0.60 |
| FILTER 2 LOWPASS 4 | 4,292 | 6,103 | 0.70 |
| FILTER 2 EQUALIZER | 3,208 | 5,789 | 0.55 |
| FILTER 2 COMB - | 3,792 | 6,290 | 0.60 |
| FILTER 2 LEGACY LP/HP | 3,333 | 5,416 | 0.62 |
| FILTER 2 COMB + | 3,667 | 6,301 | 0.58 |
| FILTER 2 SVF | 3,500 | 8,042 | 0.44 |
| FILTER 2 LADR | 4,375 | 5,528 | 0.79 |
| FILTER 2 OTA | 4,667 | 5,563 | 0.84 |
| FILTER 2 DIOD | 4,417 | 5,707 | 0.77 |
| FILTER 2 MS20 | 4,208 | 5,410 | 0.78 |
| FLTR SVF | 2,500 | 6,182 | 0.40 |
| FLTR LADR | 4,792 | 3,498 | 1.37 |
| FLTR OTA | 6,625 | 3,620 | 1.83 |
| FLTR DIODE | 5,333 | 3,781 | 1.41 |
| FLTR MS-20 | 6,042 | 3,252 | 1.86 |

All with 16 FM TONE voices clean. FILTER 2 and FILTER 1 also raise a track's idle (252k to 299-348k cycles a frame):
not in any price yet.

## Inserts and send FX

- Inserts and a/b/c swaps: `fx_costs.json` (12-26), 0.70 to 1.23 of the model (WIDE 1.23, CHOR 1.16).
- FDN8 / XDLY FX inserts (once): 24,063 and 21,825, against the model's 13,473 and 8,516 (1.79, 2.56).
- Send FX (the meter's D, mean / max %, STOCKOPT kit): stock off 62.5-63.2 / 65.3-65.7; reverb stock 61.7-63.1 /
  65.5-66.1, FDN8 60.2-60.7 / 62.8-63.1; delay stock 62.8-63.3 / 64.9-66.4, XDLY 62.2-62.7 / 64.0-64.1; chorus stock
  62.0-63.5 / 64.7-65.4, JUNO 59.8-60.5 / 61.7-62.5. Ours cost no more than the stock FX they replace.

## The calibration (the coordinator's ruling B, 2026-12-28)

- Each item with a DN2 price costs **the higher of the model's x CALIB and the DN2's**: the machine (by type), the FLTR
  filter, the insert, each swap, FILTER 2, each FDN8 / XDLY FX insert. In `dnfw.load.points` (the card), `csrc/meter/
  ready.c` (the page) and `dnfw.load.ready` (the `ready` step's mirror). The tables reach the firmware as `wr_gen.h`
  `ready_dn2_*`; the page records each voice's DN2 parts in `rdy_d`, and the step checks them against its own lookup.
- `CALIB` goes down where every item of a kind has a DN2 price, to the lowest ratio measured, so the DN2's price
  decides (the User's rule: READY never says OVER for what the DN2 plays clean): `type` 70 (machines priced by type:
  stock, samples, RIFT; new key), `filter` 40, `f2` 43, `insert` 70. `machine` (our own machines) and `once` stay 100:
  not measured at their worst knobs, and FILTER 2 ON not at all.
- Known gaps: RIFT CONTACT and CHORUS have no worst-knob price, so at `type` 70 they read 0.7 of their model price; the
  sends keep the model's price (FDN8 0.94 point), which over-counts them.

## The voice counts (MAX n)

A machine row of `voices.csv` now holds the fewest voices any measured sound played (its first sound, the bench kit,
the worst kits). Caps that were above what the DN2 holds, now fixed: ORGAN 16 to 12, SILT 8 to 4, LIGATURE 16 to 12
(13 measured), CONTOUR 16 to 12, STRATA 16 to 14, JUNCTION 6 to 4 (SNARE and CYMBAL at the bench kit). Their
steady star, MACHINE SEL's MAX n and the glitches page follow. The lamp split follows the star, so ORGAN, CONTOUR,
STRATA and LIGATURE move from the RIFT lamp to RIFT*.

Still above what the DN2 might hold, not measured at worst knobs: every MD/mnm machine (KNOWN22's kits: VO-6 20,882 a
voice at its worst is over 1 point), the Wishes engines, FM+, RIFT CONTACT and CHORUS.
