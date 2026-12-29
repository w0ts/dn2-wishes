# CMP3, the 3-band master compressor (2.1.x stage 1)

2026-12-27. The User: port Digiwerk's CMP3 (naturarum/dn2-cfw `fx/mbcomp.c`, GPL-2.0-or-later, used under GPL-3.0;
THIRD-PARTY.md) as a switchable alternative to Elektron's master compressor ("we can replace stock with knob (click on
a knob to switch or a shortcut we define...)"). Code: `src/dnfw/cmp3/` (design, ref, program), `test/test_cmp3.py`,
`scripts/sharc_cmp3_step.py`. **Stage 1: not in any build.** The code sits at the runner's own places (design.py);
the build's places and the ColdFire's switch come with the 2.1.x code room.

## Where it sits

The master calls the stock compressor with `CJUMP 0xb8541d (DB)` at sw 0x1c215c (R4 its state, R8 its parameter
struct, R12 the I/O descriptor 0x257e6c: in L/R, sidechain L/R, out L/R) and comes back at sw 0x1c2163; then the
overdrive and VOL. A CMP3 build changes only that CJUMP's address, to `wr_cmp3`:

- **off** (the parameter block's first word not MAGIC): R0, R1 and ASTAT saved, 1 into `fresh`, the three back, a
  JUMP to the stock compressor with every register as the CJUMP left it. Stock's compressor, bit for bit; 13
  instructions a block more.
- **on**: one CMP3 block on the same buffers, the stock C epilogue back to the master. Stock's compressor does not
  run; the Compressor page's gain-reduction meter word (0x257c1c) gets the deepest band's.

## The signal path (the reference, `dnfw.cmp3.ref`, spells out every operation)

Two Linkwitz-Riley 4th-order splits (Cytomic SVFs, Digiwerk's operation order), the low band allpassed at the upper
edge, so the bands sum to an allpass (flat: `test_bands_sum_flat`, within 0.1 dB). Crossovers 30 Hz..1 kHz and
1 kHz..16 kHz (Digiwerk's laws), gliding 40 ms. Per band: the stock side-chain filter at its neutral setting, peak
detection max(|L|, |R|), Digiwerk's log2 / 2^x polynomials, the stock smoothing pair (instant attack, release one-pole,
the stock ATK / REL tables read in place), makeup 0..+24 dB ramped over the block, the wet clipped at +-1.0, the stock
MIX one-poles per band. SCS 0 detects each band on itself; another sidechain source detects every band on the key.

**Where it differs from Digiwerk:** branch-free gain curve (RAT 0 = 1:1 exactly, our addition: stock has no 1:1);
no idle-band skips (every band runs every block: the worst case is the cost, always); no CMP1 scrub, no restart and
implausibility tests: a guard instead (a block reaching 2^12 or a NaN is silent, and the next starts fresh); MIX 0 is
the bands' sum (an allpass of the input, in phase with the wet), not the raw input; crossover coefficients from 2^x,
Taylor sin / cos and Newton's 1/x (the DSL has no division); a fresh start (switching on, a guard trip) fades in through
the MIX one-poles (~4 ms), switching off goes to stock at once.

## Measured (the SHARC runner, 2026-12-27, `scripts/sharc_cmp3_step.py`)

| | instructions a block | points (18,540) |
|---|---|---|
| stock compressor (the same calls) | 16,556..16,658, mean 16,613 | 0.90 |
| CMP3, own detection (typical) | 15,617..15,627, mean 15,624 | 0.84 |
| CMP3, worst (a fresh block) | 15,827 | 0.85 |
| CMP3, key detection | 14,500 | 0.78 |
| hooked, off (stock + the test) | 16,569..16,671 | 0.90 |

All data in L1 (no L2 / DDR data access). Code 7,748 B (L2), state and parameters 2,252 B (L1). Checks: the places
are free in stock's stream; one real engine block (the master's own R4 / R8 / R12 and sidechain pointers, the input's
at SCS 0; CMP3 back at sw 0x1c2163, its output the model's); 48 blocks with MAGIC bit for bit as the model (noise,
sines, silence, knob moves, a guard trip, the key path), every R, I0..I5 back; 24 blocks without MAGIC: every output,
register and word as the stock image's. The runner's MIN of two zeros is -0 (the PGR), Python's the first operand: y1
and the meter word take a + 0 after their MIN.

Not yet: the build's places (ROOM211), the ColdFire's parameter words and pages, storage, the frame guard's reserve,
the unit.
