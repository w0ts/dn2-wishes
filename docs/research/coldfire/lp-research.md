# What a Launchpad host (Jank) can read from a Digitone II, and where (2026-11-23)

Asked for Jank, a MIDI-clock box with a USB host that will drive the DN2 from a Novation Launchpad X over USB and
asks the DN2 for state through the test channel (`docs/guides/tools/remote-ui-protocol.md`). Analysis only: no firmware change,
no build, nothing written to a unit.

**Method.** Static reading of stock OS 1.12 MAIN OS (`section_3_MAIN_OS.bin`, base `0x40000400`) with a small
capstone-based ColdFire disassembler (MVS/MVZ/MOV3Q decoded by hand), the repo's shipped C (`csrc/`), and the
existing docs. The ColdFire emulator could not run for this note (its digikit checkout is not on the machine the
note was written on), so **nothing below is newly measured**. Confidence labels:

- **MEASURED**: an earlier emulator or hardware measurement, cited (and its OS version given);
- **READ FROM CODE**: read in the 1.12 disassembly or in shipped C, addresses given;
- **UNKNOWN**: not found; how to find it is given.

All addresses are OS 1.12. BSS is 1.11 + `0x1000`, fast SRAM `0x8000xxxx` is unchanged (`docs/design/system/os112-port.md` §1).

## Summary

| Q | Answer | Evidence | Confidence |
|---|---|---|---|
| Q0a | Yes. SETTINGS > MIDI CONFIG > PORT CONFIG > **OUTPUT TO** = DISABLED / MIDI / USB / MIDI+USB (0..3; bit 0 = DIN, bit 1 = USB). **USB** keeps notes, CC/NRPN, clock, transport and program change off the DIN out | option table `0x401e8e08`; getter `0x40048254` (settings +0xb4); routers `0x40123372`, `0x401233de`, `0x40123484`; MIDI task cache `0x446181f0` | READ FROM CODE |
| Q0b | The test channel's replies go to USB only, whatever OUTPUT TO says, and it answers only requests that came in over USB | `link.c` `smp_rx` (source 2/4 only) → `SYSEX_SEND(.., PORT_USB=2)` = `0x401236D2` → `0x40123484` port 2 → USB sender `0x40004734` only | READ FROM CODE |
| Q0c | Send through `SYSEX_SEND` with port 2, from a task (never the audio interrupt). The USB sender spins while its ring is full, so an unasked message to a host that stops reading can stall the sending task | `0x40004734` wait loop `0x400047a2..0x400047b0` | READ FROM CODE (stall unmeasured) |
| Q1a | Selected track: u32 at `0x42432a69` (byte `0x42432a6c`), 0..15 | `0x40046bfe` = project settings +8; read directly at `0x40120f5c` | READ FROM CODE (address used by shipped scope/waverider) |
| Q1b | Keyboard SCALE / ROOT / a third field (encoder E) live **in the pattern**, per track or per pattern (one flag bit each). Per track: track +0x492 scale (0..34), +0x494 root as a MIDI note (60 if unset), +0x491 its octave, +0x493 field E. Per pattern: +0x1dd5d / +0x1dd5f / +0x1dd5e, flags +0x1dd61. Scale names: 36 pointers at `0x402a1368` | `0x40050744`, `0x4005077e`, `0x4005096c`, `0x4005099c`, `0x40050564`, `0x4003aa0a..0x4003af50`, `0x4003ac0c` | READ FROM CODE (field names partly inferred) |
| Q1c | Playing pattern P = u32 `0x42c5b9a0`; its index 0..127 = u32 at P + `0x1de6a` (bank = index / 16, A..H). Playing = u32 `0x42c5b918` (1 while it plays); step now playing per track = `0x42c5b984[t]` | `0x400d86ce`, `0x400d86c0`, `0x400d8634`; `docs/design/ui/jump.md` §2 | MEASURED (1.11, emulator, `jump.md`) + READ FROM CODE |
| Q1d | Audio track t's channel = u32 at `0x42432abd + 4t` (0 = channel 1); AUTO CHANNEL `0x42432ab9`; FX CONTROL CH `0x42432afd`. A MIDI-machine track's channel is in the kit (its MIDI record) | MIDI input `0x40120f6c..0x40120fb8`; `0x40047e78` | READ FROM CODE |
| Q2 | **No, by the code:** stock sends sequencer notes out only for tracks in MIDI mode (kit +0x5cda mask). Audio-track trigs become voice records only. Played keys can go out (TRIG KEY DST) | fork `0x400d91c2`; only 3 MIDI-record producers; the note-on sender `0x40123510` is reached only from the key handler `0x40057758` | READ FROM CODE (a one-minute USB MIDI monitor test would settle it) |
| Q3 | Pattern = 16 tracks × 1,701 B, then a **note pool**: per step a u16 index at P+0x12a50+256t+2s into 6-byte entries at P+0x6a50 (+2 note, +3 velocity, +4 length, +5 micro timing; chained for chords via P+0x13a50). Trig flags u16 at P+1701t+2s. Per step: +0x280 condition, +0x300 a FILL tri-state, +0x380 probability (-1 = track default +0x490) | MIDI record builder `0x400d8cbe`, MIDI task `0x4012b420..0x4012b490`, condition test `0x401369cc`, probability `0x40136984` | READ FROM CODE (+0x100..+0x27f and +0x400..+0x47f UNKNOWN) |
| Q4 | Mute mask u32 `0x80005218`, solo `0x8000521c` (bit t). Pan / sends / VOL are sound slots 89 / 86 DEL, 87 REV, 88 CHR / 90: u16 at sound + 0x14 + 2·slot, sound = kit + 52 + 1163t. CC 94 in: 0 = unmute, 1..127 = mute. Track LEVEL (CC 95) has no sound slot: **UNKNOWN** | `0x40025a58`; `docs/research/coldfire/mute-research.md`; table `0x401f83a4`; CC 94 handler `0x40123006` | MEASURED (1.11, mute mask) + READ FROM CODE |
| Q5 | Songs in RAM at `0x423fe67d + 3,694 n` (n 0 = the work song, 1..16); chain format not read | `docs/design/system/wishes-record.md` | UNKNOWN (format) |
| PEEK | **Everything above except track LEVEL can be read today with PEEK (35)**, no flash. Every current build links the test channel. REMOTE CONTROL must be ON (status 7 otherwise) | `whitelist.c`; `cpage.py` `DEVTEST_ENTRIES` | READ FROM CODE |

## Q0: can the DN2 send only to USB?

### (a) Stock: OUTPUT TO decides, and USB-only exists

Strings at `0x40219237..0x402192b2` name PORT CONFIG's items: TURBO SPEED, OUT PORT FUNC, THRU PORT FUNC, INPUT
FROM, **OUTPUT TO**, OUTPUT CH, PARAM OUTPUT, ENCODER DEST, TRIG KEY DST, MUTE DEST, RECEIVE NOTES, RECEIVE CC/NRPN.
Their option tables (`0x401e8dfc`): OUT PORT FUNC MIDI / DIN24 / DIN48; INPUT FROM and OUTPUT TO
**DISABLED / MIDI / USB / MIDI+USB** (`0x401e8e08`); the DEST items INT / INT+EXT / EXT (`0x401e8e18`).

The settings record (the project settings, below) holds them as u32: +0xa8 OUT PORT FUNC (0..2), +0xac THRU PORT FUNC
(0..2), +0xb0 INPUT FROM (0..3), **+0xb4 OUTPUT TO (0..3)**, +0xe8 OUTPUT CH (non-zero = TRK CH). Getters / setters
`0x40048148..0x400484ca`. Both IN and OUT default to 3 (MIDI+USB) when there is no record.

Where it is used:

- **The send router**, one copy for buffers and one for single bytes: `0x40123372` and `0x401233de` read OUTPUT TO
  and send to DIN (`0x40002612` / `0x40002746`) if bit 0 is set, to USB (`0x40004688`) if bit 1 is set.
  `0x40123484(buf, len, port)` takes an explicit port: **1** = as OUTPUT TO says (`0x40123448` maps 3 → 4, 1 → 3,
  2 → 2, 0 → nothing), **2** = USB only, **3** = DIN only, **4** = both.
- The sequencer's clock, transport and program change bytes go through `0x4012343e` (8 callers in `0x400d7b8e..
  0x400da46a`, e.g. `0xFC` at `0x400d9304`, gated by the project's u32 at `0x42432b29`) and its song position
  through `0x401234fa` (port 1), so they follow OUTPUT TO.
- The CC / NRPN / note senders `0x40123510..0x401236ba` call `0x40123484` with port 1.
- **The MIDI task** (MIDI-track notes) keeps its own copy of OUTPUT TO at `0x446181f0`, refreshed from the record by
  `0x4012a4f2`, and sends through `0x4012a36c`: bit 0 → DIN, bit 1 → USB.

So **OUTPUT TO = USB** keeps all of the above off the DIN out. What still uses DIN directly (callers of
`0x40002612` that skip the router): the MIDI THRU / OUT PORT FUNC paths and a 10-byte message built at `0x4029fa15`
(`0x40121336`, probably the TURBO MIDI handshake), all in `0x4012066a..0x40121922`. They were not traced one by one.
To be safe on the DN2 side: OUTPUT TO = USB, OUT PORT FUNC = MIDI (not DIN24/48), and nothing plugged into DIN IN
(THRU).

### (b) The test channel's replies are USB only

`csrc/sampler/link.c` `smp_rx` returns at once unless the message came from source 2 or 4 (the router's USB
sources: "Anything not ours, or not from USB, is left to the router"), and every reply goes out as
`SYSEX_SEND(tx, m, 0, PORT_USB)` with `PORT_USB 2` (`link.c` lines 69-70, 3591-3595). `SYSEX_SEND` is stock
`0x401236D2`, which sends in chunks of up to 0x90 bytes through `0x40123484(chunk, len, 2)`. Port 2 takes only the
USB branch: lock `0x40004668`, send `0x40004734`, unlock `0x40004678`. The DIN sender is never called and OUTPUT TO
is not read. **Nothing is echoed to DIN** (READ FROM CODE).

### (c) What a new message needs to stay USB only

- Call `SYSEX_SEND(buf, len, 0, 2)` the way `smp_rx` does. Port 2 does not depend on OUTPUT TO, so it works even with
  OUTPUT TO = DISABLED.
- Send it from a task (the MIDI input task as now, or the UI task). The protocol already promises "never from the
  audio interrupt": the USB send takes a lock and can wait.
- **Stall risk, for unasked messages:** `0x40004734` drops the message if USB is not configured (`0x4058f220` != 1
  or `0xfc0b01c4` == 0). When USB is up, it **spins while its ring is too full** (`0x400047a2..0x400047b0`, the
  pointer `0x4058f224` against `0xffb`). A host that stops reading could therefore stop the sending task. Unmeasured;
  measure it before adding any message the unit sends unasked. A request/reply design (the host polls) avoids the
  question, as today.
- An unasked message would change the channel's rule ("the unit never sends unasked", `remote-ui-protocol.md`). It
  needs a protocol version and a BUILDINFO capability bit.

## Q1: what note mode needs

### (a) Selected track

`0x40046bfe(settings)` returns u32 +8 of the record that the object at App+0x30 returns (vtable +0x28). The MIDI input
handler reads the same field directly at `0x40120f5c` (`move.l 0x42432a69,%d0`). The record is the project settings,
738 bytes at `0x42432a61` (`docs/design/system/wishes-record.md`): **active track = u32 at `0x42432a69`, value 0..15, low byte at
`0x42432a6c`**. That byte is the `UI_TRACK` that the shipped scope, waverider page and modulation code read
(`csrc/scope/scope.c:83`). The record is in BSS, so its address is fixed. The older worry that it was a heap field
(`docs/design/system/os112-port.md` §2b) is answered by the stock code reading it at a fixed address. READ FROM CODE.

### (b) Scale, root, octave: per pattern, per track

"COPY KB SETUP FROM TRACK %d" / "PASTE KB SETUP TO TRACK %d" (`0x402131df`, `0x4021323f`) already say that it is per
track. The KEYBOARD SETUP page (`0x40023180..0x40023380`) draws three columns, `(E)` at x 16, `(F)` **ROOT** at x 48,
`(G)` **SCALE** at x 80. Each column has a TRACK / PTN label picked by one bit of the pattern settings' byte +0x21
(`0x4003aa9e` bit 0 for E, `0x4003ab54` bit 1 for ROOT, `0x4003ac0c` bit 2 for SCALE). The values are in the
**pattern** (each pattern model `App + 0x4414 + 0x954 n` sits on the pattern's RAM block, `0x4003a2f2`):

| field | per track (P + 1701 t + …) | per pattern (P + …) | code |
|---|---|---|---|
| SCALE | +0x492 (1170), s8; getter clamps 0..34, -1 = none | +0x1dd5d | `0x40050744` / `0x4005077e`; `0x4003aa0a` / `0x4003aa44` |
| ROOT | +0x494 (1172), a MIDI note, 60 when unset, set ≤ 115; **+0x491 (1169) = its octave** (note / 12, 5 when unset) | +0x1dd5f (stored mod 12) | `0x4005096c` / `0x4005099c`, `0x40050564`; `0x4003af20` / `0x4003af50` |
| field E | +0x493 (1171) | +0x1dd5e | `0x4005065c`; `0x4003aed8` |
| TRACK / PTN | | +0x1dd61 bits 0 (E), 1 (ROOT), 2 (SCALE): 1 = per track | `0x4003aa9e`, `0x4003ab54`, `0x4003ac0c` |

**Scale list:** 36 name pointers at `0x402a1368` (Chromatic, Ionian (Maj), Dorian, Phrygian, Lydian, Mixolydian,
Aeolian (Min), Locrian, Pentaton. Min, Pentaton. Maj, Melodic Minor, Harmonic Min, Whole Tone, Blues, Combo Minor,
Persian, Iwato, In-Sen, Hirajoshi, Pelog, Phrygian Dom, Whole-Half Dim, Half-Whole Dim, Spanish, Major Locrian, Super
Locrian, Dorian B2, Lydian Aug, Lydian Dom, Dbl Harm Maj, Lydian #2 #6, Ultraphrygian, Hungarian Min, Oriental,
Ionian #2 #5, Locr. bb3 bb7), then 4-letter short names. The getter clamps the stored value to 0..34 but the list
has 36 names, so **how the index maps to the list (an offset of one, or the last one unused) is UNKNOWN**. The
interval tables were not found. Settle both in the emulator: set each scale on the page and diff P+1701t+0x492.
Field E's name is not established (FOLDED / chord memory are candidates). The keyboard's +/- OCTAVE probably
changes +0x491 (unmeasured).

### (c) Current pattern and play state

- **P = u32 `0x42c5b9a0`**, the playing pattern. It points into the live array `0x4121998c + 122,478 n`, n 0..127
  (`docs/design/system/wishes-record.md`; written by the switch `0x400d93b0`, `0x400d93f6`).
- **Index** = u32 at P + `0x1de6a`, the last 4 bytes of the 122,478-byte block (`0x400d86ce`). Bank = index / 16
  (A..H), pattern = index % 16 + 1. Or compute (P - `0x4121998c`) / 122,478.
- **Playing:** u32 `0x42c5b918`, 1 while it plays (`csrc/jump/jump.c:51`; `docs/design/ui/jump.md` §2, emulator 1.11). The
  stop path writes 2 there (`0x400d92c2`). `0x400d86c0` treats `[0x42c5b994] | [0x42c5b918]` as "running".
- **Step now playing:** byte `0x42c5b984[t]` per track, u16 `0x42c5b920` the master (`0x400d8634`).
- **Playing kit:** u32 `0x42c5b9ac` (kit `0x4210d08c + 23,921 n`; the kit 128, `0x423f890c`, when the project's
  `0x42432b75` bit 0 is set, `0x400d93d6`). The ISR's copy is `0x800052a0`.
- Tempo: u16 `0x80005e60 + 216`, BPM × 120 (`csrc/slides/slide.c:45`).

### (d) Track MIDI channels

The MIDI input handler compares the incoming low nibble with u32 `0x42432ab9` (AUTO CHANNEL, project settings +0x58,
`0x40120f6c`), u32 `0x42432afd` (FX CONTROL CH, +0x9c, `0x40120f78`) and the 16 u32 at **`0x42432abd + 4t`** (TRACK t
CHANNEL, +0x5c, `0x40120fb0`). So 0 = channel 1. The value meaning OFF is not read. `0x40047e78` is the getter (index
16 = FX, otherwise AUTO). A track in MIDI mode sends on its MIDI machine's own channel: the MIDI task's copy
`0x446173f4 + 0xca t + 0x86` (`0x4012a3b2`), from the kit's per-track MIDI record (kit + 0x49b2 + 0x132 t,
`0x4012a556`).

## Q2: does stock send sequencer notes over USB?

**Only for tracks in MIDI mode, by the code.** The sequencer's per-track loop (`0x400d907a`) forks on the kit's u16
mask at +0x5cda (`0x400d91c2`): bit clear → `0x400d87b8` builds a voice record; bit set → `0x400d8cbe` builds a MIDI
record. That is the MIDI track. The whole firmware has three places that allocate a MIDI-task record
(`0x4012a6e8`): the ISR's pattern-switch message (`0x40026234`), its type-5 message (`0x40026314`) and the MIDI-track
builder (`0x400d8f8c`). The ISR forwards only record types 2, 3 and 5 to the MIDI task (`0x40026190`, `0x40026296`,
`0x4002630e`). The one direct note-on sender `0x40123510` is called only from the keyboard / trig-key handler
(`0x40057758`), which picks AUTO or track channel by OUTPUT CH (`0x4012332c`).

So an audio track's pattern does not reach MIDI out. A pressed key does, when TRIG KEY DST includes EXT. The earlier
hardware note (`docs/plans/ideas-backlog.md`, 2026-09-17, DNX on USB MIDI out) measured a MIDI track only. **To confirm on
the unit:** a USB MIDI monitor, an audio-track pattern playing, OUTPUT TO = USB. Silence confirms this. For Jank this
means a Launchpad note view that follows the sequencer must read the pattern (Q3), not listen to MIDI out.

## Q3: step data

### The RAM pattern (122,478 bytes, `0x1de6e`)

From the pattern model's attach routine `0x4003a2f2` (track objects at P + 1701 t, the pool at P + 0x6a50, locks at
P + 0x17e50, settings at P + 0x1dd40) and the readers named:

| offset | size | what | evidence |
|---|---|---|---|
| `0x00000` | 16 × 1,701 | tracks | stride `0x6a5` everywhere; `docs/design/modulation/slides.md` (MEASURED by the slides gate) |
| `0x06a50` | 8,192 × 6 | note entries | `0x400d9040`, MIDI task `0x4012afa4..0x4012b47a` |
| `0x12a50` | 16 × 128 × s16 | per step: first note entry, -1 none | `0x400d8eda` |
| `0x13a50` | 8,192 × s16 | next entry of the same step (chords), -1 end | `0x400d8f0c` |
| `0x17a50` | 1,024 | not read | |
| `0x17e50` | 80 × 258 | lock records `{id, track, u16 value[128]}` | `docs/research/others/overtone-map.md` §1a, `slide.c` |
| `0x1cef0` | 16 × 101 | lock index per track | overtone-map (+20640 from the locks) |
| `0x1d540` | 16 × 128 | locks per step | `0x400d8fb2` (+22256) |
| `0x1dd40` | ≈ 0x12a | settings: +0x14 length (s16), +0x19 mode (0 per pattern), +0x1a speed, +0x1b ?, +0x1d..+0x21 keyboard (Q1b) | `slide.c` `PAT_LEN` / `PAT_MODE`, `0x400d8cca..0x400d8d08` |
| `0x1de6a` | u32 | the pattern's own index | `0x400d86ce` |

### A track (1,701 bytes)

| offset | what | evidence |
|---|---|---|
| +0x000 + 2s | u16 trig flags, big-endian. Bit 0 = trig (note `0x0381`, lock trig `0x7801`, DNX); bit 2 is tested before a note is made; bits 7..10 take the track's defaults at +0x482 unless bits 11..14 are set (the other bits not named) | `0x400d8d40..0x400d8ea4`; `docs/design/modulation/slides.md` |
| +0x280 + s | s8 trig condition (a switch on 0..15+) | `0x401369cc` (arg 2) |
| +0x300 + s | s8 tri-state tested against the FILL flag `0x4463fcb9` and a per-track flag `0x4463fca9[t]` | `0x401369e8..0x40136a24` |
| +0x380 + s | s8 probability: 0..99 = that many percent, ≥ 100 always, -1 = the track's +0x490 | `0x400d8d8a..0x400d8dd2`, `0x40136984` |
| +0x100..+0x27f, +0x400..+0x47f | per-step arrays not read (retrig LEN / RATE / VFAD and others are candidates) | UNKNOWN |
| +0x480 / +0x481 / +0x485 | default velocity / length / note (a trig with no note entry plays these) | `0x400d901c..0x400d902e`, `0x4012b472`, `0x4012b484` |
| +0x482 | u16 default trig bits (FLT.T, LFO.T ...) | `0x400d8e26` |
| +0x48c | s16 track length (per-track mode) | `slide.c` `PAT_TLEN` |
| +0x48e | s8, compared with the pattern's +0x1b | `0x400d8ea8` |
| +0x48f | s8 track speed (per-track mode) | `0x400d8cfc` |
| +0x490 | track default probability | `0x400d8dcc` |
| +0x491..+0x494 | keyboard (Q1b) | |
| +0x498, +0x5a4 | flags read by the builder (not named) | `0x400d8d36`, `0x400d8d14` |
| +0x4a4 + 2s | s16 per step, read in one mode of the builder | `0x400d8d54` |

### A note entry (6 bytes, at P + 0x6a50 + 6·idx)

| byte | what | evidence |
|---|---|---|
| +0, +1 | not read | |
| +2 | s8 note (the MIDI task adds the track's transpose `0x446173c4[0x39e + t]` and, by a mask, `0x44618238`) | `0x4012b454` |
| +3 | s8 velocity, < 0 = the track's +0x480 | `0x4012b47a` |
| +4 | s8 length, < 0 = the track's +0x481 | `0x4012b46c` |
| +5 | s8 micro timing: scaled by ticks a step × 25 at `0x400d8f2e`; notes with equal +5 in a chain are sent together | `0x400d8efa`, `0x4012b430..0x4012b44a` |

To read step s of track t: `idx = s16 at P + 0x12a50 + 256 t + 2 s`. If idx ≥ 0, the entry is at `P + 0x6a50 + 6 idx`
and the next note of the chord is `s16 at P + 0x13a50 + 2 idx`. If idx is -1, the trig has no note of its own: it
plays the track defaults. This is read from the MIDI-track path. The voice path (`0x400d87b8`) uses the same
indices (`0x400d8a46`, `0x400d8a76`), so it is believed to apply to audio tracks too.

**Confirming it** (emulator, no unit): with a known pattern loaded (a 1.12 snapshot), place a trig with
NOTE / VEL / LEN / uTIME / COND / PROB set to distinct values through `guirun --input`, then diff P. Each value's byte
should land where the tables say. Also do a two-note chord and one retrig, for the unread arrays.

## Q4: mixer

| what | where | evidence | confidence |
|---|---|---|---|
| mute | u32 `0x80005218`, bit t (also project settings +0x24, `0x42432a85`) | `0x40025a58` copies +0x24 / +0x28 there; `docs/research/coldfire/mute-research.md` (MUTE + TRIG 1 sets bit 0) | MEASURED (1.11) + READ FROM CODE (1.12 same code and address) |
| solo | u32 `0x8000521c` (+0x28, `0x42432a89`) | same | READ FROM CODE |
| pattern mute | u16 `0x4058f888` | `0x4002581c`, `0x400261c4` (1.11 `0x4058e888`) | READ FROM CODE |
| delay / reverb / chorus send | sound slots **86 / 87 / 88** (CC 30 / 31 / 29) | parameter table `0x401f83a4`, records 68, 69, 67 | READ FROM CODE |
| pan | slot **89** (CC 89; Balance shares it) | records 70, 71 | READ FROM CODE |
| amp VOL | slot **90** (CC 90) | record 72 | READ FROM CODE |
| track LEVEL | parameter id 10, CC 95, **no sound slot**: kept elsewhere | record 10 | UNKNOWN |

A slot's value is a u16 at **sound + 0x14 + 2·slot**, sound = **kit + 52 + 1163 t**, kit = `[0x42c5b9ac]`. So DEL is
at S+0xc0, REV S+0xc2, CHR S+0xc4, PAN S+0xc6, VOL S+0xc8, and the machine type at S+0xde. (Layout: `csrc/sampler/
hooks.S` `smp_quant_hook`, `csrc/waverider/page.c:84`. The high byte is the 0..127 value: the MIDI task clamps to
`0x7f00`, and a bipolar default is `0x4000`.) The parameter table's +0x18 word is `0x00 CC LSB-or-ffff`
(e.g. `0x005effff` = CC 94).

**Mute CC 94, in:** `0x40123006` → `0x40049746(settings, track, value != 0, 0)`: **0 unmutes, any 1..127 mutes**
(READ FROM CODE, unmeasured). CC 93 (solo) and 110 (pattern mute) are in the table but are not cases of that handler.
They take another path, not read.

**Track LEVEL:** find it in the emulator. Turn LEVEL on one track, diff the kit and the project settings.

## Q5: songs

Songs are at `0x423fe67d + 3,694 n`, 17 of them (0 = the work song), stored 3,072 B (`docs/design/system/wishes-record.md`). The
chain and row format was not read.

## Reading it today with PEEK (no flash)

PEEK (35) reads 1..128 bytes inside `0x40000000..0x48000000`, `0x80000000..0x80010000` (`csrc/devtest/whitelist.c`).
Every current build links the test channel (`src/dnfw/waverider/cpage.py`: devtest sources and `DEVTEST_ENTRIES` in
`LINK_ENTRIES`). Check BUILDINFO capability bit 3. PEEK answers only while SETTINGS > SYSTEM > USB CONFIG > REMOTE
CONTROL is ON (default ON; a factory reset turns it OFF; status 7 otherwise). It needs no ARM. All addresses below are
in the whitelist:

| what | PEEK address, length | decode |
|---|---|---|
| project settings, part 1 | `0x42432a61`, 128 | +8 active track (u32), +0x24 mute, +0x28 solo, +0x58 AUTO CH, +0x5c.. track channels 0..8 |
| project settings, part 2 | `0x42432ae1`, 108 | to +0xec: track channels 9..15, +0x9c FX CH, +0xa8..+0xb4 ports, OUTPUT TO at +0xb4, +0xe8 OUTPUT CH |
| mute / solo as the engine sees them | `0x80005218`, 8 | u32 mute, u32 solo |
| sequencer | `0x42c5b918`, 128 | +0 playing, +8 master step (u16 at `0x42c5b920`), +0x6c per-track steps (`0x42c5b984`, 16 B) |
| playing pattern / kit | `0x42c5b9a0`, 16 | P at +0, kit at +0xc |
| pattern index | P + `0x1de6a`, 4 | 0..127 |
| track t's trig flags | P + 1701 t, 128 and P + 1701 t + 128, 128 | u16 per step |
| track t's settings and keyboard | P + 1701 t + `0x480`, 32 | defaults, length, speed, prob, +0x11..+0x14 keyboard |
| pattern settings | P + `0x1dd40`, 48 | length, mode, speed, keyboard, TRACK / PTN bits |
| track t's step → note index | P + `0x12a50` + 256 t, 128 (×2 for 128 steps) | s16 per step |
| a note entry | P + `0x6a50` + 6 idx, 6 | note, vel, len, micro at +2..+5 |
| track t's condition / probability | P + 1701 t + `0x280` / `0x380`, 128 each | s8 per step |
| track t's sends, pan, VOL | K + 52 + 1163 t + `0xc0`, 10 (K = kit) | u16 DEL, REV, CHR, PAN, VOL; high byte = value |
| scale names | `0x402a1368`, 128 (+16) | 36 pointers to C strings (then peek each) |

A full poll of one track's state is about ten PEEKs. All reads are of memory that the sequencer and the UI change
while the host reads, so a value can be one tick old, or mixed across a change. The playing pointer P changes at a
pattern switch, so a client should re-read P before each batch. Writing (selecting a track, muting, changing a
step) is not possible through the test channel: PEEK only reads. KEY (42) can press the panel's own keys when ARMed.

## What is open

1. Q2 on the unit (a USB MIDI monitor, one minute).
2. The scale index ↔ name mapping and the interval tables; field E's name.
3. Track LEVEL's location; CC 93 / 110 handling.
4. The unread per-step arrays (+0x100..+0x27f, +0x400..+0x47f) and the note entry's bytes 0..1.
5. Whether `0x40004734` stalls when the host stops reading (before any unasked message).
6. Every address here is from the disassembly; an emulator run on a 1.12 snapshot (TRK + TRIG n, a pattern switch,
   a step edit, a mute) would move them from READ FROM CODE to MEASURED.
