# Our own voice chain, mono and stereo (design, 2026-12-24)

**On by default since 2026-12-25 (for 2.1):** the tree's generated files hold the chain (`DN2_CHAIN`) and the stereo samples (`DN2_STEREO`).
`DN2_CHAIN=0 DN2_STEREO=0`, given to the generators, makes the tree without them again, byte for byte. The sections below were written while both
were off by default; what they say was not run on the DN2 still was not.

**State (2026-12-24): mono and stereo voices up to the amp are ours, two lanes at once** (`dnfw.voicechain`, sections 12, 15, 16), proved in the
SHARC runner. The stereo loops ran on the DN2 in two test builds (13, 14); mono pairs (16) and the combs' and rates' loops (15) did not.

The User: stereo samples as on the DT2, by replacing Elektron's voice chain step by step with ours, "mono+stereo from the
start", using the SHARC's dual-data mode, on "a clean and optimal architecture first".

Marks: **[M]** measured in the SHARC runner, **[D]** read in the disassembly of the stock 1.12 DSP image (section 7, sha256
`336e340a...`), **[E]** an estimate. The runner counts instructions and memory accesses. It does not model pipeline
stalls, so every [E] below must be confirmed on the DN2's own meter.

## 1. What Elektron's chain does

One function, sw `0x1c8ef1`, runs once a block for all sixteen voices, stage by stage. After the machines have rendered [D]:

| order | stage | where | runs |
|---|---|---|---|
| 1 | bit reduction | call `0x1c9459` -> `0xb8251b` | every voice |
| 2 | +4 dB | `0x1c9478..0x1c94c5` | when the block has the usual length |
| 3 | overdrive, before the filter | call `0x1c95c9` -> `0x1cdb56` | when its routing word says so |
| 4 | DC blocker | call `0x1c94fd` -> `0xb80c39` | every voice |
| 5 | rate reduction, before the filter | call `0x1c95b4` -> `0xb8265b` | by routing |
| 6 | base-width, before the filter | call `0x1c959f` -> `0xb81368` | by routing |
| 7 | the filter, by type | table `0x8052dbc0` | every voice with a filter |
| 8 | overdrive, after the filter | x16, call `0x1c9935`, x1/16 | by routing |
| 9 | rate reduction, after | call `0x1c9b8f` | by routing |
| 10 | base-width, after | call `0x1c9b7a` | by routing |
| 11 | amp | call `0x1c99cc` -> `0xb80345` | every voice |
| 12 | volume ramp, fade ramp | `0x1c99ed`, `0x1c9a59` | every voice / fading voices |
| 13 | pan: mono block -> the voice's stereo block (`0x257ee8 + 0x100 v`) | `0x1c9ae7..0x1c9b30` | every voice |

The coefficients are computed before that, in the same function (`0x1c90ba..0x1c98a8`), into each voice's state.

## 2. Where the time goes [M]

`scripts/prof_voice_chain.py`: 16 voices sounding (WAVETONE, FM DRUM, SWARMER), the six filter types spread over them.
(Corrected 2026-12-24: the first table was taken with FM TONE voices that rendered silence in the runner. With sound every
stage costs the same but two: amp 264, not 380; rate reduction 300, not 519.) Instructions for one voice,
one block of 32 samples. `off` / `on` = the effect at 0 / at half.

| stage | instructions | inner loop, instructions a sample [D] | dual-data today [D] |
|---|---:|---:|---|
| DC blocker | 660 | calls a function for every sample (~20) | no |
| overdrive | 527 | 14 | no |
| amp | 264 | 9 | no |
| base-width | 207 | 5 | no |
| bit reduction | 86 off, 328 on | 2 off (a copy onto itself) | yes |
| rate reduction | 82 off, 300 on | 2 off (a copy onto itself) | only when off |
| multi-mode | 611 | 17 | no |
| lowpass 4 | 2,211 | 65 | no |
| equalizer | 1,143 | 32 | no |
| comb | 1,613 | 47 | no |
| legacy LP/HP | 492 | 13 | no |

- A voice with the multi-mode filter: **2,437 instructions** (2,897 with bit and rate reduction on). Sixteen: 39k, plus 16k for
  the function's own body.
- Stock keeps the voice buffers in slow memory: with that, the audio stages cost 124k cycles a block, and with the body the
  chain is about 21 % of the DSP. Our builds moved those buffers to fast memory already (`trackbuf.asm`), so that part of the gain is taken.
- **No filter uses the dual-data mode.** The DC blocker, a simple filter, is the most expensive stage every voice runs.

## 2b. How the DT2 does it [D]

Read in the DT2's own DSP image (sha256 `0f514a12...`), decoded with the same tool. **Its stages are the DN2's, the same mono
functions**: bit reduction, overdrive, base-width, amp and all six filters have a twin of the same length and the same code
(address-independent hash). Rate reduction was not compared (the DN2's is not listed as a function of its own in our database).

| | DN2 | DT2 |
|---|---|---|
| chain function | `0x1c8ef1` | `0x1c642a` |
| multi-mode, called from | `0x1c98af` | `0x1c6ead` |
| loops after the filter run | 16 times | **32 times** (`R14 = 0x20` at `0x1c6ed1`, `0x1c6ee6`) |
| DC blocker for each voice | yes | not called from its chain |

So the DT2 has no stereo filter and no dual-data filter. It has **32 mono lanes**, two for each voice, each with its own state. That
Elektron sells sixteen stereo voices this way shows the plain method fits this DSP next to the DT2's own reader and effects.

## 3. The design

**One kernel processes two lanes.** The SHARC's dual-data mode runs one instruction on two values that lie side by side in
memory. So a block is stored as pairs, `a0 b0 a1 b1 ...`, and every stage is written once, for a pair of lanes:

- a **stereo voice** is one pair: a = L, b = R;
- **two mono voices** with the same filter type and routing are one pair: a = voice i, b = voice j;
- a mono voice left alone runs as a pair with a silent lane.

Each lane has its own coefficients and its own history, also stored as pairs. A stage does not know which case it is in, so there
is no separate stereo code to write, test or keep in step, and **mono gets faster too**.

**We already have the tool:** `Prog.simd` in our DSL (`dsp-simd.md`): bit for bit the scalar program in each lane, proven on
PLAITS MDAL in the model and the runner. Two things are missing for the chain: hardware loops inside a dual-data region (it takes
straight-line code only) and constants loaded there (today every constant sits in memory twice). `voice-pairs.md` paired
the *rendering* of two voices of one track and stopped before its dual-data step; its difficulty (voices that change at different
moments) is smaller here, since the chain's stages have few branches and all voices are already rendered when it runs.

**One takeover, not ten patches.** Our program takes over where the machines end (`0x1c9448`, already ours: `ENTRY_SW`) and goes
back at the function's own exit (`0x1c9b33`), so it owns stages 1 to 13. The parameter code before it stays Elektron's.

**The driver owns the order.** For each pair: gather the lanes, run the stages in the order of section 1, write the stereo blocks.
A stage not rewritten yet is called as Elektron's own function, once for each lane, with that lane's state. FILTER 2 already
calls Elektron's filters from our code this way on the DN2. So the chain works in stereo from the first version, and each rewritten
stage only makes it cheaper. One constant a stage goes back to Elektron's.

**Our own passes become stages.** Inserts, ANALOG filters, FILTER 2 and the AMP switch hook into the chain today (`0x1c9448`,
`0x1c99b4`, `0x1c9a3a`). The driver calls them at the same places, first as they are (mono), then rewritten for pairs.

**Mono stays Elektron's sound, bit for bit** (`stockout`), unless the User decides otherwise for a stage. Both lanes do the same
arithmetic in the same order, so this is possible with dual-data.

## 4. What it should cost [E]

| 16 voices, multi-mode | instructions a block |
|---|---:|
| Elektron's stages today, mono | 39k [M] |
| Elektron's stages run twice for stereo, before any overhead | 78k |
| ours, mono (8 pairs at 1.6-2.4k) | 13-19k |
| ours, all stereo (16 pairs) | 26-38k |

If this holds, sixteen stereo voices cost the chain no more than sixteen mono voices do today. The inner loops above make about 50
instructions a sample; the estimate is 45 to 60 for a pair, with loading the pairs and their coefficients.

dn2mk2's right side costs 17,800 cycles a voice (its `docs/stereo-cost.md`). Elektron's stages are a small part of that; most
of it is saving and restoring state around each call. The pair format needs none of it.

**The chain is not the largest cost of stereo: reading the sample is.** dn2mk2 measured 10,000 cycles for a mono sample voice and
16,400 for a stereo one (v1.17, off its own pitch, runner). Sixteen: 160k (24 % of the DSP) against 262k (39 %). The sample reader
needs the same treatment: L and R share position and coefficients, which is dual-data's best case.

**Can sixteen stereo samples play at once?** A block is 667k cycles. Mixed sources, all from the runner, none from the DN2:

| | cycles | of the DSP |
|---|---:|---:|
| reading 16 stereo samples (dn2mk2 v1.17's reader) | 262k | 39 % |
| send effects, all three running (`cpu-look-2026-11-28.md`) | 180k | 27 % |
| routing and output (same) | 49k | 7 % |
| the chain: Elektron's stages on 32 lanes, plus its body | 94k | 14 % |
| **total** | **585k** | **88 %** |
| with our own chain (26-38k, body kept at 16k) | 533-545k | 80-82 % |

(Measured since, section 9: about 91 to 94 % with Elektron's stages.)

It fits on paper, tightly, with no inserts, FILTER 2 or other engines beside it, and stalls are not counted. The sample reader is
the largest part, so a faster reader decides how comfortable it is, not the chain.

## 5. Memory

- Pair buffers: 32 lanes x 32 samples = 4 KB of fast memory (2 KB today).
- History and coefficients: at most dn2mk2's 1.5 KB a stereo voice, so under 24 KB for sixteen; far less for our own stages.
- **Comb filters:** 32 KB more for each stereo voice (the right side's delay): 512 KB for sixteen, in the sample RAM.
- Room for the code in the DSP upload: to be measured with the first stage.

## 6. Risks

1. **The 2026-11-29 hang.** Retargeting the calls of stages 1, 3 and 5 to our bypass hung the DN2's DSP; the cause is unknown
   and the runner did not show it. Two facts narrow it: dn2mk2 patches the same three calls and its builds ran on testers' DN2s, so
   patching them is not fatal in itself; and this design does not patch them. It does not explain the hang.
2. **Stalls.** Dual-data loops with dependent products can stall on the real chip. Measure on the DN2 early, with the first stage.
3. **Pairing two mono voices** needs equal filter types and routing, and the comb and lowpass 4 read tables or delays at two
   different places. Those may gain only in stereo.
4. **R must also reach** the track outputs, Overbridge, FLEX's track source and the sends: some of them read the mono block after
   the chain (`0x1c2515`). Each reader is listed and checked before the first stereo build.

## 7. Stages of the work

1. **This document** and the measurement. The User approves the design.
2. **The driver, with Elektron's stages on up to 32 lanes** (the DT2's own method). Mono: the output bit for bit stock's. Stereo: R = L
   gives the mono run bit for bit. A test on the DN2 here: it proves the takeover and gives the first real load figure.
3. **The sample reader for L and R**, dual-data, since it is the largest cost. Measured against dn2mk2's reader first.
4. **The first rewritten stage: the DC blocker** (every voice, 660 instructions, simple), or leaving it out for samples as the DT2
   does (a change of sound: the User decides). Its real cost on the DN2 decides whether rewriting the other stages is worth it.
5. If so: multi-mode, overdrive, amp, base-width; then lowpass 4, equalizer, comb, legacy.
6. Our inserts, ANALOG filters and FILTER 2 in stereo.

Stereo works from stage 2. Stages 3 to 5 only make it cheaper, so none of them can block it.

From dn2mk2 we take: the stereo sample format (so its samples load), the way its reader makes L and R in one loop, and its checks
(R = L must give the mono run bit for bit). Not its wrappers. Note: it calls `0xb81526` the comb; by our reading that is
LEGACY LP/HP, and the comb is `0xb806f5` (32 KB delays). Its L and R may share one delay there: to test before reusing anything.

## 8. Built: the driver, mono (2026-12-24) [M]

`dnfw.voicechain`: `design.py` (the map: every stage's function, state and stride, the lane's words) and `driver.py` (`wr_vc`).
It takes over after the machines (`0x1c9448`) and gives back **before the amp** (`0x1c99b2`), not at the function's exit as section 3
planned: the inserts' and FILTER 2's hooks come after that point and work on all voices at once, so they stay as they are, and
so do Elektron's amp, ramps and pan for the mono voices. It runs one voice through every stage, then the next.

`scripts/sharc_voicechain_step.py`, stock 1.12 against stock 1.12 with the driver: every output word (main, tracks, FX returns, TDM,
Overbridge records), every voice's block before the amp and after the chain, and every word of the engine's L1 state are the same,
every block: two fixed cases (all six filter types; 16 effect routings; 16 voices heard) and three of random patches. A planted fault
is seen. Cost: +2.5k to 3.3k instructions a block over stock (0.4 to 0.5 % of the DSP), 1,228 bytes of code.

Not covered: a block length other than 32 (the driver then runs stock's chain), our own machines, inserts and FILTER 2 (the test
image is stock's), the DN2 itself.

## 9. Built: the right sides (2026-12-24) [M]

`right.py`, with the same `driver.py`: a voice whose bit is set in a mask runs a second lane on its own right block, by the same code and
Elektron's same stages. Mono voices keep their one lane.

- **Settings follow the left's**: each block, before the left's lane, the words the parameter code writes are copied; the words a stage
  keeps from block to block (its history) are the right side's own.
- **Resets**: stock clears a voice's stages when a note starts on a voice that still sounds (start byte `0x254BA4` and amp word `0x2547B4`,
  tested at `0x1c9336`), the rate reduction's when its routing changes, a filter's when its type does. The right side tests the same
  conditions. Comparing the left's values instead is wrong: a silent left's history is 0 before and after a reset.
- **The comb** has its own 32 KB delay. When a voice turns stereo while it sounds, the right delay starts empty (stock's own clear), so
  that voice's right comb rings from there on, not from the left's past.
- **A comb's clear keeps its old read place** (found and fixed 2026-12-24, in no build): stock clears a comb at a note on a sounding voice and
  when COMB - turns to COMB + or back, all but the place it last read from. The right side took that place from the left, so with the two
  sides at different places it differed from stock for two blocks. It now keeps its own whenever a comb ran on it in the last block
  (case "comb places note stereo", which fails without either half of the fix).
- **After stock's pan** (`0x1c9b33`), `wr_vt` runs the right block through the amp (from the left's amp state as it was before its own amp),
  the volume ramp and the fade, then the pan's right gain, into the voice's right output.

`sharc_voicechain_step.py`, 16 voices in the runner, every word the same as stock's: the right input = the left's (fixed, random, another
filter type and routing every block, voices turning mono and stereo); the left silenced and only the right playing (fixed, random, moving).
A one-bit change in one right input is seen, in that voice only. Without the comb's clear its test fails.

Cost for 16 right sides, instructions a block, no stalls counted: 60k with every voice on multi-mode, 70k to 82k with mixed filters and
effects (3.7k to 5.1k a voice, 9 to 12 % of the DSP). Section 4 allowed 39k: it left out the copied settings, the amp, the ramps and the
pan. Its total for sixteen stereo samples becomes about 606k (91 %) on multi-mode, up to 628k (94 %) with mixed filters, not 88 %.
3,480 bytes of code in all, 24 KB of L1 for the states, 2 KB for the blocks, 512 KB of DDR for 16 comb delays.

**Traps.** The runner steps a long-word access through an L2 index by twice the words (`sharc_dn2_fixups.py`, G14 covers L1 and DDR): with
the states in L2 the equalizer and lowpass 4 read other words. The states are in L1 here; what the DN2 does from L2 is not measured.
The chain loads its return address into I12 before its pan: a hook that calls after it must load it again.

Not done: no sample gives a right input yet (the test does); the track outputs, Overbridge, sends and FLEX still read the left only; our
machines, inserts and FILTER 2; the prototype's places in memory are not a build's; the DN2 itself.

## 10. Where the instructions go, and what can be saved (2026-12-24)

One steady block, 16 stereo voices, six filter types mixed, every effect at 0, stock machines [M, runner]: 381k instructions.

| | instructions a block | how it runs |
|---|---:|---|
| Elektron's machines, sends, routing, output (`0x1c2000..0x1c5000`) | 172k | not touched here |
| the filters, 32 lanes | 39.5k | 82 to 94 % in one-sample-at-a-time loops, 13 to 65 instructions a sample |
| our driver | 26.6k | about 14k in six plain gain and ramp loops of 3 instructions a sample |
| DC blocker, 32 lanes | 21k (660 a lane, section 2) | one sample at a time |
| overdrive, 32 lanes | 16.8k | runs in full with its drive at 0 |
| amp | 11.1k | called 38 times |

(Split by the code each instruction is in; the DC and base-width groups leak into helpers, so DC is given from section 2.)

**The sample reader's 39 % in section 4 is dn2mk2's, not ours.** Ours (`dnfw.sampler.fastread`) measured about 6,250 cycles a mono voice above an
idle slot on the User's DN2 (2026-12-22, `load-budget.md`), against the 10,000 used there. It does not use dual-data yet.

| step | sixteen stereo samples, of the DSP |
|---|---:|
| section 9's total, dn2mk2's reader | 91 to 94 % |
| our reader, simply run twice (16 x 12.5k = 200k, not 262k) | 82 to 85 % [E, from a DN2 figure] |
| our reader in dual-data, L and R sharing position and coefficients (7k to 8k a stereo voice) | 70 to 73 % [E] |
| L and R of a stereo voice in dual-data through gains, DC, overdrive and the filters (about 45k less) | 63 to 66 % [E] |

The order follows: the reader first, then the filters, DC and overdrive as pairs, then our gain loops (small, but trivial).

Only the DN2 shows stalls. Probes for the load test, on the DSP's own clock (EMUCLK): the reader, the left lanes, the right lanes, the
tail, a block; beside the load the build already reports (idle time over EMUCLK, `dnfw.perc.guard.meter`).

**Room:** the L2 gap `0x200AE400..0x200B5100` is the pool for engines loaded on use (`dsp.POOL_C_LO`), not free. The right sides' states
shrink from 24 KB to about 10.5 KB by giving the six filters one shared place (a voice runs one, and a type change copies it whole).

## 11. The stereo reader (2026-12-24; the User: "1 and 3 and then test", this is 1)

`dnfw.sampler.pair`: a stereo sample's two sides made at once, left on PEx, right on PEy. In no build yet: `Layout.right` is None, and
`smp.asm` is byte for byte what it was.

- **Format:** `FMT_I16S` = 2, one word a frame, the left int16 low, the right one high (De-Pattern's stereo builds' format too). A build
  without the stereo reader refuses the entry and plays it as an empty slot.
- **Method:** the frames lie L, R, L, R in L1, so each lane reads its own; a coefficient reaches both lanes by one broadcast load
  (MODE1.BDCST1, through I1). Stock uses that mode once, in its sine (sw 0x1c10ef). Each lane's operations are the mono
  reader's in the mono reader's order.
- **Proof, model:** `test_sampler_pair`: 40 random settings over the five reader machines, each side word for word the mono
  reader's block of that side; mono samples unchanged; mono and stereo notes cutting each other; a blown side silences both.
- **Proof, assembled:** `scripts/sharc_pair_step.py`: ten cases in the runner, every word the model wrote; a flipped coefficient is seen.
- **Broadcast loads are new in the runner** (`sharc_dn2_fixups` G19) and rest on the manual's description and stock's one use. **Neither they nor
  our dual-data code have run on the DN2.**
- **selas** writes `DM(I0, 2)` (step the index) as `DM(2, I0)` (an offset): corrected and checked in `sharc_waverider_m3.fix_post_imm`.

One voice, one block, in the runner (cost: instructions + 0.9 x (4 L2 + 10 DDR), the clock model):

| | instructions | L2 | DDR | cost |
|---|---:|---:|---:|---:|
| mono, a fifth up | 4,037 | 386 | 28 | 5,679 |
| **stereo, a fifth up** | **3,641** | 386 | 56 | **5,535** |
| stereo, own pitch | 3,581 | 386 | 41 | 5,340 |
| stereo, a 100-frame forward loop | 3,758 | 386 | 74 | 5,814 |
| stereo, a block that crosses a backward loop's edge | 16,642 | 578 | 192 | 20,451 |

Sixteen stereo voices: about 89k of the 666,667 cycles, 13 % of the DSP. The whole voice's code grows by 2,872 B.

Still tick by tick, as the mono reader's same blocks are: a backward loop's edge, a loop under 16 frames, a rate over 3.9 frames a tick,
the last block or two of a sample. Not done: STRETCH (it still reads mono frames only, so it must not be given a stereo sample yet), the ColdFire side.

## 12. Both sides at once (2026-12-24; the User: "1 and 3 and then test", this is 3)

A stereo voice's stages before the amp now run once, left on PEx and right on PEy (`pairs.py`). In no build yet.

- **A stage is its arithmetic** (`stages.py`), one sample, every operation in stock's order. **A search packs it** into instructions
  (`kernel.py`, `scripts/voicechain_schedule.py`), and the result is kept in `schedules.py`. `kernel.replay` reads the packed code back as
  formulas and refuses it unless it is the stage again. If the DN2 shows stalls, the search takes a delay between a result and
  its use (`--lag`); the arithmetic stays.
- **Settings are the left's**, read once. Each side keeps its own history. The right side's copy of the settings is gone but for the
  stages below that still need it.
- **Still one side after the other, by stock's functions:** the amp and the ramps after it. (The comb, bit and rate reduction were too:
  section 15.)

Instructions a sample in the loop, both sides, against stock's two lanes:

| stage | ours | stock x 2 |
|---|---:|---:|
| DC blocker | 4 | about 40 |
| overdrive | 11 | 28 |
| base-width | 7 | 10 |
| multi-mode | 18 | 34 |
| equalizer | 22 | 64 |
| legacy LP/HP with its crossfade | 16 | 36 |
| lowpass 4 (12 of ours are its table) | 67 | 130 |

**Sixteen right sides cost 20k to 37k instructions a block** (runner, 5 blocks a case), against 60k to 82k in section 9.

**Proof** (`scripts/sharc_voicechain_step.py`, 15 cases): both sides are stock's words, with fixed, moving and random settings and with voices
turning mono and stereo while they sound; both planted faults are seen. Left out of the comparison: three words of multi-mode's state that
stock writes and nothing reads (`design.MM_SCRATCH`).

**The runner misreads one of stock's moves.** It takes the short `R0 = DM(I0, 7)` (Type 4b, l x w = 1 1 1) for a long word, which also writes
R1. Stock's equalizer keeps its first setting in R1 across eight of them, so in the runner it filters with another setting. With one word
(`sharc_dn2_fixups` G20) the formula read from the code gives stock's output bit for bit. The DN2 does the same
(section 14: 65,000 words of its equalizer, 0 differ from the formula). Since 2026-12-25 G20 is on in every run; results before that have an equalizer that is not the DN2's.

## 13. Measured on the DN2 (2026-12-24)

A test build (branch `claude/stereo-load`, bcb0b4e1, never merged as is), run as a Multitone guest for about four minutes: Wishes
2.0.1 with our chain beside stock's. It changes mode every 2.7 s. The right input is a copy of the left, the right output is compared with
stock's own right output, then dropped. Times by EMUCLK, in cycles a block (a block = 666,667). An empty project: the default machine on
all 16 tracks, a 16-note chord struck again every ~3 s for 45 s, one note a track.

| mode | chain | right gains | worst block, both | DSP load | words compared | differ |
|---|---|---|---|---|---|---|
| stock | 48,488 | 0 | 54,120 | 69.1 % | | |
| ours, 0 right | 52,566 | 0 | 58,224 | 70.5 % | | |
| 4 right | 60,324 | 3,012 | 71,073 | 72.7 % | 1,204,992 | 0 |
| 8 right | 64,223 | 5,759 | 79,839 | 74.0 % | 3,145,728 | 0 |
| 12 right | 67,989 | 8,799 | 87,149 | 75.5 % | 3,389,184 | 0 |
| 16 right | 68,328 | 11,475 | 92,603 | 76.4 % | 4,194,304 | 0 |

- 16 right sides: 31,315 cycles a block more than stock's chain (4.7 % of the DSP) by the chain's own stamps, 7.3 % by the DSP load, which
  also holds the test's copies and comparisons. With nothing playing: 40.3 % -> 48.8 %.
- Ours with no right side is 4,078 cycles slower than stock's (0.6 %).
- Our loops on copies of one voice against stock's real chain: multi-mode 278,528 words and legacy 507,904 words, 0 differ.

**Not measured:** the stereo sample reader (section 11) was not in the build; the equalizer (and so G20), lowpass 4 and the combs did not
come up in this project; no sample, insert or send FX load; nobody listened.

## 14. The second load test on the DN2 (2026-12-24, test build e397de51): 16 stereo samples fit

New in it: 16 voices of the stereo sample reader (`voicechain/bank.py`, playing noise the DSP makes itself), the right sides' memory in L1, a
timer a stage, and the filter types turned inside the DSP so that every filter with a loop of ours is checked. Sixteen quiet notes, stock
machines, no inserts, no FILTER 2, no combs; cycles a block of 666,667:

| mode | chain | right tail | reader | DSP load, silent | DSP load, 16 notes |
|---|---:|---:|---:|---:|---:|
| stock | 48,478 | 0 | 0 | 40.8 % | 69.4 % |
| ours, 0 right | 51,326 | 0 | 0 | 41.2 % | 70.1 % |
| 16 right | 63,745 | 10,535 | 0 | 47.1 % | 75.2 % |
| 16 stereo read | 48,305 | 0 | 106,416 | 57.2 % | 86.1 % |
| 16 mono read | 48,495 | 0 | 103,088 | 57.3 % | 86.3 % |
| all 16 stereo | 64,224 | 10,595 | 107,566 | 64.2 % | **92.2 %** |

- **It fits, with 8 % left.** No block was lost. What a real project adds (inserts, FILTER 2, sends in use, combs) was not in it.
- **Reading is the large part:** 16 % of the DSP, and mono costs what stereo does. The next saving is there, not in the chain.
- **L1 against L2** (section 13): the chain and the right tail together went from 79,803 to 74,280 cycles, 7 % less.
- **A stereo voice, by stage:** base-width 1,239, filter 1,096, overdrive 781, DC blocker 336, settings 276, gather 194, deal 165, after 83.
- **All 16 samples started in one block:** 239,000 cycles in stereo, 683,000 in mono, more than a block. **The mono figure is the test's own
  doing:** its mono turn follows its stereo turn, so the samples change format under notes that still fade out. Runner, 16 voices in that
  block: 326,000 instructions more that way; an ordinary retrigger over a sounding note 71,000 (mono) or 76,000 (stereo), as the old note
  and the new one both play for one block.
- **Where the reader's instructions go** (runner, 16 stereo voices, 58,214 a block): the interpolation 51 %, its coefficients read from L2
  12,288 times a block; the decimator 15 %; the copy from DDR 6 %; set-up the rest. Mono: 64,962, in the same proportions.
- **The arithmetic is right on the chip:** multi-mode, equalizer, lowpass 4 and legacy, 65,000 words each with notes, 0 differ; the stereo
  reader against the mono one, 1,048,064 words, 0 differ. **So G20 is what the chip does** (section 12).
- **Rule found: stock's chain must never run between two stereo blocks of ours.** "All 16 stereo" differed from stock for its first 0.7 s, then never
  again: a right side starts from the left's state only after our chain played that voice in mono (`design.R_TYPE` = 0), and here stock's
  chain had run in between, so the right went on with old history. A build that switches chains must zero R_TYPE for every voice.
  (Read from the code and from when the words differ; not repeated in the runner.)

## 15. The combs, rate and bit reduction, both sides at once (2026-12-24)

The last three stages that dealt the block back to two mono blocks and called stock's function once a side (`combs.py`, `rates.py`;
the loops of the comb and of bit reduction are `kernel.py`'s schedules). In no build, not run on the DN2.

Instructions a block for one stereo voice, all of a stage's code, in the runner (it counts instructions, not cycles; case "routes", effects
at half):

| stage | estimate before | ours | stock's function x 2 | before, with the dealing and the calls |
|---|---:|---:|---:|---:|
| comb (types 4 and 6) | 1,000 to 1,200 | 1,140 (1,066 to 1,390) | 3,060 | 3,352 |
| rate reduction, on | 270 | 320 | 1,032 | 1,324 |
| bit reduction, on | 430 | 463 | 650 | not measured |

In the loop, a sample, both sides: comb 24 (stock 2 x 47), rate reduction 6 (2 x 14), bit reduction 11 (2 x 7.5). The comb reads each
word of its delay once where stock reads it twice: 214 DDR accesses a block for both sides, against 448.

**The comb's delays: one index register a side.** The two sides' places differ (a right side starts at 0 when its voice turns stereo), and
the left's delay is stock's own, which a mono voice goes on using. Interleaved delays would need equal places and a copy of 32 KB at
every change. So the arithmetic is in dual-data mode and the six moves (a side: one word written, two read) are not: 10 of the 24
instructions, four of them the change of mode and back. The distances to the old place and to the write are in M0..M3.

- **No wrap in the loop:** the block is cut where a place reaches the end of a delay (about 140 instructions more for each cut, up to
  three a side every 256 blocks).
- **Stock's clear is kept:** after it a delay counts as empty until its first turn is complete, and stock then plays 0 for a place not
  written yet. That answer is the same all along a piece, so it is a mask made once.
- **A delay of 1 sample,** or an old read place that a clear left just before the write, reads the word written in the same sample. Such a
  piece runs a second loop, 30 instructions a sample, that reads both words anew. The 1,390 above is this one.

**Rate reduction** counts down to the next sample taken instead of up from the last, so the zero flag decides. **Bit reduction** has
stock's +4 dB in its loop, and its factors of two in the constants; its gain over stock is the smallest, since stock's loop makes
two samples at once already.

**Proof** (`scripts/sharc_voicechain_step.py`): all earlier cases, and two new ones. "comb places stereo" sets each comb's write place, old
read place, delay (1 to 8,191) and "empty" word anew every block, at the ends of the delay above all, the two sides at different
places, against two stock runs. "rates alone" changes both amounts every block, 0 and the ends included.

**Traps.** Outside a hardware loop selas packs `R4 = DM(M0, I4)` (the index stays) into a 16-bit form that moves the index; inside a loop
it is right. `S4 = DM(I5, M6)` is the reverse: outside a loop the index stays. Used here in loops only. The runner refuses the short
`R0 = R0 + R8` (`R0 = R8 + R0` is read right).

Our chain's code: 11,628 B (9,304 before). No code calls stock's stage functions for a stereo voice any more, but the amp.

## 16. Two mono voices at once (2026-12-24)

**Built, in no build, not run on the DN2.** `match.py` finds the pairs, `pairs.py` runs them; `combs.py` and `rates.py` (section 15) take a
setting a lane too. The chain without right sides' memory (`driver.program` with no `right`) is still stock's functions, a voice at a time.

Goal: the chain cheaper than stock's for mono voices too. Today a mono voice runs stock's functions (section 13: 52,566 cycles against 48,488).

**A pair is two lanes, A and B, each with its own settings and its own history.** The loops (`schedules.py`) do not change: they already keep
every constant and carried value as a pair in memory or in a register and its PEy twin. Only what stands around them changes: each lane's
settings go to its own half. The stereo case is the same code: lane B's *settings* are the left's state, its *history* the right side's own.

- **State stays where stock keeps it.** Every value a stage carries is read from the voice's own stock state before its loop and written back
  after it. So a voice's partner can change every block, and nothing is copied or reset when it does.
- **Pairing, each block, from scratch:** voices with the same filter type and the same three routing bytes first; then what is left with the
  same routing but another type (their common stages run as a pair, their filters by stock's functions, one lane after the other); a voice
  still left alone runs as a pair with itself (both lanes do the same work and write the same words). Two routings are never mixed.
- **A routing byte that is neither 0 nor 1** (none seen): stock then runs that stage nowhere. Such a voice runs alone, with that stage nowhere.
- **Stereo and mono mixed:** a stereo voice is a pair already and is never matched with another voice. Mono voices pair among themselves.
- **Still stock's functions**, one lane after the other: two different filters in one pair (COMB - with COMB + is one filter); bit or rate
  reduction on in one lane only (whether they are on is not matched). The amp and what follows it.

**Fewer instructions around the loops, for stereo too:** a value goes from the state straight to its register and its PEy twin (2 instructions,
not 5); only what the loop reads from memory goes to the frame; ramps are worked out once for both lanes; the routing bytes are read once a
block, four voices at a time; nothing is restored after a loop. Not done, by rule: work skipped because a setting did not move or an effect is
at 0. It would not help the worst block.

**Instructions a block [M], 16 voices, all with one filter, effects at 0, from the machines' end to the amp.** The runner counts instructions, not
cycles. "Before": mono by stock's functions a voice at a time (section 8), stereo as section 12 left it.

| filter | stock, 16 mono | ours before, mono | **ours now, mono** | ours before, 16 stereo | ours now, 16 stereo |
|---|---:|---:|---:|---:|---:|
| multi-mode | 38,781 | 41,976 | **15,754** | 40,680 | 32,818 |
| equalizer | 47,373 | 50,536 | **17,130** | 44,248 | 35,634 |
| lowpass 4 | 64,461 | 67,672 | **29,218** | 67,656 | 59,970 |
| comb | 53,341 | 56,616 | **19,328** | 82,440 | 39,936 |
| legacy LP/HP | 39,677 | 43,032 | **15,530** | 40,552 | 32,674 |

A multi-mode pair: filter 626, overdrive 482, base-width 254, DC blocker 165, gather 134, deal 133, the job's words and routing tests 80; matching
the 16 voices 670 once a block.

**What was saved around the loops, for stereo too:**

- An overdrive after the filter has stock's x 16 and x 1/16 in its own loop (`over_after`, 13 instructions a sample; 11 and two gain loops before).
- A right side that starts, or is reset by a note, takes only the history words from the left, not the whole states: its settings are read from
  the left's. That is the block where many notes start together.
- The bytes a right side follows are read with one address and shift.

**Base-width carries no value through memory any more.** It took 1,239 cycles a stereo voice on the DN2 (section 14) for about 255 instructions, far
more than any other stage by instruction (the filter 1.8 cycles, overdrive 1.6). It was the only loop that read a word 4 instructions after
writing it; that value is now in a register, still 7 instructions a sample. That this was the reason is a **guess**: only the DN2 can tell.
Legacy (5 and 6 instructions apart) and overdrive (10 to 12) carry a value through memory too and are unchanged.

**Cycles [E].** The stage times of section 14 (a stereo voice, the same loops) without its settings: 3,894 a pair, so
8 pairs about 31,000, about 32,000 with the matching, against stock's 48,478 [M]. If base-width falls to the others' cycles an instruction, about 26,000.

**The worst split.** Eight routings, each with an odd number of voices, leave 8 voices alone: 12 jobs, not 8,
about 47,000 cycles by the same [E], or 38,000 with base-width as hoped. Voices alone because of a routing byte that is neither 0 nor 1 would make 16 jobs; none was ever seen. A pair with two
different filters costs both of stock's functions and a deal and gather more.

**Proof** (`scripts/sharc_voicechain_step.py`, 28 cases): every word before the amp, the track buffers and stock's states are stock's in all
"pairs" cases: the filters and routings fixed, moving every block, and at random ("wild": partners change, voices stay alone); routing bytes and
filter numbers stock never has ("odd"); three random sets of frames; other rate and bit reductions every block, 0 included; the combs' places
at the ends of their delays, another delay a voice. The jobs found are compared with a model of the matching (`match.plan`) every block. A
wrong word in one lane is seen ("pairs control"). In the cases that are not random the main mix is silent; the words before the amp are not.

**Needs, for a build:** a lane is 21 words (`design.LANE_WORDS`), the work memory 0x200 bytes of L1 (`pairs.WORK_BYTES`), `Right.match` 0x1A4 bytes that
start as zeros (`match.MATCH_BYTES`), code 10,168 B for all of it, right sides included. Section 14's rule holds: stock's chain must not
run between two blocks of ours while a voice is stereo.

## 17. The third load test on the DN2 (2026-12-24, test build 23b9c17f): mono pairs, the packed reader

Slot 20 as a guest, in silence and with 16 quiet FM TONE notes (some had faded: 10 of 16 blocks sounding when looked at, so the loads "16 notes" are
below those of 16 held notes and are not comparable with section 14's). Cycles a block of 666,667 for the 16 voices' chain:

| filters | stock | ours, mono | saved | worst block, stock | worst block, ours |
|---|---:|---:|---:|---:|---:|
| one for all | 44,411 | **25,502** | 43 % | 66,751 | 26,540 |
| four | 56,382 | **30,674** | 46 % | 57,986 | 31,790 |
| unlike pairs | 59,227 | **36,808** | 38 % | 61,565 | 47,150 |
| combs | 65,564 | **35,764** | 45 % | 68,514 | 75,790 |

- **The whole DSP's load agrees,** in silence: 38.6 % with stock's chain, 36.0 % with ours (2.8 points expected from the cycles).
- **Base-width: the guess of section 16 held.** 1,239 cycles a stereo voice before, 445 now, with no value carried through memory.
- **Stereo:** 16 right sides 49,780 + 10,071 after the pan; four filters 59,556 + 10,046; combs 67,022 + 10,068.
- **The packed reader:** 74,497 cycles for 16 stereo voices (106,416 before), 70,516 for 16 mono ones (103,088 before).
- **All 16 stereo:** 134,362 cycles against stock's 44,411 mono; the DSP at 72.9 % against 56.9 %. No block lost.
- **The arithmetic:** four filters against stock, 118,000 words each with notes, 0 differ; right outputs 3,145,728 words, 0 differ; the reader's check 2,095,104,
  0 differ. Of the combs' right outputs only 1,536 words were compared: not proved on the chip.
- **One block of 638,538 cycles in "16 mono read"** is section 14's: the test changes the samples' format under notes that still fade out. A real build
  must not do that: a fading voice has to keep the format it started with.
- **The combs' worst block is above stock's** (75,790 against 68,514): explained in section 25, not fixed.

## 18. Stereo samples from a track

**Built (`DN2_CHAIN` and `DN2_STEREO`, both on by default), run in the SHARC runner only, not on the DN2** (2026-12-24). With either switch off
every generated file is byte for byte what it was. `src/dnfw/sampler/stereo.py` holds the switch, the memory and the mono list.

A track on a sample machine whose pool entry has format 2 plays its left side into its voice's own block, as a mono one does, and its right side into
`live.right().blocks + 0x80 * voice`. Bit v of `live.MASK` is set in exactly the blocks where voice v has a right side. wr_smp clears the mask before its
first voice, so a voice that ends, is left out by the frame guard or turns to another machine has no bit. A pass that the audio task skips runs neither
wr_smp nor the chain.

**What each machine plays:** ONESHOT, SLICE, GRID, WERP and REPITCH in stereo. STRETCH has a reader of its own with no stereo form: it plays (left + right) / 2.
FLEX plays the recordings, which are mono int16; float32 is mono.

**A voice with no right path** plays (left + right) / 2 and leaves its bit clear. The list is one function, `stereo.allowed`: an insert before the chain on
its track, an ANALOG 2 filter in the place of its stock filter, a slot that plays no track. FILTER 2 has its right path. What comes after the pan
is stereo already. The inserts' pass sets the word the list reads after the sample machines have run, so for one block after an insert is
put on, the right side is still heard without it.

**An entry that changes under a voice.** The sampler already took the format, the frames and the length at the note and kept them through the old
note's fade, for mono too. The 638,000-cycle block (section 17) had another cause: a mono note added to a stereo note's fade went through the stereo reader
one tick at a time. It now renders as any mono note does and is then added to both sides.

**Code.** The reader did not fit wr_smp's room (26,864 B of 24,000), so wr_smp has a second span, `smpst.asm`: the reader, STRETCH's read and what seldom
runs. wr_smp is 23,570 B, smpst 3,942 B.

| what | where | bytes |
|---|---|---:|
| smpst's code, room for 4,352 | L2, the end of PERC's span (the lamps lose it) | 3,942 |
| the right decimators | L2, after it | 768 |
| the old left side while a mono note renders, and its flag | L1, 0x31BC30 | 132 |

**Proved in the runner:**

- `sharc_pair_step.py`: 26 cases of one voice, every word the model writes; one flipped coefficient is seen.
- `sharc_stereoplay_step.py`, on the build's own DSP image, 16 voices, every sample machine, entries that change under a fading note: each side is the
  mono reader's word for word, the mask is right in every block, one changed frame is seen.
- The same step's mono pool gives the same words on an image without the switches.
- `test_sampler_stereo.py`: every change between stereo, mono and float32 at a note, against the mono reader, in the model.

**Cost of wr_smp** for 16 equal voices at a sample's own pitch, in the runner. Cycles are an estimate: instructions + 0.9 x (4 L2 + 10 DDR reads).

| 16 voices | held: instructions | held: cycles | a second note on all: instructions | cycles |
|---|---:|---:|---:|---:|
| mono | 73,149 | 104,000 | 153,501 | 212,000 |
| stereo | 61,607 | 119,000 | 125,071 | 232,000 |
| mono over stereo | 61,607 | 119,000 | 140,049 | **244,000** |
| stereo over mono | 73,149 | 104,000 | 144,235 | 243,000 |
| stereo, no right path | 60,951 | 109,000 | 128,303 | 226,000 |
| STRETCH, mono | 128,448 | 161,000 | 250,569 | 313,000 |
| STRETCH, stereo (its mean) | 123,328 | 156,000 | 240,345 | 302,000 |

**Not done:** nothing here ran on the DN2 (with the chain that plays the right sides, in the runner: section 21). A loop under 16 frames still goes tick by
tick: about 18,000 cycles a voice in every block it sounds (one voice in the runner), so 16 of them would be near 290,000 [E].

## 19. The reader's coefficients in L1

2026-12-24. Two changes to the sample reader (`dnfw.sampler.fastread`, `pair`, `packed`). Every output word and every word of a voice's state is
what it was. Not on a DN2 yet.

**The table.** The interpolator's 256 rows of 6 coefficients (6,144 B) lay in L2 (`0x200A0000`). They are now the first span of L1 block 2,
`0x300000..0x301800` (`dsp.SMP_TABLES_DM`). `smp.asm` was the only object of a build that read the old place, and none of the nine lamps
released with 2.0.0 names it, so `0x200A0000..0x200A1800` in L2 is free.

L2 reads a block that go:

| 16 voices | held | all struck again |
|---|---:|---:|
| stereo | 6,144 | 12,288 |
| mono, between the steps 1/2, 1/4, 1/8 | 6,144 | 12,288 |
| mono at those steps | 192 or more (the rows were copied once) | twice that |

**A correction.** The proposal counted 12,288 reads for 16 held stereo voices and 44,000 cycles. The runner makes a SIMD instruction's two passes one
after the other and so counted each broadcast load twice; the DSP reads once for both sides. With the same 3.6 cycles a read [E] it is about
**22,000 cycles** a block held (3.3 % of the DSP) and 44,000 when all 16 are struck again.

**Is the memory free?**

- Stock's boot stream loads nothing into block 2, and its init leaves no word there that is not 0 [M, the runner].
- Stock 1.12's 20,782 decoded 48-bit instructions hold one constant in block 2's range, `R2 = 0x300000` at sw `0x1cb5d5`, an argument of a call
  whose use was not followed; the 78 others are shift fields. In block 1's range there are 681. A pointer made in other ways would not be seen.
- In the runner nothing but `smp` touches it: stock and our build over 12 random blocks each, and the runner's whole `smp` step.
- Stock's stack is in block 0. The stack and the receive frame at `0x300000` were the runner's own; the frame is now where the DSP's is
  (`PARK_R12_LO`), the stack 0x100 lower.
- On the DN2, data in block 2 is proven from `0x301A80` up (the load tests, P-I's lines, FILTER 2). **For `0x300000..0x301800` itself there is no
  such proof**, only builds of 2026-09 that had code there.

**No new conflict in L1.** The frames, the decimators and the work buffers are in block 1, the table in block 2, and no instruction of the loops has two
data accesses.

**Fewer instructions.** One voice, a block, in the runner (instructions, not cycles):

| a voice | before | now |
|---|---:|---:|
| mono, a 48 kHz sample at its own pitch | 3,796 | **2,336** |
| mono, a fifth up | 2,479 | **2,368** |
| mono, struck again | 6,245 | **5,114** |
| mono, a block that passes its loop's end | 10,167 | **2,473** |
| mono, playing up to a loop that starts later | 16,131 | **2,394** |
| stereo, a fifth up | 2,780 | **2,755** |
| stereo, struck again | 6,706 | **5,850** |
| no note | 421 | **373** |

- **A forward loop is laid out in a row** for mono too, as the stereo reader did, from before the loop's start as well (loops of 16 frames or more).
- **Upstream's fast PCM reader is gone.** It made the ticks at the steps 1/2, 1/4 and 1/8. The packed ticks are faster at each (model: 2,527, 2,495
  and 2,479 against 3,763, 3,391 and 3,247). Its scratch, L1 `0x31BC30..0x31BDF4`, is free, but the
  memory meter still counts it: the ColdFire code has the sum built in (`dspmem.figures`), so `dsp.py`'s entry goes when that code is next generated.
- **The int16 frames** become floats at 4 instructions for two; **a fade** takes 2 a sample or pair, a retrigger's sum 3 mono and 7 stereo.
- **One 2^x a voice**, of the pitch or of TUNE alone, not both.

`smp.asm` is 23,674 B (23,856 before; its room holds 23,936).

**Still tick by tick,** about 16,000 instructions a voice: a block that passes a **backward** loop's end (its position skips a frame there, so its frames do
not lie in one row) and a loop shorter than 16 frames. Sixteen such voices would take 260,000 instructions a block, as before.

**Proof:** `sharc_pair_step.py` (14 cases, one a control that must differ), the runner's steps `smp`, `garbage`, `wipe`, `map`, `smpcost`, `stockout` and
`scratch-1`, the hardware rules, and in the model each path against the tick-by-tick one, with loops from 24 random cases.

**For the DN2 to show:** that the table reads back right at `0x300000..0x301800` while everything plays, and the cycles saved.

**To change elsewhere:** `test_dsp_claims.py` needs a claim for `0x300000..0x301800` (`dnfw.waverider.dsp`) and can drop those for `0x200A0000..0x200A1800` and
`0x31BC30..0x31C000`; `docs/research/coldfire/memory-map.md` has four rows on these places.

## 20. What is left, by cost (2026-12-24)

Where a block of 16 sounding voices goes, stage by stage [M: `scripts/prof_engine_phases.py`, the runner, this tree's ordinary build, two blocks after the
notes started]. **Instructions, not cycles:** the runner keeps the track buffers in DDR, a real build in L1. Four runs, 16 voices of one stock machine each
(FM TONE runs its code but renders silence in the runner). "Two at once" is the share of the stage's instructions that runs in dual-data mode today.

| stage | whose | instructions a block | two at once today | what two at once could save |
|---|---|---:|---:|---|
| stock machines' render | Elektron's | 122,000 to 149,600 (7,600 to 9,400 a voice) | 0 to 5 % | the most by far: up to about half, 60,000 to 75,000 [E]. Each machine is a rewrite of its own, bit for bit |
| sends and the FX | Elektron's | 44,900 | 4 % | 10,000 to 20,000 [E]; but 15,000 of its accesses are to DDR, which dual-data does not make faster |
| the chain | stock's, ours with `DN2_CHAIN` | 38,900 | 8 % | **done:** ours in pairs is 15,800 (section 16) |
| settings (each voice's parameters) | Elektron's | 22,900 to 37,200 | 0 % | little [E] |
| routing | Elektron's | 29,300 | 10 % | up to 10,000 [E] |
| output, Overbridge records | Elektron's | 14,600 | 16 % | up to 5,000 [E] |
| **our fixed work, none of our machines playing** | ours | 13,400 | 0 % | 2,000 and more: see below |
| amp, volume, fade, pan | Elektron's | 11,100 | 0 % | **the pan done,** 3,700 (section 23); the amp (4,200) and the volume (1,200) are left |
| unpack | Elektron's | 7,500 to 9,300 | 1 to 5 % | little [E] |
| **all of it** | | 313,000 to 348,300 (stock: 298,900 to 334,300) | | |

[E] is an estimate from the share that is not yet in dual-data mode; nobody has read those loops for it. What a project adds:

| stage | whose | cost | two at once |
|---|---|---:|---|
| FILTER 2, 16 mono voices | ours, on Elektron's filters | 30,500 (MULTI-MODE) to 54,800 (LOWPASS 4) | **done:** 20,600 to 32,700 (section 22) |
| FILTER 2, the ANALOG types, 16 voices | ours | 61,500 to 68,700, the SVF loud 89,700 to 122,700 | **done:** 40,400 to 76,300 (section 24) |
| an insert, a voice | ours | the frame guard sets aside 2,700 (GATER) to 11,400 cycles (CHOR), FDN8 18,500 | not looked at |
| the sample reader, 16 voices | ours | 42,600 (70,516 cycles on the DN2, section 17) | packed; its time is DDR |
| one of our machines, a voice | ours | 8,700 (PLAITS HH) to 29,000 (TB303) (`dsp-cost.md`) | `voice-pairs.md` |

**By size, what is ours to change:** FILTER 2 in pairs (10,000 to 23,000), the ANALOG types in pairs (21,000 to 46,000), our fixed work, the pan. All done but our fixed work.
Elektron's code may only change bit for bit; the machines' render is the one big number left, and nothing here has started it.

**Our fixed work** is paid by every project. 7,200 of the 13,400 are the sampler's pass with no sample voice, and 3,200 of those are the level meters: the
largest size of 20 blocks of 64 words, ten instructions for eight words (`sampler.program._lv_maxabs`). In dual-data mode that loop needs about
half [E]. MACHINEDRUM's pass takes 3,800, the ANALOG filters' 1,400, RIFT 650, the inserts 370.

Sends up or down made no difference in instructions: stock runs its FX in every block.

## 21. The chain in an ordinary build

**Built (`DN2_CHAIN`, on by default), run in the SHARC runner only as an ordinary build** (2026-12-24; what ran on the DN2 was the load test's build, section 17).
Off, every generated file is byte for byte what it was. `src/dnfw/voicechain/live.py` holds the switch and the memory; `scripts/gen_voicechain.py` writes the code.

**Entry.** PERC's code ends in a jump to stock's chain (`ping.asm`). With the switch on it goes to `wr_vc` instead, for all 16 voices, and stock's
instruction at the chain's tail jumps to `wr_vt`, which writes the right outputs after the pan. The pan itself is ours too: a third JUMP, to `wr_vp` (section 23). Stock's own chain never runs, so the rule of
section 14 holds by itself.

| what | where | bytes |
|---|---|---:|
| the code, 10,592 B with the pan of section 23, room for 10,752 | L2, the end of PERC's span (the lamps lose it) | 10,752 |
| the right sides' state (0x120 a voice, 24 KB in the load test) and their blocks | L2, after the code | 6,784 |
| the lanes | L2, the end of PERC's scratch claim | 2,688 |
| the pairs' work memory, the mask, the match words | L1, from 0x301A80 | 1 KB |
| the right combs' delays, loaded as zeros (`live.ddr_spans`) | DDR, from 0x81F80000 (the lamps' DDR pool ends there) | 512 KB |

With both switches on the lamp pool has 225,536 B.

**Proved in the runner, on the build's own DSP image:**

- Section 14's 29 cases with the right sides' state packed, the controls included.
- `sharc_stereoplay_step.py`, "whole path": sixteen tracks, from the pool through the reader, the chain, the amp and the pan. A stereo track's left output is
  the left side's mono run, its right output the right side's, word for word in every block; a mono track is the same in all three runs. One changed frame is seen
  on that track's right output only.

**The other bus.** Stock also makes a bus from the voices' blocks before the chain (0x259F68, sharc/link-research.md section 7), the same mono block on both sides.
For a stereo track it carries the left side twice. What reads it and whether it should carry the right is open.

## 22. FILTER 2 on two mono voices at once (2026-12-24)

**In the build (`DN2_CHAIN`, on by default), not run on the DN2.** `src/dnfw/filter2/twos.py`, its memory `src/dnfw/filter2/sides.py`. Without the
switch the generated code is byte for byte what it was.

**How.** Before the mono pass, one look at the 16 slots pairs each ON slot of TYPE 1 to 6 with the next one that has the same filter loop (both combs
share one) and the same BW.RT. A pair's settings are made by the mono pass's own code, a voice after the other. Its input, band, filter and mix
then run on one block of pairs in dual-data mode, by the loops the stereo voices use. Each voice keeps its own state where it always was, so partners may change every
block. One voice may be in series and the other in parallel.

**What stays with the mono pass:** a slot without a partner (the ANALOG types pair since 2026-12-25: section 24), a slot that waits after a refusal, and a pair that the frame's deadline does not let
in. The mono pass then admits each of those two by its own bound, so an overload is handled by today's rules.

**Instructions a block** [M, the runner; a steady block with the slots ON less the same with none, in series]:

| voices ON | today | in pairs | saved |
|---|---:|---:|---:|
| 16 MULTI-MODE | 30,532 | **20,611** | 9,921 |
| 16 LOWPASS 4 | 54,820 | **32,715** | 22,105 |
| 16 EQUALIZER | 39,956 | **22,803** | 17,153 |
| 16 COMB - | 49,828 | **26,867** | 22,961 |
| 16 LEGACY | 34,052 | **22,787** | 11,265 |
| 16 COMB + | 49,940 | **26,907** | 23,033 |
| 16, four types | 39,840 | **24,729** | 15,111 |
| 5, no two alike | 13,264 | 13,718 | -454 |
| 1 | 2,167 | 2,465 | -298 |

Two voices in PAR cost a pair 153 more. The last two rows are the price of the look when it finds nothing.

**Memory:** the voice chain's work memory (`pairs.WORK_BYTES`, free again by then) and `twos.BYTES`, 556 bytes of L1 (604 with section 24), of which 456 are the ones a stereo FILTER 2 needs
too: both may use the same place. Nothing to zero at power-on, no state of its own. **Code:** the unit is 11,744 B against 4,248;
with stereo voices too 16,210 B (12,784 without the pairs), the loops there once.

**Proof** (`scripts/sharc_f2pairs_step.py`): today's code and ours on the same state, blocks, notes and words; every voice's block, every word FILTER 2 keeps, the
registers the chain gets back and the combs' delays are the same. Nine cases: the types fixed, in series, parallel and mixed; partners that change each block; settings and
types at random, the ANALOG ones between them; all voices on one type; infinities and NaNs; slots refused by the deadline. The pairs that ran are counted and
are as many as the words ask for. Two controls are seen to fail: one bit of an input, one bit of a history. Stereo voices and pairs in one unit:
`sharc_f2stereo_step.py --twos`, all its 14 cases, one of them whole blocks of the DSP
(every output word the same, 362,845 instructions before, 353,369 after). No hardware-rule violation, alone or with stereo.

**In the build:** the 556 B are at 0x31B8A8, after FILTER 2's own L1 data (`sides.DRY`), and the stereo voices use the same ones. With both switches the
unit takes 16,224 B of the lamps' 225,792 B of L2 (7.2 %; 4,256 B without the switches, 12,800 B with stereo and no pairs). Its link room is 16 KB, with 172 B
left: any growth past that needs a larger room (section 24 took it). The unit keeps its own copy of the voice chain's loops: sharing them would save 3,972 B, but tie the unit to
addresses of the base's code. `ship_gate.py` runs the check as `f2pairs` in a tree made with `DN2_CHAIN=1`, and FILTER 2's whole-block stereo check as
`f2play` in one made with both.

The bound the frame guard uses for a pair (`twos.BOUND`, 14,000 cycles) is an **estimate**, to be measured on the DN2.

## 23. The pan and the right sides' ramps, two samples at once (2026-12-24)

**In the build (`DN2_CHAIN`, on by default), not run on the DN2.** `src/dnfw/voicechain/ramps.py`; `driver.program(..., pan=True)`.

Stock's pan makes both outputs of a voice in one loop of 10 instructions a sample; a third of them reload pointers. Pairs of *voices* would not help: the moves to and from
memory set the pace, and two voices lie 0x80 apart. Two *samples of one voice* are next to each other, so one access moves both.

**A ramp stays stock's bit for bit.** Its gain is g, g + d, (g + d) + d: each add rounds, so one add of 2 d would give other words. One unit has the even samples and the other
the odd ones, and each adds d twice a turn. Every gain is then made by the same adds in the same order.

| instructions a block [M] | before | now | saved |
|---|---:|---:|---:|
| the pan of 16 voices, mono or stereo | 5,273 | **1,499** | 3,774 |
| the volume, fade and pan ramps of 16 right sides | | | 1,760 |
| the whole block, 16 mono voices in pairs | 293,441 | **289,657** | 3,784 |
| the whole block, 16 stereo voices | 318,704 | **313,160** | 5,544 |

The last two are runner totals (`sharc_voicechain_step.py`, "pairs" and "stereo same", main against this).

**The hook** is a 6-byte JUMP at `0x1C9AE4` (`ramps.PAN_SW`) to `wr_vp`, which goes on at `0x1C9B33`, where `wr_vt`'s hook is. It lies after AMP ON/OFF's, the inserts' and FILTER 2's
hooks, so none of them changes. Another block length than 32 (none seen) runs stock's loop. No memory. The chain's code is 10,592 B, 72 of them NOPs (10,186 before):
the lamps' pool loses 256 B.

**The chain's code ended in a branch**, and the chip may fetch 12 instructions past one. It now ends with 36 NOPs (`driver.AFTER`), and a build has zeros after them, 128 bytes in all
(`live.AFTER`). The hardware rules had not been run on the chain before: `sharc_voicechain_step.py --rules` does it now, and `gate_hwrules.py` covers a switched build's chain
and its JUMPs. Nothing is found any more.

**Proof:** the voice chain's cases, with every voice's left and right output compared as well, all on moving gains (30 cases). "pan control", one bit of one gain turned, is seen.

**Left in this stage:** stock's amp (4,200 instructions) and its volume and fade (1,300) for the mono voices. The volume could use the same ramp; it lies between two of our hooks.

## 24. The ANALOG types of FILTER 2, two lanes at once (2026-12-25)

**In the build (`DN2_CHAIN`, on by default), not run on the DN2.** `src/dnfw/engines/analog2/filters/twos.py` (the loops), `src/dnfw/filter2/analogs.py` (the way
in). Without the switch the generated code is byte for byte what it was.

**How.** Each model's unit (SVF, LADR, OTA, DIOD, MS20) has a second arm that filters a block of pairs in dual-data mode, entered through the same `wr_a2f_half` as the mono one. A word
says which arm runs. Two mono voices pair as in section 22, when they have the same model and the same BW.RT; an SVF in LP24 runs its loop twice, so it only pairs with
another in LP24. Every other MODE may differ, and so may everything else. A stereo voice's sides are such a pair too. Each lane's knobs, envelope and cutoffs are made by
a2f's slot work, once a voice, which then filters nothing. Without the model's lamp both voices pass unfiltered, as one does today.

The arithmetic is the mono loop's own operations in the same order. A branch on one voice's data (the clip flag, the SVF's knees above its limits) is a conditional compute per
lane; the knees' code runs when either lane needs it.

**Instructions a block** [M, the runner; as in section 22, in series, the input loud and RES 120, so the SVF bends its states]:

| voices ON | today | in pairs | saved |
|---|---:|---:|---:|
| 16 SVF, LP24 | 122,680 | **76,337** | 46,343 |
| 16 SVF, HP | 89,741 | **56,111** | 33,630 |
| 16 LADR | 65,009 | **42,031** | 22,978 |
| 16 OTA | 66,994 | **42,855** | 24,139 |
| 16 DIOD | 68,708 | **44,527** | 24,181 |
| 16 MS20 | 61,538 | **40,357** | 21,181 |
| 2 LADR | 8,353 | **5,491** | 2,862 |
| 1 LADR | 4,318 | 4,627 | -309 |

16 LADR in PAR: 64,996 today, **43,239** in pairs. **Dearer than today: silent voices.** The mono pass skips a voice whose input and state are all zeros; a pair does not, so 16 ON voices with no
input cost up to 16,700 more than today. That is no worst case (a test would cost every pair about 50 instructions [E]), but the load shown while nothing plays goes up.

**Memory:** 192 bytes of L1 in the ANALOG pass's own 2 KB (now full), 48 more of FILTER 2's L1 (`twos.BYTES` 604). The arms keep their constants and states in the frame below the block of pairs. **Code:** SVF
1,056 B to 3,430, LADR 1,050 to 2,260, OTA 1,050 to 2,286, DIOD 1,038 to 2,488, MS20 594 to 1,682, each only when its lamp is loaded; FILTER 2's unit 16,210 to 17,176 with both
switches, so its link room is 20 KB now. All six loaded: 8,324 B more of the lamps' L2.

**The lamp ABI:** FILTER 2's unit names `wr_a2f_half` and, for stereo voices, the blocks `vcright` and `f2right`. ABI 1.0 has none of them; **1.1 adds the three**
(`waverider/lamp_abi.json`), after 1.0's 59 imports, whose numbers the released lamps hold. The two sides of `wr_a2f_half`'s call must be of one build:
a FILTER 2 lamp of this build needs the ANALOG lamps of this build (one lamp file, WISH FX, holds them all).

**Proof** (`scripts/sharc_f2pairs_step.py`, 19 cases, 8 of them new): the five types in every MODE, series and parallel, quiet and loud; one type a block with random settings and other
partners every block; silent voices, alone and beside one that plays; infinities and NaNs; refusals; all voices on one type, all eleven in turn. Every voice's block, every word FILTER 2 keeps
and the registers are today's, bit for bit; whether a clip was seen is the same. The pairs that ran are as many as the words ask for. One bit of an ANALOG input and one bit of an
ANALOG state are seen to fail. Stereo: `sharc_f2stereo_step.py --twos` (14 cases) and `sharc_f2play_step.py`. No hardware-rule violation, in the units either.

The bound for a pair (`twos.BOUND_ANALOG`, 28,000 cycles; a stereo voice the same) is an **estimate**, to be measured on the DN2.

## 25. The combs' worst block (2026-12-25): the cause, for whoever fixes it

Section 17 left open why 16 mono combs, 45 % cheaper on average, have a worst block above stock's (75,790 cycles against 68,514). **The cause is in our chain, not in the
measurement.** Nothing is fixed. **[M, DN2]** measured on the DN2, **[M, model]** counted in the runner through a model of the data cache, **[E]** estimated, **[D]** read in the code.

**The number.** "Worst both" (`loadtest.py` on `claude/stereo-load`, `_account`, column 7) is the largest (chain, `wr_lt_go` to `wr_lt_end`, + right tail) of any block of that mode **since power-on**. It is never
reset: `loadtest_read.py` prints the newest value, not a difference as for the averages. The matching is inside the span, the settings, machines and amp are not. An interrupt in the span would count.

**The cause: a pair's two delays share one place in the data cache.** The cache has 16 KiB, 2 lines a set, 64-byte lines, so two addresses 8 KiB (2,048 words) apart want the same set. Stock's 16 delays start at
0x804AD790 + 0x8000 v: the same place in two of them is always the same set. `kernel._RING` turns between both lanes' delays every sample. As long as one voice's write place and read place
are in different sets, two lines a set are enough. If they share a set, the pair needs 3 or 4 lines there and nearly every access misses. Stock runs one voice at a time and never needs more than 2.
This happens in two cases:

- **The wrap, one block in 256.** The delays do not start on a line (0x..790), so a delay's last 4 words lie in the line where the next voice's delay starts. With a short delay (7 samples at FREQ 127, the default) or the
  longest (8,185), one place is at the end while the other is at the start. A clear puts all write places at 0, so 16 combs cleared together wrap in the same block.
- **A delay within about 15 samples of 2,048, 4,096 or 6,144: every block.** Not seen on the DN2, as nobody set it.

DDR lines missed a block, 16 combs, both chains on the same places [M, model]:

| delay, samples | stock | ours | ours, the delays spaced (below) |
|---|---:|---:|---:|
| 7.05, an ordinary block | 64 | 64 | 34 |
| 7.05, the wrap | 66 | **260** | 50 |
| 8,185, the wrap | 63 | **228** | 50 |
| 111.7 | 102 | 104 | 71 |
| 2,050, every block | 96 | **1,040** | 72 |
| 2,036 / 2,060 | | 224 / 416 | |
| 2,030 / 2,066 / 2,115 | | 96 | |
| 4,100 / 6,144 | | 912 / 976 | 72 / not run |

**It fits the DN2.** Worst less average is 10,342 cycles with 4 combs ("unlike") and 40,026 with 16: 2,500 to 2,600 a comb in both, and 1,040 to 1,120 in our modes without a comb. The model has 49 and 196 more misses there.

**The candidates:**

| candidate | how checked | verdict |
|---|---|---|
| both lanes in one cache set at the wrap | the model; the same block with the delays on a line start: 80 misses, not 260 | **shown** in the model, fits both DN2 modes; not seen block by block on the DN2 |
| the wrap's extra pieces | 2,208 instructions more for 16 combs | real, small: 2,000 to 4,000 of the 40,000 cycles [E] |
| the switch from stock's chain to ours, cold code | "ours, mono" and "ours, 4 filters" start the same way: +1,040 and +1,120 [M, DN2] | ruled out |
| the filter type changing (state gathered, matched again) | "ours, unlike" follows a mode with the same types and still has +2,580 a comb | ruled out as the main cause |
| delays read with a cold cache | stock reads as many lines; its worst is 3,000 over its average | ruled out |
| an interrupt in the span | would not grow with the number of combs | ruled out as the main cause |
| "16 right, combs": 92,269 against 77,090 on average | right delays start on a line, at places of their own | **open** |

**1. Which settings.** The delay by FREQ, key tracking 0 [M, runner]: 0: 8,185; 9: 6,420; 10: 6,111; 17: 4,131; 18: 3,897; 29: 2,121; 30: 2,016; 40: 1,160; 127: 7. No whole FREQ value hits a bad range. Between them:

| delay near | FREQ, bad range | width |
|---|---|---:|
| 2,048 | 29.54 to 29.84 | 0.30 |
| 4,096 | 17.08 to 17.21 | 0.13 |
| 6,144 | 9.84 to 9.94 | 0.10 |

(The first from the delays at 1/16 steps, the other two interpolated between whole values.) Full key tracking (25,600 in the frame) adds one FREQ step a semitone, 0 at note 48: whole FREQ values stay outside. Less
than full, a fine FREQ, the filter envelope or an LFO can land inside. A sweep only passes through; a held value stays. Both voices of a pair must also stand at about the same write place (mod 2,048), as those cleared in the same block do.

**2. What it costs there.** A miss: 40,026 cycles less what any mode's worst block has over its average (about 1,000) and the extra instructions (2,200 to 4,400 cycles), over 196 misses: 177 to 188 cycles; from "unlike" 167 to 178.
The 200 of a plain division is a little high; the 112 of `rift-lamp.md` is too low here, probably because a missed line must first be written back [not checked]. **So 16 combs near 2,048: about 940 misses more in every block, 155,000 to 180,000 cycles, 23 to 27 % of the
DSP [E]**, the chain at about 190,000 to 215,000 cycles against stock's 65,000. One pair: about 20,000.

**The frame guard has no bound for the chain** [D, `perc/guard.py` `tail_limit`]. The chain is part of what follows our machines, TAIL: measured each frame, held at its peak, eased by 1/4096 a frame. So:

- The guard learns the cost after one block and gives our own voices that much less, down to P/4 (166,667 cycles) for all of them: voices of ours are left out and notes stolen, inserts and FILTER 2 pass the sound through.
- Until then only its margin holds, P/8 = 83,333 cycles. Four pairs starting at once use it up. Stock's machines and the chain are never left out: a frame that is full without them can run over, and a missed frame can stop the audio.
- The wrap costs room too: TAIL loses only 6 % between two wraps, so one block in 256 sets our machines' room (about 40,000 cycles less for 16 combs).

**3. FILTER 2 and the stereo right sides** [D, none of it run]:

- **FILTER 2, mono pairs (`twos.py`): the same loop, the same fault near 2,048, 4,096 and 6,144.** Its delays are 0x8000 apart too. They start on a line, so the wrap should be harmless. Its bound for a pair (14,000 cycles, an estimate) does not cover about
  20,000 more [E]. Each pair is admitted by the clock, so only the last one admitted can go past the deadline, into the P/8.
- **FILTER 2, stereo:** the same: left and right delays both start at set 0.
- **The chain's stereo voices:** left and right delays start 1,508 words apart (mod 2,048), so after a note, which clears both sides, they do not meet. A voice that turns stereo while it sounds starts its right side at 0
  with the left anywhere: about 1 chance in 64 [E], until the next clear.

**4. The fix: space the delays 0x8200 apart (512 bytes more), so that no two voices share a set at the same place.** Tried in the runner by changing the 16 pointers only: the last column above, fewer misses than stock in every case tried, and about half in an ordinary block.
(Tried with all 16 at 0x84900000 + 0x8200 v; the places below have the same spacing but were not run. The output words were not compared.)

- **How:** the pointer is word 16 of a voice's comb state (0x2535E0 + 0x48 v + 0x40, `design.COMB_RING_WORD`). Voices 0 to 14: 0x804AD900 + 0x8200 v, which ends at 0x80527700, inside stock's own 512 KB (to 0x8052D790). Voice 15 needs a new place of 32 KB, at the same spacing
  (its start at set 92, address bits 6 to 12). These starts are at sets 4, 12, 20 ...: 4 lines from the right sides' set 0, so left and right cannot meet when both were cleared together either.
- **When:** once, in our chain's first block, before a comb has played. The pointers stay: after type changes and a note they were still ours [M, runner].
- **FILTER 2:** the same with its own delays. `RING_STRIDE` is 0x8000 in `filter2/design.py`, `right.py` uses it as a shift (`bit_length`), `sides.RINGS` holds the right ones, which need 0x100 more so as not to meet the left. **Not worked out.**
- **Memory:** 32 KB of DDR for the chain, from the lamps' pool (`lou.DDR_POOL`); 8 KB for each of FILTER 2's two sets [E]. No L1. **Code is tight:** by section 23's size (10,592 B) the chain has about 104 B left in `live.CODE_ROOM`, and its L2 span is full; a loop that writes 16 pointers has to fit there or
  run elsewhere.
- **Why every output word stays the same:** the comb, ours and stock's, reaches its delay only through that pointer. The place numbers, the settings, the arithmetic and the order of reads and writes do not change, and a delay starts as zeros in either place. To check first: that nothing else in stock keeps the
  old addresses (its clear at power-on does, and runs before; voice 15's new place must be loaded as zeros).
- **What it does not cover:** two voices whose write places differ by just the spacing between them (about 1 pair in 64 for notes started at different times [E]), and only in the cases above. The complete answer is a test in `pairs._filter` before
  the comb: a pair with a voice whose write and read place share a set but not a line goes the way of two different filters (`other`: stock's function, a lane after the other), about 2,000 cycles a pair more [E] and the same words by the proof of section 16. Mono only: a
  right side's state has no settings for stock's function. It needs about 100 B or more of code, so more room.

**5. The shortest DN2 test, no new build:** the load test build 23b9c17f, all 16 tracks' filter FREQ at 29.7, key tracking and filter envelope at 0. One minute, then `loadtest_read.py`; compare the averages of "ours, combs" and "stock, combs".

- Ours at about 190,000 to 215,000, stock at about 65,000: the model is right, and this must be fixed before the chain is on for everybody.
- Ours at about 36,000: the model is wrong for this case. First check that the delays (word 15 of each comb's state) are within 15 of 2,048.
- In between: the cost of a miss is another one; the fix is still wanted above stock's 65,000.
- The DSP may run over: the loop turns to another mode after 1.4 s; no other voices, nothing to save.
- The same reading with FREQ 40: the worst block over the average should fall from 40,000 to a few thousand (power the DN2 off first: the number is never reset).

**6. The checks a fix needs, none run:** `sharc_voicechain_step.py` (all cases, "pairs combs" and "comb places ..." above all; its comparison of the engine's state must allow the 16 pointers and nothing else), `--rules` and `gate_hwrules.py`; for FILTER 2 `sharc_f2pairs_step.py`,
`sharc_f2stereo_step.py`, `sharc_f2play_step.py`; `rammap` for the 32 KB; with `DN2_CHAIN=0` every generated file byte for byte the same; the generated files made again. A new case worth adding: the misses of a pair at delays 7, 2,050 and 8,185, by the model.

**To repeat the counts:** trace every DDR and L2 access between `design.TAKE_SW` and `GIVE_SW` in the runner (16 combs; before each block set words 13, 14, 15 and 17 of each comb's state), and feed them to a cache of 128 sets, 2 lines, the oldest out. The scripts are in `out/comb-worst/` of the worktree `comb-worst` (not tracked).

**7. The fix, done (2026-12-25, `claude/comb-fix`).** Every comb delay is 0x8200 apart from the next voice's (`voicechain.design.COMB_SPACING`, `filter2.design.RING_STRIDE`). Each kind of delay starts 2 sets from the others, so
voice v's four delays start in sets 8v + 6 (the chain's left), 8v + 2 (its right sides), 8v (FILTER 2) and 8v + 4 (FILTER 2's right sides). No two of the 64 delays start in one set (`test_f2_rings.py`).

- **The chain's left delays (stock's comb states):** `wr_vc` writes the 16 pointers every block, on our path only (after its `COMP(R9, 32)`). Voices 0 to 14 are at 0x804AD980 + 0x8200 v, inside stock's 512 KB, which its boot clears. Voice 15's is `live.LEFT15`, loaded as zeros below the right sides' delays.
  The pointer loop takes 23 instructions a block; the chain's code is 10,652 of 10,752 B. (A step as an immediate, `DM(I4, 0x12)` beside a compute, wrote one place 14 times in the runner: the step is in M4.)
- **The chain's right sides:** `live.RINGS` = 0x81F7E080. The chain's DDR now starts at `live.DDR_LOW` (0x81F75000). The lamps' pool (`lou.DDR_POOL`) ends 52 KB lower, at `sides.DDR` = 0x81EF1000; with the chain alone it ends at `DDR_LOW`, 44 KB lower.
- **FILTER 2:** slots 0 to 14 are at 0x82C00000 + 0x8200 s. Slot 15's ring (`design.RING15`, 0x82C83E00) lies after `DDR_HI`, inside the lamps' `f2ddr` block. The block's fields stay where they are.
  Its right sides are at `sides.RINGS` + 0x100 + 0x8200 s. `sides.RINGS` is still 0x2000 after `sides.DDR`, so `f2right`'s fields do not change either. The comb inits compute s << 15 + s << 9 (`stock._ring`, `right.py`); slot 15's adds 0xA000.

DDR misses a block [M, model], 16 combs, blocks 3 to 9 after a note on all 16 (one write place for all), main d608275f → the fix:

| | FREQ 127 (delay 7) | 29.7 (2,047) | 17.1 (4,107) | 9.9 (6,142) |
|---|---:|---:|---:|---:|
| chain, mono pairs | 64 → 30 | 935 → 74 | 480 → 70 | 935 → 74 |
| chain, 16 stereo voices | 114 → 64 | 178 → 156 | 178 → 144 | 178 → 156 |
| FILTER 2, mono pairs | 54 → 33 | 981 → 80 | 342 → 81 | 982 → 81 |
| FILTER 2, 16 stereo voices | 116 → 98 | 1,902 → 200 | 609 → 197 | 1,904 → 203 |

The instructions are the same, except the chain's +23. Its stereo voices, already apart on main, gain little: the most in one block is 199 against 192, and the L2 lines missed rise from 7 to about 21, as the DDR lines now use every set.
At 180 cycles a miss [E], the bad delays cost about 211,000 cycles for 16 mono combs in the chain on main, against 34,600 with the fix; for FILTER 2's 8 pairs the cost goes from 206,000 to 45,400. The frame guard's bounds were sized for an ordinary block (twos 14,000 / 28,000 a pair, right 12,000 / 28,000 a voice). With the fix the bad delays cost what an ordinary block does, so this case no longer needs them raised. The bounds themselves are still estimates and have not been measured on a DN2.
**Every word is the same:** 72 blocks at 29.7, past the delay's return at block 64, give main's output words for the chain and for FILTER 2 in every block. `sharc_voicechain_step.py` passes all of its 32 cases. One of them is the new `rings control` (voice 15's delay on voice 14's), which must differ, and does.
`sharc_f2stereo_step.py --twos` passes all 14 cases, and the hardware rules pass on the chain and on FILTER 2's stereo code.

## FILTER 2 in stereo

**In the build (`DN2_CHAIN` and `DN2_STEREO`, both on by default), not run on the DN2** (2026-12-24). `src/dnfw/filter2/right.py`, its memory
`src/dnfw/filter2/sides.py`. Without both switches the generated code is byte for byte what it was.

**Entry.** wr_f2 and its place in the chain do not change. When a slot is ON, the unit reads the right sides' mask first (`Right.voice.mask`):

- No stereo voice: today's pass, instruction for instruction, after a test of 3 instructions and a store.
- Else the stereo slots run first, are taken out of the pass's ON bits, and the pass goes on with the mono slots.

So a mono voice is computed once, whatever its neighbours are. The price is code: the settings' code is there twice. Sharing it would
save 3 to 4 KB [E] and cost every ON slot, mono too, a test at each place where the two differ.

**A stereo slot.** Its settings are made once, by the mono pass's own code, on the left's state. Then the input gain, the base-width band, the filter
and the mix run on one block of pairs in dual-data mode. The band and TYPE 1..6 are the voice chain's loops (section 16) with lane B's
settings in the left's state. The mix is a loop of its own, 5 instructions a sample for both sides. **The five ANALOG types**
run a2f's slot work once a side, then both sides through the model's own loop at once (section 24).

**When a right side starts.** Its histories are the left's when its voice turns stereo, takes another TYPE, or (stock's reset) a block after a note. A
comb has its own delay, cleared as stock clears it. After a note a comb keeps the place it last read from, its own and not the left's: the "voices
turn" case found that. A word of 16 bits (`valid`) holds the voices whose right side ran whenever their left did.

**Memory.**

| what | where | bytes |
|---|---|---:|
| a right side's histories | DDR | 128 a voice, 2 KB |
| PAR's input (the right render as it entered the chain) | DDR | 128 a voice, 2 KB |
| the ANALOG types' right states | DDR | 64 a voice, 1 KB |
| the combs' right delays | DDR | 32 KB a voice, 512 KB |
| the block before FILTER 2 as pairs, two lanes' words | L1 | 456 |
| kept words (`right.W`) | L1, spare words of FILTER 2's own slots | 0 more |
| the pairs' work memory, the right blocks | L1, the voice chain's own, free again by then | 0 more |

**Code.** The unit is 12,784 B against 4,248 (16,210 B with the pairs of section 22); 3,972 B of the 8,536 more are a second copy of the voice chain's loops, which it
keeps of its own (section 22). wr_f2cap is 366 B against 240 (its span is 512).

**Instructions a block, one voice** [M, the runner: instructions, not cycles]: a steady block with one slot ON less the same with none. Two mono
runs is what a second mono pass for the right would cost.

| TYPE | mono today | two mono runs | **stereo** | mono today, PAR | **stereo, PAR** |
|---|---:|---:|---:|---:|---:|
| MULTI-MODE | 2,167 | 4,334 | **2,070** | 2,620 | **2,722** |
| LOWPASS 4 | 3,685 | 7,370 | **3,668** | 4,138 | **4,320** |
| EQUALIZER | 2,756 | 5,512 | **2,293** | 3,209 | **2,945** |
| COMB - | 3,373 | 6,746 | **2,657** | 3,826 | **3,309** |
| LEGACY | 2,387 | 4,774 | **2,192** | 2,840 | **2,844** |
| COMB + | 3,380 | 6,760 | **2,661** | 3,833 | **3,313** |
| ANALOG (five, since section 24) | 4,097 to 4,553 | 8,194 to 9,106 | **4,723 to 5,246** | 4,550 to 5,006 | **5,375 to 5,898** |

A voice's first block costs more in both: MULTI-MODE 2,982 mono, 2,948 stereo. A block with slots ON and no stereo voice: 4 instructions more, and 6
in wr_f2cap when a slot is in PAR.

**Proof** (`scripts/sharc_f2stereo_step.py`): wr_f2cap and wr_f2 alone, in three machines that start from the same state: today's code with the left
input, today's with the right input, ours with both. The two inputs are different signals. Compared each block: every left and right sample, FILTER 2's own words, the
right histories, the registers the chain gets back; at the end the combs' delays. 11 cases: the types fixed (series, parallel), the same input, the left
silenced, types and settings moving, voices that turn stereo and mono while they sound, all of it at random, infinities and NaNs, slots refused by the
frame guard, no stereo voice. All 16 voices are heard in every fixed case. Two controls are seen to fail: one bit of one right input, and a start
that is not noticed. With no stereo voice whole blocks were compared too, every output word of the DSP. `--cost` gives the table, `--rules` the hardware rules.

**In the build:**

- The 456 B are at 0x31B8A8 (the pairs of section 22 use them too), after FILTER 2's own L1 data and inside the span it may grow to. The DDR is 520 KB from 0x81EFE000, below the voice
  chain's right delays; the lamps' DDR pool (`lou.DDR_POOL`) ends there. All of it is loaded as zeros, `valid` too.
- The unit's link place is 16 KB (8 KB before); the units after it are linked 8 KB higher.
- **The lamp ABI:** the unit names two blocks of the base that ABI 1.0 does not have, the voice chain's right blocks and the DDR above
  (`waverider/imports.py`, only with both switches). The first release that has them needs a 1.x entry. The mask and the work memory are in L1 block 2,
  whose addresses a unit holds as they are, as it does FILTER 2's own: a build that moves them needs a new FILTER 2 lamp.
- **Whole blocks, nothing patched in** (`scripts/sharc_f2play_step.py`): 16 tracks from the frame to the output, 12 stereo samples through FILTER 2, one
  stereo beside it, three mono. Each stereo voice's left is a mono run of its left side and its right a mono run of its right, word for word: all eleven
  types, series, parallel, types and settings changing while they sound, a release and a new note over it. One sample frame changed on one right side is seen, on that voice alone.

**The rules it relies on:**

- The memory above. The histories need no zeros; `valid` must be 0 at power-on, and set to 0 when other code runs FILTER 2 for a block.
- wr_f2cap after the sampler has written the right blocks and before the voice chain runs (it copies the render), wr_f2 after the chain's loops.
- The cycles the frame guard sets aside for a slot (`right.BOUNDS`, 12,000 and 28,000): **estimates**, to be measured on the DN2.

**The fade of a released voice** (`dnfw.perc.fresh.fade`, in wr_f2's exit; 2026-12-25). When the frames stop, each voice of ours fades out over 15 blocks and is then held silent; a
note brings it back over one block. Until 2026-12-25 only the left block did: the right side went on at full level. Now a stereo voice's right block takes the same
ramp. The mono code is unchanged, and so are its words. Cost: 169 instructions a stereo voice, 2,705 a block for 16 [counted in the code], and
only in blocks where a voice fades or comes back. f2.asm has 139 instructions against 112. `sharc_f2play_step.py --case release` checks it: 16 voices stop, half get a note while they fade and the others from
silence, some a mono sample over a stereo one or the reverse. Each side is a mono run of that side, word for word, over 25 blocks. The code before the fix fails it, on right sides only.
