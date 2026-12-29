# A second algorithm for STRETCH: keyframes (Capicola)

2026-12-24. **Stage 1: a comparison and a design. No firmware or DSP code is written.** [M] measured here, in Python on a computer;
[E] estimated; nothing here was measured on the DN2.

**2026-12-25: the User found today's STRETCH bad on real music. Section 10 has the reason, a small fix and a better candidate, on three
recordings. It replaces the recommendation in section 7.**

The idea: knob C of STRETCH, empty today, picks the algorithm. Today's stays the default.

## 1. Sources and licences

| Source | Licence, as its files say | For us (AGPL-3.0-or-later) |
|---|---|---|
| [capicola](https://github.com/heavylight-industries/capicola) at `551a511c` | AGPL version 3: `LICENSE` is the same text as ours; the README says "GNU Affero General Public License v3.0", with no "or later" | may be reused, with credit. Such parts stay version 3 only |
| [the paper](https://github.com/heavylight-industries/dafx26-paper) at `e02d15e4` (M. Nielsen, DAFx26) | Creative Commons Attribution 4.0 | an implementation from the paper alone is possible, with credit. Algorithms 1 to 3 are complete enough: the prototype is one |
| [schwung-capicola](https://github.com/charlesvestal/schwung-capicola) at `283cfcb3` | AGPL version 3, same text; its DSP core is capicola's, unchanged | as capicola |
| [the examples page](https://heavylight-industries.github.io/time-stretching-examples/) | no licence seen on the page; excerpts of known records | listen only, copy nothing |

- Capicola's SDK (`lib/alchemy-sdk`, MIT by its README) is not needed.
- `docs/plans/ROADMAP.md` has an earlier plan for this. In upstream's history the author first asked for a hold on anything
  made with the code of his private DT2 mod (2026-11-08); then ROADMAP notes "his permission 2026-11-21". Both were noted by the upstream
  project. The public repositories above need no permission beyond their licence. The private package must not be used without asking.
- Not looked into: patents; whether the AGPL allows the firmware as a whole (the same question exists for RIFT and digikit).
- The prototype copies no code, but Claude had read capicola's source before writing it. If that matters, treat it as derived: version 3, credited.

## 2. How it works

**Once a sample: the keyframes.** A small filter finds every place where the wave turns round (a local maximum or minimum), between frames too.
One is kept if its value differs by more than 0.001 of full scale from the last kept. Each is a time and a value.

**A voice, per output sample.** The sound is drawn as a smooth curve from keyframe to keyframe. Two positions move:

- the **grid**, at the tempo's rate: where the sample should be now;
- the **head**, at the pitch's rate: what is heard.

When they are more than K keyframes apart (the **leash**), a second head starts at the grid and the first fades into it. The fade is as long as the
next K keyframes: short in a dense attack, long in a bass note. Today's STRETCH does the same with fixed numbers: a jump every 2048 output samples, a
fade of 128.

**Three forms were made:**

| Form | What is played | When it splices |
|---|---|---|
| **KEY** (the paper) | the curve through the keyframes | the leash |
| **KEY-PCM** | the sample itself, two taps, as today | the leash: only the *count* of keyframes is needed |
| **ONSET** | as KEY-PCM | also: an attack is played at its own place on the grid, and a head never runs into the next one early |

Capicola itself has the second (its Quality knob at the top reads the input) and, for live input, a transient detector that moves the head. ONSET is our own
version for a sample that is known in advance.

**A change to the paper, needed for us.** Its leash counts keyframes only. A bass line has 149 a second, so 128 of them are 0.86 s and the
notes lose their place. Our limit: never more than 2,400 frames (50 ms) apart, no fade longer than that. Capicola has a rule of its own for this.
The files marked `no-limit` in `leash` have the paper's behaviour.

**The controls:**

| | |
|---|---|
| TUNE, the note | the head's rate only. BARS and the tempo set the grid's rate only. So they are independent, as today |
| tempo changes | the grid's rate changes in the next block; nothing is recomputed. As today |
| STRT, LEN | the grid runs from STRT to the end. A start between two keyframes needs a search once: an index every 64 frames makes it a few reads |
| loop | the grid wraps to STRT; the leash then brings the head over with a fade. Distances are counted across the wrap |
| REV | grid and head run down; the curve is the same read backward. ONSET would need the attack's end instead: off in REV |
| today's limits | rate 1/8 to 4, unchanged |

Loop and REV are design only: the prototype plays forward once.

**Stereo.** Keyframes of one side do not describe the other, so KEY needs a set a side. The *splices* must be common: one decision, from the
mean of both sides. [M] On the pad (sides correlated -0.24): common splices keep the correlation at -0.21 to -0.24 in every case; a separate decision a side
moves it to between -0.06 and +0.03, at every setting that splices. KEY-PCM needs one count for both sides and reads both from one word.
Today STRETCH plays (left + right) / 2.

## 3. The comparison

`scripts/stretch_capicola_proto.py`. **Today's STRETCH is our own model of the DSP program** (`dnfw.sampler.live.Harness`, the DSL text the build
assembles), not a copy; its levels before the amp. Four sounds made by the script, one bar at 120 BPM: a drum loop, a bass line, a stereo pad, a voice-like
sound. Lengths x 0.5, 0.8, 1, 1.25, 2, 4 (output length / input length); TUNE -7 and +7 at x 1. All files at -18 LUFS (K-weighted, no gate).
Leash 128 (capicola's own default). It says nothing about which sounds better: that is the User's to hear.

**The sample at its own speed and pitch** [M], error against the sample:

| | drums | bass | pad | voice |
|---|---:|---:|---:|---:|
| KEY | -15.6 dB | -12.5 dB | -16.8 dB | -18.5 dB |
| today | -52 dB | -80 dB | -65 dB | -69 dB |

KEY colours the sound even with nothing to stretch. The paper says so too (added saturation). KEY-PCM and ONSET do not.

**Drums: the 8 snares and hats** [M]. The first 6 ms of each, over 2 kHz, looked for in the output. "Found": how many are there. Error: against the place on the grid,
mean / worst, ms, of those found. "Again": attacks heard more than once.

| | today | KEY | KEY-PCM | ONSET |
|---|---|---|---|---|
| x 0.5 | 4 found, 9.6 / 21.7 | 3, 12.6 / 22.9 | 4, 15.7 / 25.0 | **8, 3.1 / 12.5** |
| x 0.8 | 7, 4.0 / 8.3 | 1, 0 / 0 | 3, 3.2 / 4.9 | 6, 0 / 0 |
| x 1.25 | 8, 5.3 / 8.3, 2 again | 8, 18.0 / 62.5, 11 again | 8, 18.0 / 62.5, 11 again | 8, 7.8 / 31.2, 7 again |
| x 2 | 8, 26.7 / 36.7, 11 again | 8, 35.0 / 78.2, 23 again | 8, 21.3 / 52.8, 24 again | 8, 8.7 / 34.8, 16 again |
| x 4 | 8, 60.1 / 78.0, 24 again | 8, 43.2 / 77.1, 44 again | 8, 39.4 / 80.1, 52 again | 8, 19.4 / 90.3, 26 again |

- Attacks heard again are how any splicing algorithm slows a drum loop. At leash 128 the paper's algorithm repeats **more** of them than today's.
- The leash decides it: KEY at x 2 repeats 23 with 128, 10 with 512, 8 with 1,024; at x 4: 44, 16, 4.
- ONSET's remaining errors: its simple detector finds 10 of the loop's 12 hits; the other two hats lie in a snare's or kick's tail.

**Level** [M], spread in dB against the source's level at the same place (20 ms windows; it holds timing differences too):

| | today | KEY | KEY-PCM |
|---|---:|---:|---:|
| bass x 0.5 / x 2 / x 4 | 1.8 / 1.4 / 1.8 | 2.9 / 2.5 / 2.7 | 2.7 / 2.4 / 2.6 |
| pad x 0.5 / x 2 / x 4 | 1.5 / 0.9 / 1.2 | 1.8 / 2.0 / 2.1 | 1.8 / 2.0 / 2.1 |
| voice x 0.5 / x 2 / x 4 | 5.7 / 3.9 / 5.3 | 4.8 / 6.3 / 6.9 | 4.7 / 6.3 / 6.9 |

The long fades between two heads that are not in phase are the likely cause (not proved). Today's STRETCH ends early: 38 ms at x 2, 113 ms at x 4 on the pad.

## 4. Cost: an estimate, not a measurement

Rule: cycles = instructions + 0.9 x (4 L2 reads + 10 DDR reads). The frame is 666,667 cycles for everything.

**Today**, 16 mono voices: 128,446 instructions, 161,130 cycles: 10,071 a voice. In the model a voice's block is 6,040 steps, 5,122 of them in the 32-sample loop,
which always reads both heads (128 DDR reads) [M].

How the rest was counted, by hand from the operations:

- a voice's fixed work: 1,300 (today's 919 model steps outside the loop x 1.33, the runner's ratio to the model, and 80 for the leash);
- KEY, a head: 14 instructions a sample if every variable is in a register; x 2.5 if written as our STRETCH is. Today's loop is 160 steps a sample;
- KEY, a step to the next keyframe: 20 instructions (one reciprocal) and 2 DDR reads = 38 cycles;
- KEY-PCM: high = today's reader and 134 more; low = a new reader of 30 instructions a sample for two heads, the same DDR reads.

**The worst case is keyframes, not samples.** All 16 voices may splice at once: two heads each. [M]:

| sound | keyframes a second | most in 32 frames |
|---|---:|---:|
| bass / pad (one side) / voice | 149 / 2,622 / 3,021 | 2 / 5 / 16 |
| drums | 10,912 | 23 |
| white noise | 21,512 | 21 |
| 20 kHz sine | 40,000 | 27 |

The rule "never two within one frame" bounds it at 32 in 32 frames. But a head at a higher pitch passes more: x 4 at +24 semitones, x 32 at +60. **So KEY needs a
hard limit**: 64 steps a head a block; past it the head finds its place by the index and skips keyframes (then it is a coarser sound, far above the
range where it matters [guess]).

| 16 voices, all splicing [E] | mono, cycles | stereo, cycles |
|---|---:|---:|
| today | 161,000 | 156,000 (plays the mean) |
| KEY, drums' densest 32 frames, own pitch | 63,000 to 85,000 | |
| KEY, +24 semitones, densest possible, no limit | 191,000 to 212,000 | |
| **KEY, with the limit (its worst case)** | **113,000 to 134,000** | **205,000 to 248,000** |
| **KEY-PCM (its worst case: the same for every sound)** | **55,000 to 163,000** | **63,000 to 206,000** |

ONSET adds one comparison a block and a table read. As today, a second note on a sounding voice doubles that voice's block.
**Code room is a problem of its own:** `smp.asm` is 23,570 of its 24,000 bytes, its second span 3,942 of 4,352. A new reader needs a new span or a lamp.

## 5. Analysis and storage

| | KEY | KEY-PCM, ONSET |
|---|---|---|
| stored | 8 bytes a keyframe (time, value), a set a side, and the index | a running count every 64 frames (4 bytes); ONSET: a short list of attacks |
| size against an int16 mono sample | bass 0.01, pad 0.22, voice 0.25, **drums 0.91**, noise 1.79, at most 4 | 0.03 for every sound |

Where to compute it:

- **At import, in the web manager:** samples already on the +Drive and recordings would have none, and every tool that writes samples would have to know it.
- **On the ColdFire at load:** it sees every frame, but its overview looks at one in 16. KEY's data would also go over the link (0.7 MB/s): drums load in about twice the time.
- **On the DSP, after the sample has arrived (recommended).** It already walks each loaded sample to check its sum. No file or project format changes. At 256 frames a block about
  6,300 cycles a block [E], 1 % of the frame, only while a load runs; it would keep up with the link (350,000 frames a second).

The result lives beside the pool in the DSP's memory and is made again at each load: nothing to save, nothing that can be out of date.
Its place is open: KEY could need as much as the pool itself; KEY-PCM at most 12 MB for a full pool of mono samples.

**A sample with no keyframes yet** (still loading, float32, an unknown format): the voice plays today's algorithm; chosen at the note, kept until the next one.
**FLEX recordings:** the recorder has each block of 32 frames in hand and can count them as they are recorded [E: about 640 instructions a block]. A take that
is replaced starts a new count. Until that is built, FLEX buffers on STRETCH play today's algorithm. The FLEX machine itself has no stretch and does not change.

## 6. Knob C

**Record 261** (WaveTone's MAST, frame slot 48, 0 to 127, default 64), read by the DSP at frame offset 264 of the track as the others are.

- No sample machine has ever used it. It is a sound parameter like the seven others on the page: saved with the sound, lockable, sent in the frame [by reading; to be
  checked in the emulator with SAVE / LOAD]. It is not in `machines.RECORDS` yet.
- 260, 257, 255 and 242 are free on STRETCH too, but other sample machines use them, and a lock stays with its record when the machine changes: an old LEN lock from GRID would switch
  the algorithm. With 261 only a lock left from WaveTone's own MAST could.
- The recorder's old records (243, 247, 248, 251, 252, 253, 259) are out: v0.15 to v0.21 saved them with the sound.

| Position | Value written | The DSP reads | Header text |
|---|---:|---|---|
| **GRAIN** (default) | 64 | under 96 | GRAIN |
| **KEYS** | 127 | 96 and up | KEYS |

Label `ALGO`, one detent a choice (`QUANT`). Every project of today holds 64 unless an LFO, a CC or a WaveTone lock moves this record, so it plays as now; the
GRAIN path stays the same code. To check before a build: that record's value in old projects, and `fmt.c`'s range of our records, which ends at 260. A third position
(another leash, or ONSET) fits between the two: 96, with 112 as the next border. On an older firmware the record is ignored.

## 7. Recommendation (first stage; section 10 replaces it)

1. If the User likes KEY's colour, it is an effect of its own, and only KEY has it. It is the dear one: memory up to the size of the samples, a limit on its steps, and twice the work in stereo.
2. If the User wants a **cleaner stretch**, KEY-PCM or ONSET: almost no memory, a cost that does not depend on the sound, and stereo at one count. On the drum loop only ONSET is
   closer to the grid than today's in most cases measured. It is our own idea, tested on one loop, with a simple detector.
3. By the numbers alone the paper's algorithm at leash 128 is not an improvement on these four sounds. Listening decides.
4. Whatever is chosen, STRETCH in stereo can be made for today's algorithm too: its splices are at fixed times, so both sides share them already.

## 8. Not checked

- Nothing ran on the DN2 or in the SHARC runner; the costs are counted by hand.
- The prototype has no loop, no REV, no moving tempo and no STRT / LEN. It uses float64; the DSP has float32.
- Capicola's own program was not built or run, so the prototype's sound was not compared with it. Its Quality, Drive and Character knobs are not in it.
- Real recordings: three (section 10): a bass and two pads. No recorded drums, voice or full mix.
- Whether MACHINE SEL, presets and CC leave record 261 at 64 on a STRETCH track.

## 9. Questions for the User (first stage; the open one is at the end of section 10)

1. After listening: KEY, KEY-PCM, ONSET, or none?
2. The leash: fixed (which: the `leash` folder has 32, 128, 512), or more positions on C?
3. The names on C: GRAIN and KEYS?
4. Stereo: at once, for the new algorithm only, or for today's too?
5. FLEX takes: in the first version, or later?
6. Tell the author before a release? The licence does not ask for it; the 2026-11-08 wish was about his private code.

## 10. Real recordings: why today's sounds bad, and what fixes it

`scripts/stretch_compare.py`, 2026-12-25. Three recordings of the User's: a bass and two chord pads, stereo, 10 s of each. Lengths x 0.8, 1.25, 1.5, 2; TUNE -5 and
+5 at x 1. Today's is our model of the DSP program again. A short replica of its splices, used to change one thing at a time, matches it to -38 dB or better in all 18 cases [M].

**The numbers.** *Alike*: the correlation of the old and the new head during a splice: 1 = the same wave, 0 = unrelated, -1 = they cancel. *Spectrum*: mean difference from
the source read at the same pitch and place, 30 Hz to 8 kHz; 0 = the same. *Ripple*: how much the level moves at the grain rate, 23.4 times a second.

### Why

1. **No similarity search: the main cause** [M]. Every 2,048 samples the head jumps a fixed distance (410 frames back at x 1.25, 512 forward at x 0.8), wherever the wave is.
   The strongest partials here have periods of 275 to 734 frames, so a jump often lands near the opposite phase. On the bass at x 1.25 the mean is **-0.63**: most splices cancel.
2. **The fade is too short** [M]: 128 samples, a sixth to a half of those periods. Alone, a longer fade helps little; with the search it matters on pads.
3. **Attacks** [M, by the script's own detector, 21 in the bass]: at x 2, 20 of 21 are heard twice or more, 33 ms from their place on average; at x 0.8, 3 are lost.
4. **Mono** [M]: STRETCH plays (left + right) / 2. The bass loses nothing (its side signal is 26 dB down); the pads lose their width (side 7 dB under the middle).

One change at a time, spectrum difference in dB [M]:

| | today | only a fade of 1,024 | only the search | both |
|---|---:|---:|---:|---:|
| bass x 1.25 | 6.3 | 5.1 | 3.1 | 3.1 |
| bass x 2 | 6.7 | 6.4 | 4.8 | 5.0 |
| pad 1 x 1.25 | 9.7 | 7.9 | 3.7 | 2.7 |
| pad 2 x 1.25 | 9.4 | 8.0 | 5.2 | 3.3 |

**On the User's DN2** (USB recording and DSP reads by the coordinating session, 2026-12-25): the pad loop is 1,559,082 frames, 32.5 s, about 16 bars at 120 BPM. With BARS at its
maximum, 8, STRETCH ran at 2.03 frames a sample; at a lower BARS it ran at its clamp, 4. That is the "chopped" sound. The recording matches the replica of today's splices to -31 to
-35 dB everywhere, crossfades included, once each jump comes 32 samples (one block) earlier than in the replica. So the DN2 did what the code says: **no bug beyond the
method and the range of BARS.**

### The variants

| | |
|---|---|
| **2 search** (the small fix) | today's grains of 2,048. Each jump goes to the place within 768 frames of the grid that continues the old head best (WSOLA's idea, 1993); fade 1,024; no jump if the head may simply go on |
| **3 search + attacks** | 2, and each attack is played once, at its place; the fade's gains corrected for the correlation, so it does not dip |
| **4 search, long** | 3 with grains of 4,096 and 1,200 frames of search |
| KEY, KEY-PCM, ONSET | as in section 2, leash 128; the limit is 2,400 frames for the bass and 4,800 for the pads, the better one of each in a sweep |

All read both sides with common splices. Means of the six cases [M]:

| | bass: alike | under 0.5 | spectrum, dB | ripple, % | pads: alike | under 0.5 | spectrum, dB | ripple, % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| today | -0.07 | 69 % | 6.1 | 2.4 | 0.06 | 66 % | 9.7 | 2.2 |
| 2 search | 0.90 | 6 % | 3.6 | 0.7 | 0.93 | 0 % | 3.6 | 0.6 |
| **3 search + attacks** | 0.81 | 12 % | 3.6 | 1.1 | 0.93 | 0 % | 3.6 | 0.5 |
| 4 search, long | 0.73 | 23 % | 3.7 | 1.6 | 0.93 | 0 % | 3.5 | 0.4 |
| KEY | 0.15 | 78 % | 6.5 | 0.6 | -0.10 | 88 % | 6.3 | 0.4 |
| KEY-PCM | 0.15 | 80 % | 4.9 | 0.6 | -0.10 | 88 % | 4.3 | 0.4 |
| ONSET | 0.17 | 79 % | 4.5 | 1.3 | -0.10 | 88 % | 4.3 | 0.4 |

- The search removes most of the error on all three files. Capicola's splices are as unrelated as today's; there are only fewer of them, with longer fades. KEY adds its own colour.
- **The search alone makes the timing of attacks worse**: 21 ms off on the bass at x 1.25 against 8 today, 54 against 33 at x 2. So 3, not 2, is the one for anything with attacks.
  Its 0 ms and 0 doubled hold by construction: the list of attacks that steers it is the one it is judged by. An attack the detector misses is treated as in 2.
- 4 has about half the jumps at x 2, but on the bass more bad ones (17 to 30 % under 0.5, against 8 to 15 %).
- x 2 stays the hard case for all.

### Cost [E], 16 voices, by hand as in section 4

| | mono | stereo |
|---|---:|---:|
| today | 161,000 | 156,000 (plays the mean) |
| the reader, rewritten: KEY-PCM's low count | 55,000 | 63,000 |
| the search of 2 and 3: 25,000 multiply-adds for the coarse pass (means of 8 frames), 4,400 for the fine one (every 4th frame), a grain, spread over its 64 blocks | 35,000 to 55,000 | 60,000 to 90,000 |
| attacks and gain correction (3, 4) | 5,000 | 5,000 |
| **3 in all** | **95,000 to 115,000** | **128,000 to 158,000** |
| **4 in all** (its search is spread over 128 blocks) | **85,000 to 100,000** | **110,000 to 135,000** |

- **This holds only with a rewritten reader** (30 instructions a sample for two heads; not proved). The search added to today's reader is 196,000 to 216,000: over 160,000.
- The prototype's fine pass uses every frame, not every 4th. That shortcut, a cheaper one, and the search on the mean of both sides are tested in section 11: they hold.
- The search for a jump runs during the grain before it, so its cost is constant and the note starts at once. A tempo change shows one grain (43 ms) later than today.
- Memory: about 2 KB a voice [E] and a short list of attacks a sample. No keyframes, no change to the files.
- Code room: as in section 4, a new span or a lamp.

### Recommendation

1. **Build 3 (search + attacks), in stereo**, with knob C free for another use, or as GRAIN / SMOOTH if today's roughness is wanted as an effect.
2. First step: the reader and the search without attacks (2), measured in the SHARC runner. It proves the cost, and is already the fix for pads.
3. Drop KEY-PCM and ONSET. Keep KEY only if the User likes its colour.

Not checked: recorded drums, voices and full mixes; loops, REV and moving tempo with a search; float32; any of it on the DSP.

**The User listened (2026-12-25), judging sound only, not cost:** "today and key [...] can be dropped". So today's STRETCH and KEY are out. 2 search, 3 search +
attacks, 4 search long, ONSET and KEY-PCM remain; the User has not chosen between them. (This leaves nothing of today's for knob C to choose, and drops
the "Keep KEY" of point 3. Point 3's "Drop KEY-PCM and ONSET" is Claude's proposal, not the User's choice.)

## 11. 2 search, built

`dnfw.sampler.stretch`, 2026-12-25, in place of today's grains. Mono, stereo (with its switches) and float32. In no build yet; not heard on a DN2.

### The cheaper search holds

`stretch_compare.py shorts`, and one more search in the same frame. Means of the six cases and one octave up, 2 search [M]:

| alike / spectrum, dB | bass | pad 1 | pad 2 |
|---|---:|---:|---:|
| full: means of 8 frames, then every frame, both sides, over the whole fade | 0.88 / 3.82 | 0.95 / 3.57 | 0.90 / 3.96 |
| every 8th frame in the fine pass, the sides' mean, at most 1,024 frames | 0.86 / 3.83 | 0.95 / 3.52 | 0.90 / 3.96 |
| **built: every 16th frame (64 points) at 96 places 16 apart, then at 34 places 1 apart** | 0.86 / 3.78 | 0.94 / 3.52 | 0.90 / 3.98 |

On synthetic drums it is worse at joining (0.58 against 0.62), the spectrum a little better (4.97 dB against 5.09).

### How it works

- One head reads at the note's pitch; the grid is where the tempo wants it. After 2,048 samples the head may jump, at most 768 frames from the grid; not at all when it is that near already.
  So x 1 at the own pitch is the sample itself, times LEV.
- **A note starts on its own head alone.** Until now it began with 128 samples of crossfade from a head that wrapped to the sample's end: other material.
- **The worst block is bounded**: one search job at a time for all 16 voices, in three stages, one stage a block. 16 voices that all splice in the same block need 48 blocks; a grain has 56 for it.
- Every index is held inside the slot before it becomes an address, so no knob, loop, length or direction reads outside the sample.
- **Near the end of a region that does not loop** grains get shorter (down to 1,152 samples), so that the last head can fade out inside the region. At a quarter of the speed the
  frames 1,200 to 2,500 before the end are heard 8 times, not 4, and the last 1,000 almost only while they fade out [M]. An attack there is weak; a loop does not have this.
- Code: 5,026 bytes (5,356 with stereo) in L2 `0x200A0000`, free since 2026-12-24; 148 of its 5,568 left with stereo. smp.asm is about 1,500 bytes shorter.
- For 3 (attacks): `target` is the one place that decides when the next splice comes and where to; the gains' correction belongs in `read`. It needs about 600 bytes more [E]: `target` (scalar code) would
  move into the room the old grains left in smp.asm; no other code moves. For 4 (long grains): three constants, and a scratch check that refuses a reach that does not fit.

### Proof

`sharc_stretch_step.py`: the assembled code in the SHARC runner against the model, **every word the model writes, tolerance 0**, 22 cases: x 0.25, 0.5, 1, 2, 4 frames a sample, mono, stereo, float32,
TUNE, loops, backward, regions of 2,047, 2,500 and 3,000 frames, notes struck again, tempo, STRT and LEN moving, 16 voices together and spread. The DSP does the model's float32 arithmetic, so there is nothing to tolerate.

`test_sampler_stretch.py`, the model against numpy: its splices lose at most 0.08 of the score on average (0.25 on one) to a search of every place: the size of the shortcut's loss above. A sine's level stays within 6 %. x 1 is
the sample to 1e-6. No read outside the sample at 9 lengths from 1 to 4,097 frames, in every PLAY mode and format.

The three recordings through the model, in stereo (`stretch_compare.py dsp`) [M]:

| | the DSP program: alike | under 0.5 | spectrum, dB | the rendered 2 search: alike | under 0.5 | spectrum, dB |
|---|---:|---:|---:|---:|---:|---:|
| bass, mean of the six cases | 0.88 | 7 % | 3.59 | 0.90 | 6 % | 3.60 |
| pad 1, mean of the six cases | 0.95 | 0 % | 3.29 | 0.95 | 0 % | 3.36 |
| pad 2, mean of the six cases | 0.89 | 0 % | 3.79 | 0.90 | 0 % | 3.80 |

The bass's attacks are as badly placed as in 2 (52 ms off at x 2, 14 of 21 doubled): that is what 3 is for.

`gate_hwrules`'s check passes with both switches off, both on, and only DN2_CHAIN. With both on it first found two branches too close together; a NOP parts them now.
The other sample machines (ONESHOT, WERP, REPITCH, GRID, SLICE, FLEX; int16, float32, stereo; 6 random settings of each) play the same words in the model as before,
and are bit-exact to it in the runner (`sharc_waverider_m5.py --steps smp`, `sharc_pair_step.py`).

### Cost [M], the runner's

Instructions + 0.9 x (4 x L2 + 10 x DDR reads), a block; the limit is 160,000.

| | on average | worst block | estimated in section 10 | until now |
|---|---:|---:|---:|---:|
| 1 voice, mono | 4,300 | 20,300 | | |
| 1 voice, stereo | 4,200 | 18,400 | | |
| 16 voices at x 2, mono, all splicing together | 66,800 | **93,100** | 90,000 to 110,000 | 161,000 |
| 16 voices at x 2, stereo, all splicing together | 66,100 | **90,500** | 123,000 to 153,000 | 156,000 (the mean) |

(The estimates are 3's without its 5,000 for attacks.) A stereo voice costs no more than a mono one: both sides share the splices and the search, and one 32-bit read holds both.

### Not verified

On a DN2: nothing (sound, load, the frame guard with it). The cost is of 16 STRETCH voices alone, not beside other machines. Drums, voices and full mixes: synthetic ones only.

## 12. BARS 16 and 32

STRETCH and REPITCH, 2026-12-25. Loops of the User's last about 32 s; BARS ended at 8. At 120 BPM that is 2 frames a sample, where every other grain of the music is left out, whatever the method. 16 gives 1.015: nearly the sample itself.
WERP stays at 8: its segment tables end at 256, and 16 bars would need 512.

### The stored value

BARS is stored as 0..100; the knob sets 0, 25, 50, 75 for 1, 2, 4, 8, and the code reads everything from 63 up as 8. The record is stock's, which ends at 100.

**16 is 0x4BA5 and 32 is 0x4B5B: 8's value (75) with a mark in the low byte** (`dnfw.sampler.machines` BARS_MARKS; `csrc/sampler/bars.h`). The mark counts from 63 up and on STRETCH and REPITCH alone. Any other low byte is 8 as before,
and an older build, which reads the high byte only, plays 16 and 32 as 8. The marks are odd (an NRPN's 14 bits give even low bytes) and neither 0x55 nor 0xAA (a third of a unit).

Until now no knob wrote such a word: BARS' knob stored 0x0000, 0x1900, 0x3200 and 0x4B00 alone, and a lock whole units with low byte 0 [M]. What would change: a value from 63 to 100 whose low byte is exactly 0xA5 or 0x5B, which only a
program that writes all 16 bits could have made.

### How it works

- **The knob**: 1, 2, 4, 8, 16, 32, four detents each, also for a held trig's lock (until now such a lock went in single units). A plain value written from a computer stays as it was; a marked one is kept as it comes.
- **An LFO or a matrix route** adds to the whole word, so its low byte could have become a mark by chance: 8 would have jumped to 16 or 32 now and then. `smp_lfo_fix` (`link.c`) puts back the low byte of the value itself, as it does for SAMP's bank.
  So a modulated 8 never goes above 8, and a modulated 16 is 16 from 63 up and 1, 2 or 4 below.
- **The header** says the bars. Until now it said "75%" for 8: a loop in `smp_formats` put stock's text back on the same record right after ours.
- **The app** shows 16 and 32 and restores them with its undo; a drag in the app gives at most 8.

### Proof

`emu_bars16.py` (gate step `bars16`), the build's own ColdFire code on stock's paths, both words on both machines: the knob (turns, FUNC, pressed), the header and the page, locks with one and two trigs held, LFO1 at full depth through the smoother,
the LFOs and the routes, a sound's SAVE and LOAD, a project's save and load (sounds and locks), the four copies (track, page, trig, sound), the voice, a lock's builder and a sound lock, and every other knob of the page. The low byte is kept on every one.

`sharc_stretch_step.py`, the assembled DSP code in the runner, every word equal to the model's: a loop of 1,559,082 frames at 120 BPM (16 bars are 1,536,000 samples), int16 and stereo, forward from its start and backward from its end [M]:

| | asked | it ran at |
|---|---:|---:|
| STRETCH, REPITCH at 16 | 1.0150 | 1.0150, 1.0151 |
| STRETCH, REPITCH at 32 | 0.5075 | 0.5075, 0.5075 |
| STRETCH, REPITCH at 8, as today | 2.0301 | 2.0301, 2.0301 |

A STRETCH voice at 16 costs 3,030 a block on average (3,070 in stereo) and 3,600 at worst: so near its own speed it hardly searches. At 8 it is 4,350 and 20,400.

`test_sampler_bars.py`: the DSP's model, `dnfw.sampler.machines` and the ColdFire's header agree on every word; WERP's segments of a marked word are 8 bars'.

### Not verified

On a DN2: nothing. The matrix was not run on its own: its routes and the LFOs meet in one word, which `smp_lfo_fix` corrects after both.

## 13. ALGO: SMOOTH, BEATS, PADS

2026-12-25, the User: an algorithm knob on STRETCH; after listening, PADS too ("yes if we have a pad variant sure"). Knob C of the page. In no build yet; not heard on a DN2.

| | for | how |
|---|---|---|
| **SMOOTH** (default) | most sounds | section 11's search, bit for bit |
| **BEATS** | drums | the same, and it finds the attacks ahead of the grid: each is heard once, at its time |
| **PADS** | held sounds | the same search with grains of 2,560 samples and cross-fades of 2,048 (SMOOTH: 2,048 and 1,024) |

### BEATS

- **The finder** reads 31 points a block, every 4th frame (every 8th above two frames a sample), up to 4,096 frames ahead of the grid. An attack is a step or a point more than twice the largest of late (which fades by 7 % a block),
  at least 2,400 frames after the last. Two are kept. Nothing is stored with the sample.
- **The landing**: when the grid is 160 samples from an attack and the head is not on it, the head jumps there with a fade of 128 samples (32 when less than 128 are left), so the fade is over when the attack comes.
- **No doubled hits**: an ordinary jump is dropped when the finder reports a new attack, is not begun when it would not be over before the attack, and comes early when the head would reach the attack before the grid does.
- At the sample's own speed and pitch it never jumps: the sample itself.
- **Turned on under a note**, the finder listens to 2,400 frames before it trusts itself. Without that a wave's own swell counted as an attack, with a landing of 32 samples: a click (found by the test, x 1.5).

### PADS

Stage 1's model had 4,096 and 2,048 with twice the reach. On the User's two pad loops (x 0.5, 1.5, 2) [M]:

| | spectrum error, dB | spread of the level, dB |
|---|---:|---:|
| SMOOTH | 4.22 | 1.28 |
| stage 1's (4,096 / 2,048, twice the reach) | 3.97 | 1.68 |
| **PADS as built (2,560 / 2,048, SMOOTH's reach)** | **3.77** | 1.42 |

So the spectrum is better than both, the level a little less steady than SMOOTH's. It needs no search code of its own.

### The knob

- **The word**: record 261 (sound slot 48), as OCT on SLICE and GRID: the algorithm's place in the list in the high byte, 0x5B in the low one (`machines.algo_word`, `csrc/sampler/algo.h`). Every other word is SMOOTH: the default 0x4000, an octave
  SLICE left there, an older project's. New algorithms go at the end of the list, `machines.ALGOS`, the one place that has the names.
- Four detents an algorithm, [FUNC] + turn one a jump. A p-lock carries the marked word (`smp_lock_write`, as OCT's). LFOs and routes do not move it (`smp_lfo_fix`).
- The page shows the name without a box: SMOOTH is wider than OCT's.
  The name stands there once (2026-12-25, the User): under it the caption stays ALGO, also while the knob turns, with SYN held and on a
  p-lock (`smp_page.c` `cell`, `says`); the second screen has no caption. The title bar still says "Algorithm=..." after a turn, as stock's.
  The same for every control of ours that is drawn as its value's text: OCT, SLCE on a slice, LEN of slices, BARS and SEG; and a choice
  in a box on the Monomachine-style pages with SYN held (`md_page.c`).
- An algorithm is read every block, so a lock or a turn acts at once; a cross-fade that runs keeps its own length.
- The app has no text for this record (nor for OCT).

### Proof

`test_sampler_stretch.py` (the model: attacks once and in place, PADS' lengths, no read outside the sample, ALGO turned at random under a note, a note struck again in a fade, both sides on the same jumps), `test_stretch_algo.py` (the
ColdFire's words are the DSP's), `sharc_stretch_step.py` (the assembled code, every word the model writes, tolerance 0: 51 further cases), `emu_algo.py` (gate step `algo`: the panel's knob, both screens, the name once, p-locks, LFOs, SAVE and LOAD, a
project, copies, a sound lock).

Sixty drum loops made up after the finder's constants were fixed, 771 attacks [M, the Python model]: it misses 49 and reports 17 that are none.

| | lost, SMOOTH -> BEATS | doubled | mean time error, ms |
|---|---:|---:|---:|
| x 0.5 | 377 -> 30 | | 17.6 -> 0.6 |
| x 1.5 | | 378 -> 24 | 30.1 -> 2.0 |
| x 2 | | 752 -> 52 | 51.2 -> 3.7 |

Cost, a block, as section 11 counts it (the limit is 160,000) [M, the runner]:

| | 1 voice, mean | 16 voices, mean | 16 voices, worst block |
|---|---:|---:|---:|
| SMOOTH, x 2, mono / stereo | 4,400 / 4,300 | 68,400 / 67,500 | 94,700 / 91,900 |
| BEATS, x 2, mono / stereo | 3,900 / 4,600 | 69,500 / 68,100 | **97,900** / 95,200 |
| PADS, x 2, mono / stereo | 3,600 / 4,700 | 71,700 / 70,600 | 94,800 / 92,000 |

(The 16 all find, search and splice in the same blocks. Choosing the algorithm costs SMOOTH about 47 instructions a voice.)

Room: the DSP's code grew by about 2,600 bytes, in the two spans STRETCH has (54 and 190 bytes left; with stereo 74, 244 and 248). The ColdFire's by 172 bytes; the 24 header texts of the
Monomachine-style machines became one body with an entry each (`fmt.c` MFN), which freed 392.

### Not verified

On a DN2: nothing. The drum loops are synthetic. An attack softer than twice what came just before it is missed, and is then treated as by SMOOTH.

## 14. The old samplers' stretch: listened to, not wanted (2026-12-25)

Two candidates in the manner of the Akai samplers, computed offline: CYCLE (pieces of 1,000 frames repeated, an S950's flutter) and METAL
(320 frames, rings). The User listened to them beside SMOOTH and chose neither: ALGO stays SMOOTH, BEATS, PADS.

## 15. HITS and ONSET (2.1.1, in work on claude/stretch211)

2026-12-27, the User and main: two more ALGOs, after PADS: **HITS** (the listening page's C3c) and **ONSET** (a KEY-PCM leash with
attacks). `machines.ALGOS = SMOOTH, BEATS, PADS, HITS, ONSET`. BEATS stays as it is. Prototypes: `worktrees/stretchab` (c3fix.py,
cfix.py, beats_fix.py; offline, whole-file).

**State on the branch.** HITS and ONSET play (below). A HITS or ONSET note plays BEATS (`stretch.AS_BEATS`) while its sample's table
is not ready yet, and when it plays backward.

### The gate step

`stretch` (`scripts/sharc_stretch_step.py`): every case's words as its model's, tolerance 0, in the SHARC runner. SMOOTH's, BEATS'
and PADS' output are held to what main played before HITS and ONSET came in: a sha256 of each case's output words
(`scripts/stretch_golden.json`, written by `--write-golden` on main be8575bb's model).

### Costs: measured on main, estimated for the new ones

The runner on the User's three recordings (3 s stereo int16), main be8575bb, every case bit-exact to its model [M]. Medians of a voice's
block: one head 3,087 (SMOOTH) / 3,165 (BEATS), two heads 4,897 / 4,957, a search stage about 16,700. 16 voices started together, the
worst block: SMOOTH drums x2 91,863, BEATS drums x2 103,021 (STRETCH's limit: 160,000).

| HITS, the worst block [E] | a voice | 16 voices |
|---|---:|---:|
| 6 grains, today's 2-tap reader | 15.2k | 244k |
| **4 grains, a 1-tap grain reader (chosen)** | **8.4k** | **134k** |
| tonal tails (the search) | | about 142k |

ONSET [E]: about 5.3k a voice, 85k for 16.

ONSET as built, in the runner (`stretch`'s ONSET cases, every word as the model's) [M]: **16 voices 130,789 at worst** (stereo x2,
started together; 83,491 on average), 116,998 (mono x0.5, started 4 blocks apart; 81,537 on average); one voice 38.9k / 44.3k at
worst. The average is the estimate's; the worst blocks are those of the table's building and of BEATS before it (BEATS alone, 16
stereo x2: 97,920). The User's recordings 1.5 and 2 x slower, one voice, through the runner block by block (every word as the
model's in all 6,750 / 9,000 blocks): median 5.4k, worst 45.2-55.3k [M] (`out/onset-dsp/*_onset-dsp.wav`, beside the model's
`out/onset-model`; against the model on the same 3 s sources: every attack found, within 2 ms but one at 10 ms, mean loudness
apart 1.2-1.6 dB).

HITS as built, in the runner (`stretch`'s HITS cases, synthetic drums at half speed, past the table's building, every word as the
model's) [M]: one voice 35-44k at worst; **16 voices 148,822 at worst** (stereo, started together; 114,524 on average), 137,939 (mono,
started 4 blocks apart), with ONSET's keyframe counts in the table's building and the fade at a turn of ALGO (before them: 143,927
and 125,811). 4 grains fit: no fall back to 3. The User's recordings 1.5 x slower, one voice, through the runner block by
block (every word as the model's in all 6,750 blocks): median 8.1-11.1k, worst 45.2k [M] (`out/hits-dsp/*_hits-dsp.wav`, beside the
model's `out/hits-model`).

### The table: one a sample, built on the DSP when a note first needs it

- **What**: the hits (frame, attack length, tonal flag, the three bands' peaks; about 24 B each), the three expander bands' levels every
  1 ms (8-bit dB, 3 KB a second of sample) and ONSET's keyframe count every 64 frames (1.5 KB a second). About 4.7 KB a second.
- **Who**: one job at a time for all voices (`hitsbuild`, `hitsfind`, `hitsseg`, `hitskeys`, driven by `hitsrun`), one step a block in
  the first HITS or ONSET voice that finds the job busy, at most 16.1k instructions a step [M, run mode: filter with ONSET's counts 16.1k
  on noise (the counts about 6k of it), finder 11.0k, the tonal lags 11.6k]: 1,488
  blocks for 2 s of drums, about 0.5 s of building a second of sample [M]. Run mode equals the reference (`hitstab`) word for word on
  drums, synth and field (14/14, 7/7, 5/5 hits) [M]. A note whose table is not ready plays BEATS.
- **The hit finder** keeps its own bands (under 150 Hz, 150-2,500, over 5 kHz): on the expander's (200 / 2,500) the field recording kept
  9 of its 15 hits [M]. The tonal test on means of 4 frames, lags 24..300 (coarse every 2nd, then +-1), 3,072 frames (so its vector fits L1) gave
  the prototype's decision in 77 of 78 tails (drums 49/49, synth 17/18, field 11/11) [M].
- **Key**: the slot entry (address, frames, format) and a fingerprint (3 of its words), checked each block of a HITS voice
  (`hitsrun`: 16 entries, a least-recently-used stamp each).
- **Where**: an area of the dt2 lamp, placed by the loader from the lamps' DDR pool (`lou.DDR_POOL`, 0x81600000..0x81EF1000, 9,375,744 B),
  its bounds checked as every lamp area's (main, 2026-12-27: no other place). Its size, 1 MB, from the 2.1.0 lamps all loaded at once
  [M, `rel210/out/lamps`]: DDR areas 1,064,960 B (rift16 278,528, riftx 786,432), 551,444 B more if every L2 area that may fall back to
  DDR does; 7.40 MB left at worst, so 6.40 MB with the store. When the store is full the least recently used table is dropped whole
  before a new one is written; nothing is written past the area's end.
- **The ColdFire**: two names more in fmt.c's `smp_algos` (.data, 16 B). Main's C image is 739,508 B of its 741,376 B span: 1,868 B
  left [M], nothing moves.

### HITS, as it plays

The code: `hitsplay` (the table's attacks in place of BEATS' finder, `reset`, `play`), `hitsgrain` (segments, the grains' share,
placing and scheduling), `hitsmix` (the head's share, the makeup gain, the 4 grains through a 1-tap reader), `hitsexp` (the 3-band
expander), `hitsmath` (window, rsqrt, exp2 by polynomials), each voice's words in the dt2 unit's L2 area (`hitsrun`, 256 B a voice).
`stretch.render` calls `hits_play` between the head's read and `out`, for HITS voices only: SMOOTH, BEATS and PADS are held to main's
output by the step's golden digests. The finder's constants are at the top of `hitsgrain`, `hitsexp` and `hitsplay` (main: keep them easy
to change after the User's A/B listening).

Relocations: the tables' code reads the area's words through I5 (`Prog.based`, `hitsrun.BASE_I`), so the area's address is in the code a
few times, not once a word: the dt2 unit had 1,300 relocations with plain addresses (the loader takes `reloc.RELOC_MAX` = 1,024), 38 area
literals are left [M]. The store's end is written as end - 4 + 4: an address at an area's end is in no area's link window
(`genie.text_refs`).

Segments begin 96 frames before each hit. Slower than the source: the attack as it is (20-40 ms), then a 384-sample fade into the tail.
A tonal tail goes on with the search (SMOOTH's, its grid moved so that it comes to the next hit on time). A noisy tail is 4 soft grains
(Hann 2,880, hop 480 x U(0.6, 1.4), +-384 frames of jitter, 240 frames from the places read in the last 100 ms, the best of 4 tries),
read with one tap. Three bands (under 200 Hz, 200-2,500, over 2,500; two 2-pole filters a side) are pulled down by (the source's level
there / the hit's peak) ^ 0.3, the gains set once a block and moved to sample by sample. A turn of ALGO to HITS or away from it fades
the grains and the expander in or out over 512 samples (`hitsplay.WET_STEP`; they go on while they fade out): before, a turn under a
stereo note clicked, up to 0.8 on a 90 Hz sine (`test_hits_play`), found once ONSET's table made HITS' table ready in
`test_sampler_stretch`'s turns. A 128-sample fade into the next attack. Faster than the source: each
segment as it is, cut at the next one. Backward: BEATS. A seed a voice for the random numbers.

### ONSET, as it plays

The User's choice (2026-12-27, after listening to `out/onset-model`'s "onset-a"): the attacks are the table's hits, as HITS' (not the
prototype's peak rule alone), and the splice limit is the prototype's: 2,400 frames when the sample has more than 4 of the peak rule's
hits, else 4,800 (the table's header keeps that count). The sound's reference: `scripts/stretch_onset_model.py` (numpy).

**The keyframe counts** (`hitskeys`): the listening page's keyframes (the B-spline's extrema of the sides' mean, EPS 0.001, a frame
apart, a flat part over 64 frames held to its end) are counted as the filter step reads each chunk; the table keeps the count at every
64th frame (4 B, 3 KB a second of sample) after the hits, its address in the header. The reference `hitskeys.counts` equals the
prototype's keyframes exactly; the DSP's (float32, a reciprocal by three Newton steps) within 5 of 18,232 on noise, exact on a tone [M].

**The player** (`onsetplay`, in `stretch.jump` where SMOOTH's search jump would be; no search stage for an ONSET voice with its table).
BEATS' landing on the table's attacks as HITS' (`hitsplay.attacks`, `stretch._beats`). Each block with no fade going on and at least
1,024 samples after the last attack (or the note's start): the head jumps to the grid when the counts at the head and at the grid
(each read in a straight line between two counts) are over 128 apart, when the two are over the limit apart, when the head is at the
region's end and the grid is not, or when the head is within 128 frames of the next attack before its landing. The jump never goes to
within 128 + 1,200 frames before the next attack, nor before the region's start (whole frames: the head keeps its fraction). Its fade is
the frames of the next 128 keyframes from the grid (48 .. the limit), at the head's rate, over before the landing and 128 samples
before the attack; with less than 32 samples of room there is no splice. A loop: the grid round the loop.

Against the numpy model on the User's drums 1.5 x slower (run mode, after the table): every attack within 2 ms of the model's, 100
splices against the model's about 95, median fade 466 frames against 457 [M].
