# The DN2 follows the host (stage 3, 2026-12-18)

**State: measured on the DN2 on 2026-12-18 (Wishes 1.1.1) and on by default.** The message format was read from stock 1.12's
code; wishes ran such messages through the real routines in its emulator (stock 1.12 and Wishes 1.1.1 alike) first.

## Measured on the DN2 (2026-12-18)

One dry FM note on every quarter of track 5, against the host's grid, latency compensated, estimated round trip:

| what | hits | offset | spread |
|---|---|---|---|
| 12 minutes at 120 BPM, no host (`sync_check`) | 1,440 of 1,440 | -0.087 ms | -0.29 .. +0.38 ms around it, no drift |
| 3 minutes at 97.3 BPM, the same | 292 of 292 | -0.091 ms | 0.197 ms rms, no drift |
| Live 12, 44.1 kHz, recorded in Live, 4-bar loop, 140 BPM | 216 of 216 | -0.12 ms | -0.41 .. +0.20 ms, 12 jumps |
| Live 12, loop with tempo changes 120 / 108.88 / 97.3 | 115 of 115 | -0.012 ms | -0.35 .. +0.31 ms |
| Live 12, 1-bar loop, 143.7 BPM, final build (`sync_watch`) | 439 | +0.135 ms | -0.21 .. +0.48 ms, 107 jumps |

The DN2 starts notes in steps of 32 frames (0.67 ms): nothing from outside can make the spread smaller.

## Switch

`$DN2_SYNC`, or the file `~/Library/Application Support/Wishes/sync` (read when dn2d starts, and by the plugin for new songs):

| text | dn2d sends |
|---|---|
| none, or `song` | tempo, phase, start, stop; the round trip is estimated |
| `pulse` | the same, and one full-scale pulse per stream that measures the round trip (never tried on a DN2) |
| anything else (`off`) | nothing: the private bytes stay zero |

The plugin's own parameters: "Follow the host" and "Shift" (-20..20 ms).

## How it works

1. `dn2plug/src/clock.rs`: for every block the plugin says which frame of the DN2's audio the host plays at which place of the
   song (`Segment`). No clock of the computer is involved, so nothing can drift. A start or a jump (a loop) is a new run.
2. `dn2d/src/hostsync.rs`: the segments go to dn2d through shared memory, dn2d's report comes back.
3. `dn2d/src/follow.rs`: turns them into the DN2's messages, in the private bytes of the audio blocks to the DN2. The message
   format is described there.

- The plugin reports 1,728 frames (36 ms) more latency while it follows. Every start, stop and tempo change is known that much
  earlier than it is heard, so the first beat is on time too.
- A pattern always starts from its beginning, on a bar line. A song started between two bars starts the DN2 on the next one.
- A loop starts the pattern again on its bar. The DN2 takes a start only after another state, so one "follow" goes before it.
- Round trip: measured with the pulse, else estimated (764 frames). On the DN2 the estimate was
  good: the six streams of 2026-12-18 were within 0.33 ms of each other.
- `SOUND_AFTER` (140 frames, 2.9 ms) is the time from the sequencer's step to its sound, measured on those six streams.
- `HOLD_BACK`: see the next section.

## The restart that ran 1/24 quarter early

Seen in Live: after about 1 loop jump in 50 the first note was in time and everything after it 20.7 ms early at 120 BPM
(17.8 ms at 140), until the next start. No USB block was lost. That is 1/24 quarter, one step of the DN2's main clock.

Cause, read from stock 1.12 and fitting every number: the start (`0x400d7e88`) clears the clock's counters. The old pattern's
tick falls on the same bar; if the tick routine (`0x400d99de`) is at work then, it goes on with the cleared counters and counts
for the new pattern. So dn2d holds the old clock back by 24 frames with one more phase message just before a restart.

| | wrong restarts |
|---|---|
| without, 197.3 BPM | 7 of 296 |
| held back 24 or 60 frames | 0 of 888 |
| from a standstill | 0 of 396 (nothing is done there) |

wishes has the numbers, for a fix in Wishes itself.

## Starting in the middle of the song (the User, 2026-12-18: follow the host's real playhead; NOT built)

While it plays, the DN2 is held to the host's playhead. But a start always begins the pattern at step 1: play from bar 3 and a
4-bar pattern is at its own bar 1. Read from stock 1.12 (not run):

- A start (`0x400d7e88`, `0x400d806a`) begins at a stored place: `0x42c5ba70` / `0x42c5ba72` for the pattern, one place per track
  from `0x42c5ba73` and `0x42c5ba83`. Stop sets them to 0, pause to where it was. Nothing from outside sets them: not MIDI song
  position, not the sync messages.
- `0x400d907a(-1)` works out every track's place from one number, `0x42c5b9cc` (24 a quarter note), by each track's own length
  and scale. Pause uses it.
- A big phase step is no way in: at most one tick (1/96 of a quarter) is played per 32 frames and the rest is dropped
  (`0x400dac56`). Corrections below one tick (250 frames at 120 BPM) are kept in full.
- Bytes 4..7 of a sync message go to `0x400dac94`, which is empty in stock. MIDI start calls it with 0, so it was probably meant
  for a song position.

Proposed to wishes: Wishes fills that handler. wishes studied it in the emulator: it can be built, small; the User decides. Our
side would then send the place while the DN2 is stopped and the start in a later message; at a jump, stop and place together,
then the start. Until then bytes 4..7 stay ff.

## Safety

- Audio starts at byte 32 of a block to the DN2. Every transfer is checked before it is sent (`out_is_silent`); one with any
  byte set there is replaced by silence and counted as an error.
- The pulse is full scale on all channels of the USB audio. dn2d mutes everything from the question to the end of the pulse
  (at most 0.4 s if none comes), and any frame with all channels at full scale after that. wishes found no way from the pulse
  to the DN2's own outputs (read in stock 1.12 and Wishes 1.1.1, not run).
- Header byte 0 is always 07 (80 and more makes stock 1.12 write outside its buffer) and byte 1 a frame of the block or ff;
  checked in the same place.
- In states 2 and 3 the DN2's own PLAY and STOP do nothing. So when the host stops, dn2d sends 2 once and then 1, and when the
  plugin or the stream ends 2 and then 0 (the stream goes on for 60 ms for that). While the host plays, the DN2 can only be
  stopped from the host, or by pulling its USB cable.
- A killed dn2d: the DN2 gives up after 67 ms without a message and plays on by itself. The next stream begins with 100 ms
  without messages and one state 0.
- After a stall of more than about 50 ms the DN2 keeps only the tempo until the host starts or jumps again: a new "start" would
  begin its pattern in the middle of the song.
- **The host's tempo is written into the DN2's open project** (in memory; a SAVE on the DN2 keeps it), as with Elektron's
  plugin. The User: keep Live's tempo when the plugin goes. On the DN2 it stays until STOP is pressed there; then the project's own
  tempo is back (seen at 130 and 143.7 BPM).

## Checks

- `cargo test -p dn2d --lib follow`: ten minutes at 127.3 BPM, every quarter note within 1.5 frames; loops, late starts, tempo
  changes, a host that goes away.
- `cargo test --test e2e` in crates/dn2plug: a host playing through the plugin in real time, 48 and 44.1 kHz: usually
  1-2 samples off; on an overloaded Mac (load 50-170) single beats moved by 4, once by 24 samples (0.5 ms).
- `cargo run --release --example sync_check` in crates/dn2plug: the same measure on a real DN2 (offset, jitter, drift). It needs
  a short dry hit on every quarter note. `--loop` and `--gap` count wrong restarts and starts (pick an odd tempo: at 200 BPM
  every restart falls on the same point of the DN2's 32-frame step). The tail of the note before can hide the exact beginning of
  a hit by up to half a wave: use 120 BPM or slower for the offset. `dn2d --fake-clicks` is a fake DN2 for it.
- `cargo run --release --example sync_watch`: the same from outside, while a real host plays through the plugin. It changes nothing.

## Open

- A host that jumps inside a block of more than about 1,000 samples: the DN2 starts again one bar later.
- On the DN2: the pulse; a start at the song's own place (above).
