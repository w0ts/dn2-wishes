# THRU: another track's sound through this track's chain (2.2, built 2026-12-28, not yet tried on a DN2)

The User, 2026-12-27: THRU in Wishes 2.2, "Build it, accept 0.67 ms" (THRU hears its source one block late), with the
source selector shared with LOOP and the envelope followers and built once (`dnfw.srcsel`). The idea and the name come
from Overtone's README (Overtone 2.3, complex-ping/overtone, AGPL-3.0). Overtone's repository has no source for its
THRU, so no code of theirs is here (THIRD-PARTY.md).

Code: `src/dnfw/thru/` (`words.py` the words and knobs, `genie.py` the DSP unit and its model, `ops.py` the knob reads,
`lamp.py` the lamp), `csrc/thru/th_frame.c` (the ColdFire module). Gate step `thru` (`scripts/thru_genie_check.py`);
`scripts/thru_chain_check.py` runs it in the whole DSP image. Lamp `thru`, owner 0x200A, machine 0 (Multitone
registry/lamps.txt), packed by `tools/dn2lamps.py pack-thru`, in `scripts/wishes_lamps.py`'s release list.

## What it does

- **The voice is the source.** A THRU track's voice plays SRC's last block: a track's panned block after its amp
  (before LEVEL and the sends), or IN. Then this track's own chain runs on it: overdrive, filter, amp envelope, pan,
  insert, LEVEL, sends. The source plays at the level a FLEX take of it plays (srcsel's unity levels).
- **One block late.** The voices render before the output stage writes the taps, so THRU hears the block before:
  32 samples, 0.67 ms at 48 kHz (measured in the whole image, below).
- **SRC**: srcsel's 24 choices, OFF, T1..T16, MAIN, IN, CUST, USB, CHO, DEL, REV (the selector LOOP and the followers
  share). MAIN and the three send returns (CHO, DEL, REV) are refused (silent): each can hold THRU's own output (MAIN
  always, a return when THRU's track sends to it), a loop back that GAIN can make grow. They are also taken out of any
  mask, so CUST never brings them back. USB (the USB audio input pair) plays. **CUST** sums the tracks, IN and USB set in
  the knobs CST1..CST4 (CST1-3: 6 bits each, T1-T6, T7-T12, T13-T16 + MAIN + IN; CST4: 4 bits, USB, CHO, DEL, REV), less
  this track and any THRU track. The CUST picker (csrc/srcsel/pick.c) sets them: THRU's description has SRC with the 24
  choices and CST1..CST4 (tops 63, 63, 63, 15).
- **Refused, silent**: SRC OFF; SRC this track; SRC a track that is itself THRU (this block or the one before).
- **GAIN**: -24..+24 dB in 2 dB steps. **MIX** (0..127): the DSP plays the source x MIX / 127; the ColdFire part takes
  the source track's LEVEL and three sends down by (127 - MIX) / 127, faded 8/256 a frame. MIX 127: the source is heard
  through THRU alone; MIX 0: the source is untouched and THRU plays nothing.
- **MONO**: ON plays (left + right) / 2. OFF plays stereo where the track has a right path (the sample machines' three
  rules: `dnfw.sampler.stereo.allowed`), with the slot's voice-chain MASK bit set.
- **LAYR** (ON by default): a trig on either track plays both. A note-on of the source opens THRU's voice in the same
  frame (so the source's arpeggiator plays THRU too), and the source's note-off closes it when the layering opened it.
  A trig on THRU's own track opens the source's last voice the same way.
- **One voice a track.** The voice that took the track's last note plays it; another slot that held the track fades
  out over one block. Every gain change ramps over the block.

**The pages** (class 4): SRC, GAIN, MIX, MONO, LAYR, CST1, CST2, CST3, then CST4. Rests: SRC T1, GAIN 0, MIX 127,
MONO OFF, LAYR ON, CST 0.
MIX shows as a number: the value-text hook is Voyce's (HOOK_WIDE_TEXT takes one module).

## The ColdFire part

A kind-3 module (`dnfw.waverider.cflamp`) on a new hook, **HOOK_FRAME** (3; CMP3 has 2). `rectrig.c ms_frame` calls it
every frame in the audio interrupt, after stock's copy and MUTE SRC's fade, with the frame about to go to the DSP. With
no THRU lamp the hook is cfmods.c's stub (returns 0). The module reads stock's kit types (a THRU track: its type byte's
wide machine is THRU's word), the voice -> track words and the frame's knobs, then changes the frame's note bits and
the source voices' LEVEL and sends.

It is cf-pool.md's exception (a module hook in the audio interrupt), so its lamp's description says so and the gate
measures it: `scripts/thru_cf_cost.py` places the module with cflamp.load and runs it alone on Unicorn's ColdFire
(CFV4E), called as ms_frame_end calls it, with the base's smp_wide_word (the same C) beside it; 64 frames a case,
note-ons and note-offs on every voice every other frame [M, instructions, not cycles]:

| case | worst frame | mean |
|---|---|---|
| none: 16 stock tracks, no THRU (a lamp in, no track plays it) | 1,346 instructions | 1,305 |
| one: one THRU of T1, MIX moving, LAYR ON | 1,605 | 1,592 |
| worst: 8 THRU tracks of 8 sources, MIX moving, LAYR ON | 2,973 | 2,894 |

The call from the base (ms_frame_end, outside ms_frame's pinned hot place, which was full) is resident; the module's
code and data come from the pool in DDR, so its cache fills are the DN2's to show.

## Memory [M]

- DSP unit: 737 instructions, 4,420 B of code. Area 0 (L2, falls back to DDR): 592 B. Area 1 (const): GAIN's 25 factors,
  128 B. Area 2: srcsel's summed block, 256 B, L1, falling back to L2, one grant shared with LOOP and the followers
  (`srcsel.mix_area`, key 0x5353).
- ColdFire module: 1,008 B image, 144 B bss, 17 relocations.
- The lamp file: 6,876 B.

## Cost [M, the SHARC runner, not on a DN2]

The emulator's clock model (instructions + 0.9 x (4 L2 + 10 DDR accesses); 1 point = 18,540 cycles):

| case | THRU slots | worst block | a slot |
|---|---|---|---|
| one: T3 in stereo and IN in mono, GAIN and MIX moving | 2 | 2,445 cycles, 0.13 point | 1,222 |
| refuse: own track, a THRU source, OFF; one playing | 4 | 4,906, 0.26 point | 1,226 |
| voices: two slots on one track, the owner moving | 2 | 2,541, 0.14 point | 1,270 |
| worst16: 16 THRU slots, all sounding in stereo, GAIN ramping every block | 16 | 20,094, 1.08 points | 1,256 |
| cust: CUST of T2, T4, T5, MAIN, IN, USB, REV, then T2, T4, T12, MAIN, IN, REV | 1 | 2,315, 0.12 point | 2,315 |
| worstcust: 9 THRU slots, each CUST of all 22 bits (9 taps sum a slot), stereo | 9 | 48,689, 2.63 points | 5,410 |

worstcust is the worst a block can get: k THRU slots each summing the 16 - k other tracks, IN and USB is largest at
k = 9 (81 taps).

A refused or silent slot still runs the whole call but the render (32 zero words). The worst slot is a sounding one in
stereo with a ramp; it is worst16's.

## Tests

- `test/test_thru_genie.py`: the model against the sources themselves (level, GAIN x MIX, mono, refusals, one voice).
- `test/test_thru_frame.py` + `test/thru_frame_host.c`: the ColdFire module on the host (MIX's cut, the layering both
  ways, the refusals, one voice, no kit, no THRU as the negative control).
- Gate step `thru`: the unit (relocations, areas, every multifunction line proven), the lamp through lamp.library and
  the module through cflamp.check and cflamp.load, the host test, and six cases bit for bit to the model in the SHARC
  runner, each also checked against the sources themselves.
- In the same step, `scripts/thru_cf_cost.py`: the ColdFire module's worst frame (above).
- In the same step, `scripts/thru_chain_check.py`: THRU in the whole DSP image (below).

## In the whole image [M, the SHARC runner on section 7 with every lamp engine, not on a DN2]

Track 0 plays WaveTone (a stock machine); THRU is slot 1 (wide slot 64) on track 1, both triggered at block 1, 14
blocks. THRU's code (4,448 B) takes the L2 place of the smallest engine genie that holds it, TB303's (4,512 B;
the runner's L2 is full of preloaded genies, and no track plays an engine genie).

- SRC T1: THRU's buffer is track 0's tap of the **block before** x its unity level, left and right, every block from
  3, and never the same block's. The lag measured by cross-correlation: **32 samples (0.67 ms at 48 kHz)**,
  correlation 1.0. Track 1's own tap sounds (THRU through track 1's chain), 31 samples behind track 0's tap.
- SRC OFF (the negative control): THRU's buffer and track 1's tap silent every block; track 0's tap as with SRC T1.
- MONO ON: (L + R) / 2 of the block before, every block from 3; the slot's MASK bit clear.
- The walk's return every block, the unit entered once a block.

**The return to the walk** is a 32-bit (compressed) `JUMP (M14, I12)`, as the walk's own genies end. selas writes
the 48-bit `.NOCOMPRESS` form of a register-indirect jump with its I register and (DB) bits in the wrong fields
(docs/guides/tools/selas-encoding.md, "Register-indirect CALL"; its CALL did the same on the DN2): in the runner, `JUMP (M14, I12);` decoded as a delayed
jump through I8. The bench (no call stack) had not seen it; the whole image did.

## Not verified

- On a DN2: nothing yet.
- The layering's injected note-on for a voice stock's ColdFire thinks is released: the DSP's note and velocity words
  for that voice are what stock last sent. Untested in the coupled emulator.
- The ColdFire module's cost per frame in cycles (the emulator counts instructions; the DN2's cache fills from the pool
  in DDR are not modelled).
