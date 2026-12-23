# TB-303, JUNO and ANALOG 2 skip stock's filter 1 (2026-11-29)

The User (2026-11-29): stop the stock blocks that run where our feature already does the work (the worst case
counts, never a skip only while idle). TB-303, JUNO and ANALOG 2 have a filter of their own. Until this change, each
of their voices also ran the track's stock filter 1 (the FLTR page's type, MULTI-MODE at the init sound).

**Open (2026-12-20):** ANALOG 2 has no filter of its own any more (the User: "remove the filter inside ANALOG"), but
it is still in `dnfw.waverider.ownfilter.OWN_FILTER_NAMES`, so an ANALOG 2 voice on stock filter types 0..5 plays with
no filter at all; only the ANALOG types 7..11 filter it. Taking it out of the list changes the shared pass (a2f.asm's
start, shared with FILTER 1's ANALOG machines): left for the User's decision.

## What it cost (measured)

The SHARC runner, on main b55f0c12, with dsp_cost's scale (instructions + 4 x L2 + 10 x DDR, a block). Track 0 on
TB-303 with notes on blocks 1 and 8, the steady blocks. Each figure is the whole block on that ColdFire filter type
minus the same block on type 6 (the DSP's "no filter"):

| filter 1 type | a voice, a block | % of the CPU |
|---|---:|---:|
| MULTI-MODE (the init sound) | 1,432 | 0.21 |
| LOWPASS 4 | 3,003 | 0.45 |
| EQUALIZER | 2,028 | 0.30 |
| COMB- | 4,226 | 0.63 |
| LEGACY LP/HP | 2,600 | 0.39 |
| COMB+ | 4,227 | 0.63 |

JUNO and ANALOG 2 on MULTI-MODE: 1,432 each, the same. The worst case, 16 voices on a COMB, is about 67,600 a
block (10.1 % of the CPU). After the change these voices cost nothing of filter 1. Measured on this branch's build, the
same runs: the whole block reads 353,714 on every type 0..5, the same as on type 6. The new pass costs 372 a block:
8 words, all in L1, whatever plays.

So one TB-303 voice on MULTI-MODE saves 1,060 net, and one on a COMB saves 3,855 net. The worst case (16 voices on
a COMB) saves about 67,200, which is 10.1 % of the CPU.

## How

Measured in the runner (2026-11-29):

- the per-block routine sw 0x1c2712 maps each voice slot's frame FILTER header to the record's DSP filter number
  (+0x1dc, written at sw 0x1c2c7a). It reads the header from its frame copy (0x25C48C + 180 + 2 s, read at sw
  0x1c2b37);
- it copies the new frame into that copy only later in the block (sw 0x1c3033);
- so the record follows the copy a block late. This is stock's own one-block lag after a filter type change.

`dnfw.waverider.ownfilter`, a pass at the start of a2f.asm (after the copy, every block, before a2f reads the
types), rewrites the frame copy's FILTER header to 6 for every voice slot that meets both conditions:

- its MACHINE header is one of the three machines (their types in this build: `ownfilter.built_types()`);
- its filter type is a stock one (0..5).

On the next block the unpack does exactly what it does for a ColdFire filter type 6. The record reads 0, and the
chain skips filter 1. Everything after the pass (a2f, FILTER 2, PERC's frame guard next block) sees a type-6 slot.

Nothing of ours claims type 6. It was PING's, and ping.asm is now only the register restore at the end of our
chain. Readers of the copy's FILTER headers, traced in the runner: the unpack, a2f, and PERC's frame copy (taken
before the pass).

Not touched:

- the ColdFire's sound: the FLTR page keeps its type and values, saved as before;
- the ANALOG filter machines (7..11), which are DSP filter 0 already and still run a2f on these machines;
- every other machine.

Room: a2f.asm grew 252 B to 6,576 B, leaving 80 B of its 6,656 B L2 span (64 B is the floor). The span is padded
in the upload, so the upload's size does not change.

## The FLTR page on these machines

- Stock's filter 1 knobs (FREQ, RESO, the type's third knob) and stock's filter envelope with its ENV depth do
  nothing on these three machines. Before this change they shaped the machine's output a second time.
- BASE / WDTH (the base-width filter, after the type filter) work as before.
- FILTER 2 (FLTR 3/4, 4/4) works as before.
- An ANALOG filter machine picked on the filter page (SVF .. MS20) runs as before.

## The sound

The level at the init sound is unchanged: RMS within 0.01 dB at the amp stage's input. The peak is within 0.01 dB,
except JUNO's, which moves 0.3 dB.

The stock MULTI-MODE at the init sound is not transparent, though. Over the first 10 blocks (320 samples, note 60),
the difference between "with it" and "without it" is 28-30 dB below the signal. The largest sample difference is 8 %
of the peak for TB-303, 20 % for JUNO and 23 % for ANALOG 2.

Expect a slightly brighter, more open top end. A sound that relied on the FLTR page's cutoff or resonance on these
machines loses that shaping. Its own filter page (the machine's) does it now.

## Proof

Gate step `ownfilter` (`scripts/sharc_ownfilter_step.py`). Each machine on slots 0..5 with filter types 0..5,
against the same frames on type 6:

- every slot at the AMP stage's input and the main mix are bit-identical from block 1 on;
- the DSP filter number is 0 from block 1;
- WaveTone on types 0..5 keeps stock's mapping and its frame header every block;
- a control run: WaveTone's MULTI-MODE acts.

`stockout` is not concerned, because with stock machines only the rewrite never fires.

## Known

- One block late after a machine or filter change, as stock's own mapping of a type change.
- The stock filter's state on such a slot stays where it was while the slot is on one of these machines. If the
  slot later changes to a stock machine with the same filter type, there is no type change, so stock's filter
  resumes from that state. A COMB's ring may then still hold old audio until the next note's reset. This is not
  measured on the DN2.
