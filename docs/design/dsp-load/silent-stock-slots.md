# Voice slots that still render a silent stock machine (2026-12-19): studied, parked

**Parked (2026-12-19):** it helps only kits with no stock track on VOICES DYN, and SWARMER's and FM DRUM's returning notes would not be
bit-identical. No code. The User can still ask for it.

Marks: [M] measured, [D] read in the code, [E] estimated.

## What costs

Stock's DSP renders a voice slot by the type of the last note it played, sounding or not. A slot never gets another type
until another note takes it, so after a power-on all 16 are a stock machine's, silent: 12,050 cycles each, 1.8 % of the
frame [M, the DN2]. Eight RIFT machines (T1-T8) beside eight MIDI tracks pay for eight of them, for as long as the DN2 is on.

## Which slots a track's notes take

Stock 1.12's allocator (0x4002a6a2), run in the emulator on its own (8 tracks, five rounds of one note a track: +0, +0, +1,
+0, +7 semitones) [M]:

| Setting | Slots, round by round |
|---|---|
| VOICES 1 to n | the track's own n slots, numbered in track order; no other track gets them. VOICES 1 on T1-T8: 1-8 in every round. VOICES 2: its two in turn |
| VOICES DYN | every slot no track reserves; the free one released longest ago first: 1-8, 9-16, 1-8, ... |
| DYN, REUSE ON | the same note on the same track: its old slot again; another note: as DYN |
| DYN, the sound's field +326 at 2 or 3 (its play mode) | the track's last slots, whatever the note: 1-8 in every round (0 and 1: as DYN) |
| DYN, UNISON of 2 | two slots a note: 8 tracks fill all 16 |
| VOICES 1, UNISON of 2 | the one slot |

The rule behind it [D]: the masks of each track (0x4059d970) and of the pool (0x4059d96c) are copied once a tick; a note looks
in its track's mask, or in the pool when the track has none. PARA's joined notes take no slot (paraphonic-onevoice.md).

When this was studied, a track switched to PERC, SLICE, a Monomachine type or a RIFT type started on VOICES 1 (csrc/sampler/rec.c
`vc_one_voice`) [D], so it kept one slot and the pool's old stock slots were never overwritten. Since 2.1 (the User, 2026-12-26)
the rule covers MACHINEDRUM, SLICE, MONOMACHINE, FM+ and the DRUM, TB-303, PLAITS, SOPHIE and DRONE engines only
(dnfw.mnm.machines ONE_VOICE_TYPES): a RIFT track keeps the VOICES it had, DYN by default.

The DN2 (build 47482a51, T1-T8 RIFT on VOICES 1, T9-T16 MIDI on DYN, UNISON and REUSE OFF, after a restart) [M]: the same
eight slots in all four rounds (the same notes, a semitone up, the first notes again). The time before our voices' walk stayed:
118,209, 118,118, 118,068 and 118,784 cycles (the middle of 20 frames).

## Is the silent render without effect?

In the DSP runner: a stock voice played, released, its AMP level at 0; then its slot's type taken away for some blocks and given
back with a new note; against the same run with the type left alone [M]:

| Machine | While skipped | The returning note |
|---|---|---|
| WAVETONE | mix, sends and Overbridge records bit-identical (only signs of zeros in its own buffer) | bit-identical |
| SWARMER, FM DRUM (beside a sounding voice) | only its own buffer differs | **differs in its first 3 blocks**: its state moves on while silent |
| FM TONE | not measured | not measured |

## The design that was proposed

1. **The condition (ColdFire).** No stock track can reach the slot: a MIDI track or one of our machines reserves it, or it is in
   the pool and no stock track is on DYN; and no note is held in it. Worked out when a type or VOICES changes.
2. **What is sent.** In place of the slot's stock type, a second number for the same machine. The DSP's type table leads it to a
   few instructions: the AMP level 0 and no trigger: return; else stock's own render. A note brings the true type in the same
   frame record as its trigger, so nothing can arrive late: a preset lock, live MIDI and a trig are all covered.
3. **The cost [E].** DSP: 0 with stock machines only, else about 10 cycles a slot (under 200 a frame), 64 to 100 bytes, four places
   of the 96-type table, no new L1. ColdFire: about 80 instructions a frame, about 200 bytes. Not checked: four free type
   numbers, and whether anything else reads the type.
4. **The stockout rule.** With 16 stock tracks every slot can be reached: the second number is never sent. `stockout` runs the DSP
   with stock types, so it covers the DSP half only; the ColdFire half needs a check of its own (all-stock kits, every VOICES
   setting: the types sent equal stock's). Just after a track goes from ours to stock the answer may be one UI pass late.

## The gain

| Kit | Slots freed | Cycles a frame |
|---|---|---|
| 8 RIFT + 8 MIDI, after a restart and later | 8 | about 96,400 (14.5 %) |
| 8 RIFT + 8 stock tracks, on DYN or on VOICES 1 | 0 | 0 |
| 8 RIFT + 4 stock on VOICES 1 + 4 MIDI | 4 | about 48,200 (7.2 %) |
| any kit with one stock track on DYN | 0 in the pool | 0 (a track of ours that has not played since it was stock: its own slot, until its first note) |
