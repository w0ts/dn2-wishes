# Elektron's machines on the DSP: what they are made of and what they cost

OS 1.12, the SHARC image. **[M]** measured in the SHARC runner, **[D]** read in the code, **[I]** inferred, not checked. Nothing here
was measured on the DN2, and nothing was rewritten or built. Addresses `0x1c....` and `0xb8....` are code (short words, L1 and L2);
data at `0x24....`-`0x26....` is L1, `0x20......` L2, `0x80......` DDR.

Counts are from `scripts/prof_stock_machines.py`: 16 voices of one machine, a block of 32 samples, all sounding unless said. The
runner counts **instructions, not cycles**: memory waits and pipeline stalls come on top.

## 1. Three things the runner got wrong (read this first)

Earlier runs of these machines in the runner did not play what the DN2 plays. **Since 2026-12-25 all three are corrected in every run**
(`scripts/sharc_dn2_fixups.py` G21, G22, G23; G20, the voice chain's, too); results on stock machines from before still carry them.

**How sure.** Only G20 was checked on the DN2 (voice-chain.md section 14). G21 rests on the runner alone: with 2 the parameters land where they belong,
and it is the step the runner already uses for the 16-bit Types 3d and 4d. G22 follows the manual's rule, and a clean sine in the runner. G23
is no rule of the chip: a frame of the emulated ColdFire has 440.0 Hz at that place, our test frames had 0.

| What | Effect | Found by |
|---|---|---|
| The frame's master tuning (byte `0xa58`, unsigned 16 bits, tenths of a hertz) is 0 in our test frames unless a test sets it | FM TONE and FM DRUM are silent, SWARMER plays another pitch: every oscillator is computed from 0 Hz. `f.put(0xa58, 4400)` is the fix | [M] peak 0.0 at 0, 0.28 to 0.63 at 4400 |
| A 16-bit Type 4b access in SIMD: the second element is read 4 bytes on, 2 is right | the unpack (`0x1c2712`) reads machine parameters in pairs, and every second one came from its neighbour (A DEC took A END's value, A LEV was never seen) | [M] with 2, each of FM TONE's 38 parameters reaches exactly one record word |
| A long-word Type 3a load with post-modify steps 8 bytes a count, 4 is right (the manual scales `(lw)` as `(nw)`; our fixup G14 already does so for 4b and 3b) | WAVETONE's rate halver ran past its 64-sample input: +-1.0, sign changing every sample | [M] with 4, a clean sine, continuous over blocks |

The instruction counts hardly depend on any of the three; the sound and the "same output bits" checks do. A stock comparison
(`stockout`) compares two images under the same misreadings, so it stays a valid comparison, but its scenarios that leave the
tuning at 0 exercise little of FM TONE and FM DRUM (those with random globals do set it).

## 2. Dispatch

- `0x1c8ef1` [D] runs once a block: first settings for the 16 voices (jump table `0x8052db90` by machine type), then four loops of 16,
  one a machine, that call the renders. All are rendered at `0x1c9448`.
- Type (word `+0x1b4` of the voice's record, `0x2554b8 + 0x234 t`): 0 FM TONE, 1 WAVETONE, 2 FM DRUM, 3 SWARMER, 4 MIDI. **MIDI has no
  settings and no render call.** [D]
- Parameters reach the record as floats, one word each, from the frame in the unpack `0x1c2712`. [M]
- Output: 32 floats a voice at `0x804acf90 + 0x80 t` (DDR in the runner).

| Machine | Settings | Note start | Render | State (engine `0x241298`) |
|---|---|---|---|---|
| FM TONE | `0x1c4f04` | `0x1c4e5c` | `0x1c54c7`, then `0xb82728` | `+0x8`, `0x240` a voice; halver `+0xd908`, `0x78` |
| WAVETONE | `0x1c694a` | `0x1c6c13` | `0x1c6d4a` | `+0x2408`, `0x30c` |
| FM DRUM | `0x1c731a` | `0x1c71c5` | `0x1c778b` | `+0x54c8`, `0x2e8` |
| SWARMER | `0x1c82c0` | `0x1c8560` | `0x1c85ad` | `+0x8348`, `0x55c` |

## 3. Cost, 16 voices, instructions a block [M]

| | default page | random pages (2 sets) | a voice |
|---|---:|---:|---:|
| FM TONE | 181,300 | 173,900 / 174,700 | 10,900 to 11,300 |
| SWARMER | 146,700 | 146,600 / 146,600 | 9,200 |
| FM DRUM | 142,500 | 142,400 / 142,500 | 8,900 |
| WAVETONE | 138,100 | 143,400 / 141,900 | 8,600 to 9,000 |

The cost is nearly the same whatever the settings: the machines always run everything. (WAVETONE's random pages leave 4 and 6 voices
silent; the cost is the same.)

Largest functions, default page (FM DRUM's operators: which of the three forms runs depends on ALGO):

| Machine | Function | Code | Instructions | Share | Instr. a sample in the loop | Reads L1 / L2 |
|---|---|---|---:|---:|---|---|
| SWARMER | swarm oscillator, 6 a voice | `0x1c3daf` | 87,100 | 59 % | 26 | 5,760 / 6,144 |
| FM TONE | FM operator, 2 inputs | `0x1c3911` | 53,800 | 30 % | 25, at twice the rate | 9,200 / 0 |
| WAVETONE | wavetable oscillator 1 | `0x1c44ae` | 44,200 | 32 % | 42, at twice the rate | 4,656 / 2,048 |
| FM TONE | FM operator, 2 inputs, harmonics | `0x1c37b4` | 38,600 | 21 % | 36, at twice the rate | 7,848 / 0 |
| WAVETONE | wavetable oscillator 2 | `0x1c43ca` | 37,900 | 27 % | 36, at twice the rate | 1,536 / 2,048 |
| FM DRUM | wave folder | `0x1c8832` | 37,700 | 26 % | 21 + 3 x 15 + 8 | 7,520 / 0 |
| FM TONE | FM operator, self-feedback, harmonics | `0x1c35a7` | 33,400 | 18 % | 31, at twice the rate | 4,680 / 0 |
| SWARMER | the render's own loops | `0x1c85ad` | 31,500 | 21 % | 3 x 9 + 12 + 17 | 6,064 / 0 |
| FM TONE | the render's own code | `0x1c54c7` | 27,100 | 15 % | 19 (mix), at twice the rate | 5,616 / 0 |
| FM DRUM | the render's own loops | `0x1c778b` | 23,500 | 16 % | several of 3 to 7 | 4,752 / 0 (+1,536 DDR) |
| FM DRUM | wave operator, 2 inputs | `0x1c4012` | 20,400 | 14 % | 37 | 1,632 / 1,024 |
| FM DRUM | wave operator, self-feedback | `0x1c3a0f` | 19,300 | 14 % | 35 | 544 / 1,024 |
| FM DRUM | wave operator, 1 input | `0x1c3b2e` | 18,800 | 13 % | 34 | 1,024 / 1,024 |
| FM TONE | halve the rate | `0xb82728` | 14,100 | 8 % | 26 an output sample | 5,440 / 0 (+1,024 DDR) |
| SWARMER | main oscillator | `0x1c3ee7` | 12,000 | 8 % | 21 | 480 / 1,024 |
| WAVETONE | halve the rate, fixed point | `0xb8286b` | 12,000 | 9 % | 21 an output sample | 4,032 / 0 |
| WAVETONE | the render's own loops | `0x1c6d4a` | 11,200 | 8 % | ring 5, sum 7, both in SIMD | 6,752 / 0 |

SIMD: 0 % everywhere, except WAVETONE's ring product and sum (55 to 57 % of the render's own code). With `dsp-cost.md`'s model (an L2
read + 4 cycles) the wave tables in L2 add about 29,000 cycles a block for SWARMER, 16,000 for WAVETONE, 12,000 for FM DRUM. [I]

## 4. FM TONE

A four-operator FM voice at 96 kHz (64 samples a block), then a half-band filter back to 48 kHz. Operators in the state, 33 words each
from word 3: 0 = C, 1 = A, 2 = B1, 3 = B2 (RTOC, RTOA, RTOB move their pitch words [M]).

**Render `0x1c54c7`** [D]
1. Reads and limits the parameters; recomputes an envelope's rate by a division only when its time changed.
2. `0x1c5616`: envelopes A and B, one step a block; levels and depths become targets.
3. One arm an algorithm calls the four operators in the order below.
4. `0x1c5762`: mix loop, `out = (a + b) g1 + (c) g2 + (d) g2` with MIX's two gains ramped.

**The operators** [D]. Phase (24 bits) + input -> table index (8 bits) and fraction (16 bits); two table reads, linear interpolation;
times a gain ramp. The form with harmonics reads a second table and crossfades. Each writes two buffers: `+signal` (`0x25e1e8 + 0x100 op`)
and `-signal x level` (`0x25e5e8 + 0x100 op`). Level, input depths and crossfade move by 1/64 of the difference a sample.

| Operator words | |
|---|---|
| +2, +3 | phase, increment |
| +4, +5, +6 | last output, feedback amount new / smoothed (self-feedback forms) |
| +7, +8 | output level new / old |
| +15, +16 | harmonics crossfade new / old |
| +21..+24 | tables A and B, now and last block |
| +26..+29 | input depths new / old |
| +30, +31 | the two input buffers |

**Order and use** [M] (operator number; `r` = reads the raw signal, `l` = the signal x level):

| ALGO value | Calls, in order | The mix reads | Fewest steps if independent operators ran together |
|---|---|---|---|
| 0 | A, B2, B1 (r B2), C (r A, r B1) | C, B1 | 3 |
| 1 | B2, A, B1 (l B2), C (l A) | C, B1 | 2 |
| 2 | A, C (r A), B2 (r A), B1 (l A) | C, B1, B2 | 3 |
| 3 | B2, B1 (l B2), A (l B1), C (l A) | C, B1 | 4 |
| 4 | B1, B2 (l B1), A (l B1, l B2), C (l A) | C, A | 4 |
| 5 | A, B2, C (l A, l B2), B1 (l A, l B2) | C, B1 | 2 |
| 6 | A, C (l A), B2, B1 (l B2) | C; l A, l B1, l B2 | 2 |
| 7 | B1, B2, A, C (l A) | C; l B1, l B2 | 2 |

The first call is always a self-feedback form and the other three always two-input forms, in every algorithm. HARM below its centre
gives C the harmonics form, at or above it A and B1. [M]

**Tables** [D], all L1: sine `0x25e9e8`; 26 harmonic tables from `0x25edf0`, `0x408` apart; FM depth curve `0x2657a0`; ratios `0x2656c0`,
`0x265710`; ratio offset and detune curves `0x2659a8`, `0x265ba8`; envelope rates `0x265da8`, `0x265fa8`; algorithm orders `0x266250`.

**Settings `0x1c4f04`**: the four increments, tables and key levels. Calls the power function `0x1c0c76` twice a voice every block.

**Halve the rate `0xb82728`** [D]: two branches averaged, a 4th-order all-pass (0.48101, -0.098467, 0.033187, -0.011871) on one sample of
each pair and a short delay on the other.

**Parameters -> record words** [M] (one changed at a time): ALGO 0, RTOC 1, RTOA 2, RTOB 3 and 4, HARM 5, DTUN 6, FDBK 7, MIX 8, A ATK/DEC/END/LEV
9 to 12, B the same 13 to 16, COFF/AOFF/B1OF/B2OF 17 to 20, KSA/KSB1/KSB2 21 to 23, ADEL/ATRG/ARST 24 to 26, PHRT 27, BDEL/BTRG/BRST 28 to 30,
PITCH 31, P2A4 32, RALL 33, LVAB 34, ATAB 35, DCAB 36, EDAB 37, DEAB 38. In the state: envelopes words 10 to 14 and 29 to 32, algorithm 0x87,
mix 0x88, key levels 0x8b to 0x8d, tuning 0x8e.

## 5. WAVETONE

Two wavetable oscillators at 96 kHz in fixed point, their ring product, a sum, a half-band filter to 48 kHz, plus noise. [D]

- **Oscillator 1 `0x1c44ae`, 2 `0x1c43ca`**: phase of 26 bits bent at a break point (PD: two slopes), index of 10 bits. A table word holds
  two 16-bit values (this point and the next), so one read interpolates. Two tables (WAV between two waves) crossfaded with ramps.
  Oscillator 1 also multiplies its phase by a reset value and has a jump in its loop (what it serves, MOD's sync or RSET, is not
  checked). [I]
- Ring product `0x1c6dd8` and sum of oscillator 1, oscillator 2 and ring with ramped levels `0x1c6e5f`: SIMD.
- Halver `0xb8286b`: FM TONE's filter in fixed point, same coefficients.
- Noise by TYPE: `0x1c4b54` (sparse impulses, a random number against a threshold) or `0x1c4be1` (pitched, with a power call a block); then
  the base-width filter `0xb81368` (two one-pole sections, BASE and WDTH) [I] and the amp envelope code `0xb80345`, reused.
- Settings: oscillators `0x1c41cb`, wave choice `0x1c4aac`, envelope `0xb8028c`, filter `0xb813e8`, power twice a voice.
- Tables: L2, seen `0x2001e800` to `0x2003b5ff`, 4 KB a wave. Work buffers in L1 (`0x266490`, `0x266590`, `0x266890`, `0x266990`, `0x266790`).
- Record words [M]: TUN1 39, WAV1 40, PD1 41, LEV1 43, RSET 44 and 53, TBL1 45, OFS1 46, TUN2 47, WAV2 48, PD2 49, LEV2 51, OFS2 52, TBL2 54, ATK 55,
  HOLD 56, DEC 57, CHAR 58, NLEV 59, TYPE 60, BASE 61, WDTH 62, MOD 63, DRIF 64, MAST 65, FINE 66.

## 6. FM DRUM

Three wave operators at 48 kHz (no doubled rate), envelopes, a noise burst, a sampled transient, a filter, a folder. [D]

- **Operators**: `0x1c3a0f` self-feedback, `0x1c3b2e` one input, `0x1c4012` two inputs; the render has one arm for each of the 7 ALGOs (jump
  table `0x266ce0`). Same 33-word layout as FM TONE's, WAVETONE's packed tables, but the four 16-bit values are turned into floats each
  sample. `0x1c3c43` is a further form, not reached in our runs.
- After each operator a decay loop of 3 instructions a sample (envelopes A, B, body, noise).
- Noise `0x1c7836` (impulses against a threshold: GRAN), optionally times the body (N.RM); then two layers of a 16-bit sample from DDR
  (`0x8045b000` up; TRAN, T.LEV), added; then the base-width filter.
- **Folder `0x1c8832`** on the body: four passes of `y = k x - table(x)` through a 1,024-point table at `0x267428` (k = 1.12, 1.12, 2.24, 1.12)
  and a last loop `(14 y - x) fold + x`. It runs whatever FOLD is. The render then adds body and noise and limits to +-1.
- Tables: L2, `0x20077900` to `0x200881ff`.
- Record words [M]: TUNE 67, STIM 68, SDEP 69, ALGO 71, FDBK 72, FOLD 73, OP.C 74, OP.AB 75, DEC/END/RATIO/MOD A 76 to 79, B 80 to 83, body DEC 84, LEV 85,
  HOLD 86, PH.C 87, T.LEV 89, TRAN 90, BASE 91, WDTH 92, N.DEC 93, N.HLD 94, GRAN 95, N.LEV 96, N.RM 97, N.RST 98.

## 7. SWARMER

One main oscillator and six swarm oscillators at 48 kHz in fixed point. [D]

- Three sine generators (recursive, 9 instructions a sample each, `0x1c8602`, `0x1c8659`, `0x1c86ab`) with a ramped amplitude (ANIM), plus one noise
  value a sample added to all three (N.MOD, `0x1c86f9`): the pitch modulation of the swarm.
- `0x1c3ee7` main oscillator, then `0x1c3daf` **six times** a voice (loop `0x1c874a`): phase + modulation, one packed read from each of two
  tables, crossfade with ramps.
- `0x1c8785`: adds the seven, to float, x 2.51189. 17 instructions a sample, 7 of them reads and most of the rest pointer moves.
- Tables: L2, seen `0x2002f000` to `0x200601ff`.
- Record words [M]: TUNE 99, MAIN 100, SWRM 101, DET 102, MIX 103, M.OCT 104, N.MOD 105, ANIM 106.

## 8. What the machines share

| Function | Code | Used by |
|---|---|---|
| divide, power | `0x1c06ba`, `0x1c0c76` | all / settings of all, WAVETONE's pitched noise |
| amp envelope settings | `0xb8028c` | all |
| base-width filter | `0xb81368`, `0xb813e8` | WAVETONE, FM DRUM |
| wave choice | `0x1c4aac` | WAVETONE, SWARMER |
| random number: x 5851f42d4c957f2d, 64 bits | `0x1c0df6` | WAVETONE |
| half-band rate halver, float / fixed | `0xb82728` / `0xb8286b` | FM TONE / WAVETONE |
| packed-table interpolation (own copy each) | | WAVETONE, FM DRUM, SWARMER |

## 9. What can be made faster with the same bits

(Section 11 has a newer idea that changes items 1 to 5.)

Savings are **estimates** [I] in instructions a block for 16 voices, from the loops above; none is written or tried. "Two at once" means
one SIMD instruction stream: every operation keeps its order and operands, so each half gives the scalar result (rounding, saturation and
the 80-bit accumulator exist in both halves). A table read needs an address of its own, so the reads stay one after the other; that is
counted (about 4 extra instructions). Items marked * replace part of one another and must not be added.

| # | Machine | Kind | What | Saving | Why the bits stay |
|---|---|---|---|---:|---|
| 1 | FM TONE | two voices at once | the four operator calls, call by call. The form of call 1 and of calls 2 to 4 is the same in **every** algorithm, so any two voices pair; one harmonics form for both when only one needs it | 45,000 to 55,000 * | same operations; a voice without harmonics needs its second gain at exactly 0 (sign of zero to be checked) |
| 2 | SWARMER | two operators at once | the six swarm oscillators of ONE voice as three pairs: same code, no dependence on one another, no partner voice needed | 35,000 to 40,000 | same operations, same order in the sum |
| 3 | WAVETONE | two voices at once | oscillators 1 and 2, always run, no branch on the settings; oscillator 1's jump becomes conditional moves | 33,000 to 37,000 | as 1 |
| 4 | FM DRUM | two voices at once | folder and operators (operators only when both voices take the same form) | folder 17,000, operators 20,000 to 27,000 * | as 1 |
| 5 | FM TONE | packing | operator loops without pairing: 25 -> about 20, 31 -> 24, 36 -> 26 | 25,000 to 30,000 * | only the packing changes |
| 6 | FM TONE | unused work, packing | **mix loop: 19 -> about 6.** Each sample is stored four times at one address, three of the four never read [M]; most of the rest is pointer moves | 13,000 | keep the last store and the order of the additions |
| 7 | FM TONE | unused work | an operator's two outputs: in nearly every call one of the two is never read [M] | 4,000 to 8,000 * | a buffer nobody reads |
| 8 | FM DRUM | unused work | folder: the index is made with an unsigned conversion (compare with 2^31, add 2^32) that a value of 0 to 1,023 never needs | 8,000 * | needs the proof that passes 2 to 4 stay in range |
| 9 | FM TONE, WAVETONE | two voices at once | both rate halvers. They feed back, so not two samples at once | 6,000 each | as 1 |
| 10 | SWARMER | packing, two voices | sine generators, noise and sum loops | 6,000 to 12,000 | order of additions kept (integer) |
| 11 | SWARMER, FM DRUM | constant recomputed | 1 / 32 by a division in **every** oscillator call | 2,200 / 1,300 | the block is always 32: same constant |
| 12 | SWARMER, FM DRUM | call overhead | registers saved and restored around each short loop: about 100 instructions a call, 112 calls in SWARMER | up to 8,000 | none of it is sound |
| 13 | FM DRUM | unused work | transient: 16-bit value to float, to integer, to float again | 1,000 a layer that plays | both conversions are exact |
| 14 | all | once a block -> on change | power function for the pitch: about 4,000 (FM TONE, WAVETONE), 2,000 (others) | **not in the worst case** (a pitch slide changes it every block) | same input, same result |

**Together, worst case** [I]: FM TONE 181,000 -> about 113,000 (1, 6, 9); SWARMER 147,000 -> about 96,000 (2, 10, 11, part of 12); WAVETONE
138,000 -> about 97,000 (3, 9); FM DRUM 143,000 -> about 105,000 (folder of 4, operators packed only, 11, 13: its operators pair only when
the two voices' ALGOs call the same forms). Two-voice items need a second voice of the same machine: one voice alone gains only the
others.

**Tables in L1**: FM TONE's already are. The others' wave tables are hundreds of KB in L2 and do not fit; a voice's current waves would
(8 KB a voice for one oscillator's pair), but 16 voices need 128 KB or more of L1. SWARMER gains most: its six oscillators share one pair.

**FM operators of one voice against two voices**: pairing inside a voice saves nothing in ALGO values 3 and 4 (each operator needs the last),
so the worst case does not improve. Two voices always pair.

**First to do**: 6 (small, contained, no partner), then 2, then 1.

## 10. Not known

- Cycles: stalls and memory waits of these loops on the DN2.
- WAVETONE oscillator 1's reset value and its link to MOD and RSET; the exact meaning of OFS in the oscillator.
- When FM DRUM's fourth operator form `0x1c3c43` runs, if ever.
- Whether each saving holds: every estimate needs its loop written and compared bit for bit, with the three corrections of section 1 in
  the runner used for the comparison.

## 11. State of the next stage: UNFINISHED, design only (2026-12-25)

**No optimisation is written, and nothing below was run or assembled.** The work stopped here to go on in another session. All of it is [D] or [I].

**Not done:**
- (Done 2026-12-25, agent A.) The two runner corrections of section 1 and the tuning are named, opt-in fixups in
  `scripts/sharc_dn2_fixups.py`: G21 (16-bit Type 4b's SIMD companion), G22 (long-word Type 3a's post-modify), G23 (a frame's
  master tuning 0 -> 440.0 Hz), on in every run since 2026-12-25; `test/test_sharc_fixups_on.py`. The build switch is
  `DN2_STOCKOPT` (`dnfw.waverider.stockopt`; unset: all five savings since 2026-12-25; set but empty: section 7 without them), the proof `scripts/stockopt_proof.py`.
- `G14s`, which the script names, has **no code on this branch**: it is one line in `long_word()` on `claude/stereo-load` (L2 indexes too). Here
  the name only selects the snapshot, so section 3 was measured without it.
- The proof scenario with tuning 4400, the switch `DN2_STOCKOPT`, both loops, their proofs, and the spans in `gate_hwrules.py`.
- (Done 2026-12-25, agent A, FM TONE: `src/dnfw/waverider/stockopt/fmtone.py`, assembled by `scripts/stockopt_asm.py`.)
  `fmtone-mix`: the mix loop stores s3 once, 6 instructions a sample instead of 19, in place: 13,184 instructions a block
  for 16 voices; `fmtone-op2`: the two-input operator `0x1c3911`, 19 instructions a sample instead of 25, in place:
  12,064 a block. Both proven by `scripts/stockopt_proof.py` on every FM TONE case (default, each page word swept, two
  random sets): every output word equal. `fmtone-op2` also leaves stock's ASTAT at its RETURN, for every caller: its
  last ALU, multiplier and shifter operations are stock's on the same data (the phase copy `R8 = R12` rides in the
  loop as a register transfer, which sets no flag), and stock's code after it computes nothing (checked statically).
  `gate_hwrules.py` now checks round every DN2_STOCKOPT rewrite and span.
  Not done: the harmonics form `0x1c37b4` (36 a sample; the same packing should fit, about 9,000 a block, not tried)
  and the self-feedback forms (two voices at once needs the render to run two voices together: the dispatch calls one
  voice's render at a time). The two samples of one oscillator at once (below) do not pay for FM TONE's operators: each
  sample reads its own table index, so the table reads stay one at a time, and the pipelining that would pay needs room
  stock's place does not have.
- The design of pairing two voices in the dispatch.

**A better way than pairs of oscillators or voices: two consecutive samples of ONE oscillator.** An oscillator without feedback computes
sample n + 1 without needing sample n's result. One half takes the even samples, the other the odd ones; phase and ramps step twice.
The modulation is then read, and the output written, as natural pairs in memory, and no partner is needed. It fits, by reading:
SWARMER's six oscillators and its main one, FM DRUM's one- and two-input operators, FM TONE's two-input operators (three calls of four).
Probably WAVETONE's oscillator 2; oscillator 1 depends on its reset (section 10). **Not** the self-feedback forms: for those two voices at
once remain. Items 1 to 5 of section 9 should be looked at again in this light before a pairing of voices is built.

Bits: a float ramp must do its two additions one after the other (`(g + d) + d`), never `g + 2 d`. An integer ramp may step by `2 d` only if `2 d` itself
does not overflow (the render runs with saturation on); the same for the phase step. To be proven from the settings' ranges.

**FM TONE's mix loop** (`0x1c5762`): per pair of samples 4 multiplications, 7 additions (3 of the sum, 4 of the ramps), 5 memory moves, so about 7
instructions for two samples against 38 now: up to 15,900 a block. Stock's code from `0x1c5745` to `0x1c5796` is 162 bytes, so it may fit in
place and need no room. Still to check: which registers after the loop are read, and that the three stores are dead for **every** ALGO value.
Section 4's measure covers the default page and two random sets only.

**SWARMER's oscillator** (`0x1c3daf`, 624 bytes; the render is its only caller found): three short loops over the block.
1. Dual-data: phase, modulation, index (`FEXT` 16:10) and fraction (`FDEP` 15:16) of two samples.
2. Single: the two table reads of each sample.
3. Dual-data: interpolation, crossfade, store. The products are of 16-bit values, so the saturation step after each can go (to be proven).

About 25 instructions for two samples against 52: up to 40,000 a block. It needs 4 x 32 words of scratch; WAVETONE's own work buffers
(`0x266890`, `0x266990`) might serve, if WAVETONE always writes them before it reads them (not checked). It may fit in place too.
