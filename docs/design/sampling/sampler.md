# The Digitakt II's sample machines on the DN2 (v0.13 - v0.16)

The Digitone II and the Digitakt II are the same board and one codebase; what makes a
Digitakt a sampler is its sample machines, a sample pool in the DSP's memory, and the
ColdFire's sample manager (`docs/design/sampling/dt2-port-map.md`). This is the first part of putting
them beside the DN2's own machines: the machines themselves, on the DSP, playing from a
pool in the DSP's DDR.

## What v0.13 has

MACHINE SEL gains a section after PERC, RESONATOR and CZ:

| type | machine | in v0.13 |
|---|---|---|
| 8 | **ONESHOT** | plays |
| 9 | **WERP** | plays |
| 10 | **STRETCH** | plays |
| 11 | **REPITCH** | plays |
| 12 | **GRID** | plays |

The pool holds **four test sounds** until you send your own, made by
`dnfw.sampler.live.test_samples` (no one's recordings): 1 KICK, 2 SNARE, 3 HAT, 4 BEAT
(sixteen steps of the three, for GRID). **your own samples**, sent over USB with
`tools/dn2samples.py` (below).

## The pages

One page each, laid out as the Digitakt II's SRC page (the owner's photographs of
the DT2 and its manual): A TUNE, B PLAY, C an empty dotted box (CFAD on ONESHOT), D SAMP
on top, and the machine's own four below.

| machine | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| ONESHOT | TUNE | PLAY | CFAD | SAMP | STRT | LEN | LOOP | LEV |
| WERP | TUNE | PLAY | - | SAMP | SEG | MODE | BARS | LEV |
| STRETCH | TUNE | PLAY | ALGO | SAMP | STRT | LEN | BARS | LEV |
| REPITCH | - | PLAY | - | SAMP | STRT | LEN | BARS | LEV |
| GRID | TUNE | PLAY | OCT | SAMP | SLCE | LEN | GRID | LEV |

The widgets are drawn in the DT2's shapes (`csrc/sampler/smp_page.c`; its widget classes
are not in the DN2, so these are our own): TUNE a bipolar box, PLAY and MODE the play
icon (|->|, |<-|, a loop with F or R), SAMP a box with an inverted bank letter and the
slot, STRT and LEN knobs, LEV a fader, SEG a ring and 1/n, BARS four blocks and the
value, an unused place a dotted box. **ONESHOT and GRID** show the sample's waveform
across the middle instead of the bottom row's widgets: the start and end as solid
markers, LOOP dotted in the loop modes, GRID's slices ticked and the slice played marked;
the bottom row's labels under it and LEV as a pill, as on the DT2.

- **TUNE** ±60 semitones around the note (C4 plays the sample at its own pitch).
- **PLAY** REV, REV LOOP, FWD LOOP, FWD (the DT2's order; FWD is the default).
  FWD LOOP loops between LOOP and the end; REV LOOP starts at the end, plays back to
  LOOP, and loops between them (DT2 manual, Appendix A).
- **SAMP** 0 is OFF (no sound, as on the DT2); 1..4 the pool's sounds; a slot the pool
  does not hold is silent.
- **STRT / LEN** where the sound starts and how much of it plays; **LOOP** the loop point.
- **GRID** 4, 8, 16, 32 or 64 equal slices; **SLCE** which one; **LEN** how many
  consecutive slices.
- **LEV** the sample's level (100 = as recorded).
- **BARS** (WERP, STRETCH, REPITCH) how long the sample (STRT..LEN) lasts: 1/8, 1/4, 1/2,
  1, 2, 4, 8 or 16 bars at the tempo. The tempo is the DN2's own, which its frame already
  carries to the DSP (BPM x 120 at frame offset 216).
- **REPITCH** plays the region faster or slower so that it lasts BARS (the note still
  transposes it). **STRETCH** keeps the pitch (TUNE and the note set it): two grains of
  43 ms, half a grain apart, cross-faded with triangle windows, each reading from where
  the region's source position was when it began, while that position moves so the
  region lasts BARS. **WERP** cuts the whole sample into **SEG** equal segments (128 down
  to 1) and starts segment k at k/SEG of BARS, each played at its own pitch in **MODE**
  (REV, REV LOOP, FWD LOOP, FWD) until the next starts; PLAY sets the order (REV plays the
  segments last to first) and whether the whole loops.
- **ALGO** (STRETCH, 2026-12-25): SMOOTH (the default), BEATS for drums, PADS for held sounds; `stretch-capicola.md`, section 13.
- These are our own readings of the DT2 manual (Appendix A); the DT2's own stretching
  algorithms are not public, so the sound is close in kind, not identical.
- **CFAD** (ONESHOT, v0.14) crossfades the loop: in FWD LOOP, over the last X frames
  before the end (X = CFAD/127 of the shorter of the loop and what lies before LOOP)
  the sound fades into the audio just before LOOP, so the jump from the end back to
  LOOP lands where the sound already is: no click, however the loop is cut. 0 is off;
  drawn as a knob.

The page shows the machine and the sound in the middle, and the sample as a bar: the
part that plays solid, LOOP's point marked in the loop modes, GRID's slices ticked.

## v0.15: the DT2's two SRC pages, one detent a choice, live loops

- **Page 1** (SYN) is the widgets and their labels for every machine, as the DT2's SRC
  page 1; **page 2** (SYN again) is the same controls with the sample's waveform across
  the middle (the start, end, loop or slices marked; WERP its segments), as the DT2's
  page 2. The box at the left reads **SMP**. The widgets are redrawn after the DT2's: TUNE
  a box with its value in the middle, the knobs whole rings, the empty place a dotted
  square, the segment icon, BARS as one, two or four blocks (four from 8 up).
- **ONESHOT's C is the DT2's empty box.** CFAD (v0.14) is not a DT2 ONESHOT control, so it
  is off the page and off in the DSP (`dnfw.sampler.program.CFAD_ON`).
- **One detent a choice.** PLAY, WERP's MODE, BARS, SEG, GRID's GRID, SLCE and LEN, and
  the recorder's SRC sit on records of 0..127 or so; the stock parameter setter
  (`0x40037b74`) now asks `smp_quant` (`csrc/sampler/fmt.c`) before it writes, and a turn of
  up to 8 raw steps moves to the next choice (`dnfw.sampler.machines.QUANT`; each value it
  sets is inside the choice the DSP reads, `test_sampler` checks every one). Only for a
  sound whose machine is one of ours, only those slots. ARM, R.STRT, CHAN and DEST are on
  2-, 3- and 4-step records and step natively.
- **The value text** the header shows as a control moves is ours: REV / REV LOOP / FWD
  LOOP / FWD, 1/4, 1/16, G16, a sample's name for SAMP (KICK, your WAV's name, REC 1..4),
  IN / MAIN / TRK3, MONO L, OFF / ON, MAX. The records' formatters (record + 0x34) are
  swapped while a sample machine's track is active, as `wr_names` swaps their names.
- **Loops follow the controls while they sound.** ONESHOT, STRETCH and REPITCH re-read
  STRT, LEN, LOOP and PLAY every block (`dnfw.sampler.program.live`), so a held loop moves
  its end and loop point as LEN and LOOP turn and turns round when PLAY does. GRID takes
  its slice, and WERP its segments, at the note. How long a note (and a loop) sounds is
  the track's AMP envelope, as on the DT2 (its manual: "constrained by the AMP page
  envelope parameters HLD and DEC").

## MON (v0.59)

The RECORDER's knob C (niko_24956: "a monitor switch to choose if input src can be heard or not
while recording"; the DT2's MON, which is only for SRC IN too). With MON ON and SRC IN, the input
is heard through the main out while the recorder is armed or recording, at unity, as it is
recorded (EXT MIX's own input level unchanged and still adding its share). MAIN and the tracks
are heard anyway, so MON leaves them alone. Not saved; OFF at power-on. FLEX REC has its own page
and never sets it.

How: `rec_mon` (rec.c) rides on every recorder command as bit 30 of the channel word
(`SM.MON_BIT`); the DSP keeps it at `SM.REC_MON` (REC_GAIN's gap) from the recorder's own
commands only (v0.39's rule); `pvmix`, at the master mix call, after the MAIN tap, adds
`IN_BUF` (32 floats L, then R) to `MIX_BUF` when REC_MON, rsrc 0 and rst 1 or 2.
Checked by `test_mon`, the SHARC runner's `pvmix` (seven MON cases), the `recorder` step (C on
and off, the bit in the next command) and `rectext` (the label inside its corner in every state).

## Page 3: the RECORDER (v0.15..v0.21; v0.22 below)

The third SYN page of every sample machine, laid out as the DT2's RECORDER (its manual
13.1, the owner's photograph) under the DN2's header:

| place | control | |
|---|---|---|
| A | **SRC** | IN, MAIN, TRK1..TRK16, with the channel under it |
| B | **CHAN** | MONO L+R, MONO L, MONO R (the DN2's tracks are mono: no STEREO) |
| C | **RECORD NOW** / **MON** | the dotted box: **YES** records at once; YES again stops. v0.59: the knob is MON (OFF / ON), "MON" in the box's top right when on |
| D | **THRES** | 0..120, ticked on the meter |
| E | **DEST** | SAMP 124..127 (the DT2 has MON here; the DN2 monitors its inputs itself) |
| F | **R.LEN** | MAX (21.8 s, the slot) or 1..127 sixteenth steps at the tempo |
| G | **R.STRT** | THRES: ARM waits for the threshold; PLAY: for the first note any track plays |
| H | **ARM** | turn it to arm; turn it again (armed or recording) to stop |

Across the top, the source's **input meter**; in the box, ARMED / ON THRES, or REC and
the seconds, or RECORD AGAIN when a recording is done.

**Nothing about the recorder is saved with a sound.** Its settings sit on the page's
records, but the DSP acts only on a **command**, and commands are sent only while the
page is on the screen: YES, a turn of ARM, and SRC or CHAN as they change (for the
meter). ARM's switch shows what the DSP is doing, not the record's value.

How:

- **Commands** (`csrc/sampler/rec.c`, `link.c`'s `smp_command`): six words -- a sequence
  number, the command (ARM, NOW, STOP, MONITOR, ARM_PLAY), source, channel, threshold,
  DEST << 24 | frames -- sent through the sample link into the pool's **command block**
  (`dnfw.sampler.machines.CMD_OFFSET`, 0xF00) ahead of the pool's walk, 16 frames running.
  The walk steps around the block. The DSP (`dnfw.sampler.program.recorder`) acts once on
  each new sequence number.
- **Status**: every block the DSP writes 16 halves into the **SPI reply's tail** (bytes
  0xa9c..0xabb, which stock never writes and nothing the DN2 runs reads), in both reply
  pages: STATUS_MAGIC | state, the last command's sequence, frames / 32, the peak, the
  link's packet count, and a check. The ColdFire reads them from its copy of the reply
  (`0x80005E40`) in the UI loop (`smp_status`), and draws the meter and the state from
  them; a status that does not check out is ignored.
- **YES** on the page: the parameter page view's key handler (its vtable slot
  `0x401d49a8`) points to `smp_key`, which takes YES while the RECORDER is on the screen
  and hands every other key, and every other page, to stock's `0x40016480`.
- **Sources**: IN is the engine's input block (`0x268538`); MAIN the last block's mix
  (`0x268438`); **TRKn** the buffer stock fills for Overbridge's per-track stream
  (`0x259f68` + 0x100 k: the track's block, panned, the last block's, written after the
  machine dispatch by `0x1c244d`), k the track's slot from its routing half (`0x257898` +
  2t, the ColdFire's slot map), scaled back by 0x1c244d's gain (11.627).
  (`docs/research/sharc/link-research.md` has the reading.)
  v0.37 moved MAIN to a copy pvmix takes at the master-mix call (`MAIN_TAP`, L2
  `0x200a9000`), on the reading that `0x268438` is empty while our code runs. The runner
  (2026-11-02, hooks round the stock calls in `sw 0x1c2712`) says otherwise: `sw 0x1c1f1e`
  (called at `0x1c305d`, after the voices) writes the mix there each block, and it is still
  there at our next entry (the last block's), unless it went non-finite. Both readings record
  the mix; the tap is kept (it is the mix as the output takes it). See `docs/history/user-reports.md`,
  "Testers on v0.36 / v0.37".
- **The count** (v0.38): the DSP plays a slot below `REC_FIRST` only while it is below the
  directory's count (word 1). Since v0.33 a recording goes into the first empty slot, and
  LOAD TO PROJECT does too: every one past the count the DSP had at power-on was silent
  until the next power-on, its waveform drawn. The ColdFire now sends the page's first 8
  bytes (`K_HEAD`) after every live entry and when a recording starts (`smp_count_cover`).
- The recordings are in the DSP's memory only: they are lost at power-off.

## v0.22: the RECORDER is a screen of its own

**FUNC + VOICE** opens the RECORDER over whatever page is up; FUNC + VOICE again, or
**NO**, closes it. (Stock FUNC + VOICE toggled unison; VOICE alone still opens the voice
menu, where unison is.) As on the DT2's SAMPLING screen it belongs to no track: you can
start a recording, change tracks and play, and come back to stop it.

- Its knobs are its own while it is up: **A SRC** (EXT L+R, EXT L, EXT R, MAIN, TRK1..16),
  **D THRES**, **E DEST**, **F R.LEN**, **G R.STRT**, **H ARM** (a turn arms, or stops).
  **YES** records at once, or stops. The track underneath is not touched.
- Any page key, TRK, PTN, SONG, PRESET or SETTINGS closes it and does what it does;
  PLAY, STOP, the trigs and FUNC pass through with it up. A recording runs on regardless.
- **How**: `smp_ui_pop` (csrc/sampler/rec.c) replaces the UI loop's queue receive
  (`0x4002f17e`): while the screen is up a knob or key item it takes has its type set
  to 0xFF, which the loop's switch passes over (types past 41 are skipped by stock).
  `wr_screen` replaces the loop's draw of the screen (`0x4002e4ca`) and draws the
  recorder after stock's. `rec_combo` replaces the key handler's FUNC + VOICE branch
  (`0x4005f008`, then on to the handler's common exit `0x4005fc50`).
- The old SYN page 3 recorder is gone: sample machines have two pages, as the DT2's.

**Track sources were wrong before v0.22.** The routing halves at `0x257898 + 2v` say which
*track* each DSP *voice* plays (the ColdFire fills them from `0x80005308`, slot -> track);
`0x1c244d` sums voice v into bucket route[v] of `0x259f68`. So track t's audio is bucket t.
v0.15..v0.21 read bucket route[t], which is track t's only while voice t plays track t:
with the DN2's voice allocation the meter of a silent track moved and a track recording
held another track's audio, or silence.

**Room for recordings, not four slots.** The pool's last 32 MB (about 5 1/2 minutes of 48 kHz
int16 in all) is shared by every recording; each goes where the largest free stretch is
(`smp_rec_place`: the stretches between the recordings the directory points at; the
slot's own old recording is free), into any slot: **DEST** defaults to the next empty
one, as the DT2 saves to the next free slot. The command carries the place (bits 8..23 of
its channel word, 512-byte units) and the slot (top byte of its last word); the DSP clamps
both (never past the pool's end, never past slot 126). Each is saved to the +Drive named
`RECnnn` when it ends, and DEST moves on. A host-tool `send` keeps every recording, in its
own slot if the new image leaves it empty, else in the first empty one.

**After a recording: TRIM, NAME, ASSIGN** (the DT2's steps, manual 13.2 9..11), when the
screen is up as it ends (`rec_phase` in rec.c, drawn by `trim_draw`/`name_draw`/
`assign_draw` in smp_page.c):
- **TRIM**: the recording's waveform (filled in as it is saved), **E** START and **H** END
  (a detent a 200th of it; with FUNC held, a 2000th; LEFT and RIGHT nudge them), START,
  LENGTH and END in seconds. **YES** keeps [START, END) (`smp_trim`: the entry moves, on an
  even frame; the waveform is redrawn from the columns kept), **NO** keeps it all,
  **FUNC + NO** drops it (`smp_discard`: the slot empty again, its room free).
- **NAME**: seven characters; a knob (A..H or LEVEL), UP and DOWN change the letter,
  LEFT and RIGHT move. **YES** saves it, **NO** keeps RECnnn.
- **ASSIGN**: a **[TRIG]** key (panel codes 25..40) gives track 1..16 the sample: a track
  not on a sample machine becomes ONESHOT first, through MACHINE SEL's own commit
  (`0x40031880(model, track, 8, 1, 1)`, which resets the sound to ONESHOT's defaults), then
  SAMP is set through the knob path's setter (`0x40037326(set, id, value << 8, track, 0,
  0, 1)`, the set from `0x40041A40(owner, id, track)`, the owner from `0x4018A97A()`, the
  model at owner + 0xF4). **NO** assigns none. The directory goes to the +Drive, and a
  changed entry to the DSP (the loader's own sent-and-checked path), once nothing else runs.
- Not done: the DT2's zoom, its FUNC + YES preview (on the DT2 the active track's voice
  plays it; here the DSP has no such path yet) and its normalising.

**400 MB, and a RAM check.** The pool now runs to 400 MB of the DSP's 512 MB part
(`0x84000000..0x9D000000`): yours in 0..96 MB and 128..400 MB, the recordings' 32 MB
between (the RAM proven on the instrument before v0.22: the recordings stay there). The
+Drive's image is the pool byte for byte, so the +Drive holds the same 400 MB (the eMMC
region from 3 GiB has room for far more). Nothing past 128 MB had run on the instrument,
and the DMC's size field (`docs/research/sharc/link-research.md`) was read, not tested, so at every
power-on the ColdFire first asks the DSP for a RAM check (`CMD_PROBE`,
`dnfw.sampler.program.probe`): 256 KB at 143 MB and the 256 KB 256 MB above it (399 MB)
are filled with two patterns and read back, 256 words a block (about 0.7 s; more than
the data cache holds, so the reads come from the RAM). On a 256 MB part the second fill
lands on the first, and the check fails. Only a passed check lets the loader load past
128 MB (`ram_top`); a failed one, or no answer in four seconds, keeps it to the proven
128 MB. Both areas are the pool's own and not yet loaded while it runs. `dn2samples.py
hello` says which (sample link 4); `send` skips the recordings' area.

**The check waits for the DSP (2026-11-19).** On the unit (v0.62.2) our DSP program ran its
first block about 1,500 audio periods (1.0 s) after the ColdFire's first, and the one probe
sent at period 92 was lost: every power-on read "FAILED", though the DSP never ran the check
(its `pres` was 0; `scratch/unit-now/ramcheck-fail.md`). Now `smp_boot` sends `CMD_PROBE`
only once the DSP's status checks out (our DSP program writes it every block), sends it
again with a new sequence number every 0.1 s while the DSP has not taken it (none while a
check runs: status half 4 is 3), and waits four seconds from the first one sent; if the
status never checks out, it gives up 15 s after the boot. The verdict (`smp_ram`, HELLO's
last word) is 1 passed, 2 the check failed, **3 no answer** (128 MB, as 2); the page and
`hello` say "not answered" for 3. The gate's `link16` scenarios `late` and `late_lowram`
play a DSP that comes up 1,500 periods late, loses the first probe it hears and takes the
check's real 1,024 blocks.

### THRES and ARM (v0.38)

**The DT2:** ARM "will start sampling when the incoming audio exceeds the threshold level",
and its manual asks for THR "just above the indicated background noise of the audio
source" (Digitakt manual, Sampling; the DT2's recorder is the same). Read literally, its
THRES 0 starts on any noise at all, which is what blskk reported of ours on v0.37 ("it
registers 0 threshold as an actual threshold, so whenever you arm the sampler it
automatically catches everything"). v0.30 had already put THRES 0 at a fixed -60 dB floor;
on his unit the input's noise was evidently above that (an input with gear plugged in, hum,
a DC offset).

**Ours:**
- **THRES 1..120**: the DT2's plain threshold: recording starts on the first block whose
  peak *exceeds* it (v0.38: exceeds, as the manual says; it was "reaches").
- **THRES 0**: "the first sound above the noise". The DSP (`program.recorder`, rmode 2..;
  `REC_AUTO_*`) learns the source's noise after ARM. v0.39: over the first 48 blocks (32 ms,
  a whole cycle of anything down to 31 Hz) the threshold becomes 4 x (+12 dB) their loudest
  block's peak, and nothing starts while it learns; then it follows the noise, up 6.5 dB a
  second and down 26 dB a second at most, never under -60 dB. v0.38 dropped it *at once*
  to the quietest 0.7 ms block: a hum's or a reverb tail's zero crossing, a tenth of its
  crest, so the next crest started the take (the owner: "THRES 0 still triggers").
  Hiss, hum, a DC offset or MAIN's idle tail keeps it armed; a note, a hit or a voice starts it.
- **The trade**: at THRES 0, a sound that is already playing steadily when you ARM (a held
  pad) counts as the floor, and only something about 12 dB louder starts the recording. To
  catch a sound already playing, press YES (RECORD NOW) or set THRES above 0.
- The ColdFire is unchanged: it sends THRES 0 as its floor (33); the DSP takes any
  threshold word under 64 as THRES 0.
- **Only the recorder's commands set it** (v0.39): the source, channel and threshold come
  from ARM, NOW, STOP, MONITOR and ARM_PLAY (`REC_SETTING_CMDS`) only. v0.15..v0.38 took
  them from every new command, the link's too (SEND, VERIFY, PREVIEW, SCAN: offsets and
  counts). Since v0.38's count fix the ColdFire sends K_HEAD and its VERIFY (0, 2, 0) at
  every take's start, so every take became IN, R, threshold 0 after its first 3 blocks:
  "it only records one step and leaves the rest blank" (paQ, the owner), and an armed take
  started on the input's own hiss. Before v0.38 a take ran with the link idle, unless
  something else used it meanwhile (LOAD TO PROJECT, a TRIM's entry, a SCAN).
- Checked by the SHARC runner (`rec`): ARM at THRES 0 waits through a -50 dB noise floor
  and starts on a tone's first block; at THRES 60 a -14 dB tone stays under it and a -4 dB
  one starts it, on its first block. v0.39 (`recwhole`): six takes (MAIN, a track, IN; NOW,
  ARM at THRES 0 and 60) with the link's commands as the ColdFire sends them while they
  record, and real idle inputs (hiss, DC, 50 Hz hum; MAIN's tail and dither): every frame
  its source's, start to end. The unit tests (`test_sampler.py`, `v039_*`) run 2 s takes
  and a second of idle hum or tail on the model. Not checked on hardware: a real input's
  noise.

## How it works

- **The DSP** (`dnfw.sampler.program`, written by `scripts/gen_smp_asm.py` to
  `csrc/waverider/sharc/smp.asm`): entered from PERC's tail, on to RESONATOR. Its code
  is in L2 at `0x200d0000` (sw `0xbe8000`), after PERC's 64 KB span, well below the
  non-cacheable window; its 16 voices' state (64 bytes each) and scratch in L1
  (`0x2def00`, Waverider's old loop room). Per voice: the region and loop are latched at
  the note; pitch and level follow the knobs every block; linear interpolation between
  frames, an integer position and a float fraction.
- **The machine lookup.** The engine maps the frame's machine field through a table
  (v0.13: a 16-entry copy at `0x2dee04`). Types 8..12 map to **5**, PERC's engine slot:
  the record's copy of that answer (`+0x1b4`) indexes 8-entry tables in the stock code
  (sw `0x1c299f`, the render code), so an answer of 8 or more would read past them. Slot
  5 is the one path through the stock code the runner and the instrument have already
  proven for PERC. PERC and the sample machines then tell themselves apart by the
  frame's own type word (`148 + 2t`), not the record.
- **The pool** is in the DSP's DDR at `0x84000000` (64 MB in; the stock program claims
  about 5 MB of a 512 MB part): a directory (magic `SMP1`, count, 128 entries of
  address, frames, rate, spare), then each sound's float32 frames. The test sounds are
  24 kHz (BEAT 12 kHz), each entry's rate scaling its step, to keep the upgrade file small.
- **The ColdFire** (`dnfw.waverider.coldfire`, `pages`, `csrc/waverider/page.c`): types
  5..12 are WaveTone clones (one range check in each shim); the name table, attribute
  rows and LOAD bound grow to 12; MACHINE SEL's group function puts 8..12 in a section
  of their own; the page renderer moved to a CODE chunk of its own at `0x46ac0000` (clear of the emulator harnesses' scratch at 0x46a00000).
- A sample machine with no renderer yet (WERP, STRETCH, REPITCH) has its buffer
  cleared each block: silent, never a stale block.

## Your samples: `tools/dn2samples.py` (v0.14 - v0.15; v0.16 below)

    python tools/dn2samples.py hello
    python tools/dn2samples.py send C:\samples\kit            every .wav in the folder
    python tools/dn2samples.py send kick.wav snare.wav loop.wav

Windows, no packages needed; close Elektron Transfer first (one program per MIDI port).
The WAVs (8/16/24/32-bit PCM or 32-bit float, any rate, mono or stereo) go into slots
1, 2, 3, ... in the order given (a folder: by name), named on the page by their file
names. They play at their own rate and pitch on C4. Up to 122 slots (124..127 are the
recorder's) and 5 MB in all
(16-bit mono: about 54 s at 48 kHz). **They last until power-off** unless you keep them:
`send --keep` (or `save` afterwards) writes them to the +Drive, and the instrument loads
them at power-on (below).

How it works:

- The tool lays the samples out as the DSP's pool (`dnfw.sampler.live.pool_bytes`:
  directory, names, frames as int16) and writes it in 256-byte pieces over USB SysEx,
  `F0 00 20 3C 7D 01 ...` (Elektron's header and a device byte no Elektron machine
  uses, as the read-only probe of `docs/guides/tools/usbprobe.md`; sub-id 01), into a **mirror** of
  the pool in the ColdFire's RAM above BSS (`0x46b00000`, 5 MB, declared by the mod).
  `csrc/sampler/link.c`, entered from the SysEx router at `0x4012169a`.
- **The link to the DSP** (v0.14..v0.19; **withdrawn in v0.20**): the frame the ColdFire
  pushes to the DSP 1,500 times a second carries, at offsets 2650..2681, sixteen
  halfwords that this page used to call "a per-track array the DSP never reads". **That
  was wrong**: they are the DSP's per-track routing (`docs/research/sharc/link-research.md`, "Who sets
  the two tables": the engine copies frame `0xa5a + 2t` into `0x257898 + 2t`, and an
  entry of 16 or more lands in the FX send buses and beyond). The runner's old step 3c
  missed it because its random words left the tracks it compared alone; a run with
  random words in all eight first words changes track 0 from block 4. `smp_feed` wrote a
  packet there after the frame builder (`0x400276a2`) whenever a command or a slow-link
  chunk was due: the owner's v0.19 report, WaveTone and FM buzzy and crackling after a
  sample track was used until a reboot, is that. **v0.20** removes the hook, `smp_feed`
  and the DSP's `mailbox`; the frame builder is stock's again, commands go over the TDM
  link, and the gate checks the frame's routing words every period (`link16`), the C
  sources (`test_sources`), and the stock voices under link traffic (runner step 3c).
- The feeder walks the mirror from 0 to its end **over and over**, so a frame the DSP
  misses is put right on the next pass, and the DSP's pool always converges to the
  mirror. A write moves the walk back to it, so what was just sent goes first. The tool
  sends the frames first and the directory last, so no slot points at a sample before
  it is there, and waits for a whole pass before it says done.
- The page names the slots from the mirror once a pool has been sent.

## Keeping them on the +Drive (v0.15)

    python tools/dn2samples.py send C:\samples\kit --keep
    python tools/dn2samples.py save | load | forget

The pool is written to a region of the eMMC the DN2 itself never uses: the stock storage
code reads and writes nothing above 2,224 MiB, and refuses to
(`docs/research/storage/drive-storage-research.md`); ours is one header sector at sector `0x600000`
(3 GiB) and the mirror's bytes after it, about 5 MB. Read and written through the stock
block driver (`0x4012c59a` / `0x4012c780`, under its own mutex), and only when every
sector is inside that region and inside the device. The header carries a magic, the
length and a checksum of the bytes, and a load that does not match them changes
nothing. At power-on the UI loop's first passes, once the device is up, load it into
the mirror; the feeder then sends it to the DSP as after a send. Projects, presets and
kits are not touched; `forget` zeroes the header sector so nothing loads.

## v0.16: 96 MB of yours on the +Drive, the fast link, recordings kept

**The pool is 128 MB** in the DSP's DDR (`dnfw.sampler.machines.POOL_BYTES`): the first
96 MB yours (SAMP 1..122), the last 32 MB the recorder's four slots, 8 MB each (a recording
runs up to 66 s of 48 kHz int16, `REC_FRAMES`). The DSP's 512 MB part leaves stock's 5 MB and our
pool far apart (`docs/research/sharc/link-research.md` §6b).

**The +Drive holds the pool's image**, byte for byte as the DSP holds it, in the region of
the eMMC the DN2 never uses (sector `0x600000`, 3 GiB, and up: a header sector `DN2Q`
with the image's length and the directory page's checksum, then the image). The image is
the master copy: the host tool writes your samples straight into it, and the recorder's
recordings are written into it when they end. v0.15's `DN2P` images load as they are.

    python tools/dn2samples.py send C:\samples\kit           (sample link 3: v0.16)

- **Sending** (`tools/dn2samples.py`, sample link 3): BEGIN (the old image is marked
  empty), WRITE in order (512-byte pieces; the ColdFire gathers 64 KB and writes it to the
  eMMC), END (the header is written, then the image is loaded into the DSP). The
  recorder's four directory entries in the image are kept as they were, so sending your
  samples does not forget your recordings.
- **Loading** (power-on, END, `load`): `link.c`'s loader reads the image's directory, then
  each used slot's frames, 64 KB at a time, and sends them to the DSP; the directory page
  (up to the DSP's command block at `0xf00`) goes last, so no slot points at frames that
  are not there yet. **Every chunk is checked**: the ColdFire asks the DSP for two sums
  of the words it now holds (`CMD_VERIFY`; `a += w, b += a`, mod 2^32, 1,024 words a
  block) and compares them with its own. A chunk that does not check out is sent again.
- **The fast link** (`docs/research/sharc/link-research.md` §6): eight TDM slots ColdFire -> DSP (8..15)
  that stock neither fills nor reads. A hook in the SSI ISR (`0x40026098`, where every
  transmit-fill mode has ended: `smp_tdm_hook` replays the two instructions it displaced)
  writes one packet a period: 256 16-bit units under the tag byte `0xa5` (magic,
  sequence, word offset, 124 words, count, check), so 124 words, 496 bytes, 1,500 times a
  second: **about 0.7 MB/s**. The DSP (`tdm_rx`) reads the page the engine read that
  block and writes a packet that checks out anywhere in the pool but over the command
  block. v0.20: the recorder's and the loader's commands come this way too, as a packet
  of exactly the command block's six words (each sent for 8 periods, ahead of any data);
  there is no slow link any more. Seven times wrong and the loader stops; STATUS reports
  the link down and the host tool says so.
- **Recordings kept**: when the recorder stops (YES, R.LEN, or the slot full), the
  ColdFire asks the DSP to send the slot back (`CMD_SEND`, 64 KB windows) over the two
  TDM slots DSP -> ColdFire (14..15; 29 words a period, about 170 KB/s), checks every
  packet, writes each window to the +Drive, and then the slot's directory entry. After a
  power cycle SAMP 124..127 play what they held. The status's frame count is in 64-frame
  units now (a slot holds more than 65,535 x 32 frames).
- **The waveform** on page 2 comes from an overview the ColdFire makes while a slot's
  frames pass through it (100 column peaks a slot), so it is drawn for the recorder's
  slots too, and for samples of any length.
- **Commands queue** (eight deep, each sent for eight frames), so VERIFY, SEND and the
  recorder's commands no longer overwrite one another.

## v0.18: the DT2's own reader and its STRETCH

The machines now play through the Digitakt II's own DSP code, as read from DT2 OS 1.17
(`../dt2s117/research/dt2-srcmachines.md` and `dt2-reader-exact.md`, outside the
repository: they are derived from Elektron's firmware).

- **The reader** (ONESHOT, REPITCH, GRID, WERP): each output sample is two samples at
  96 kHz from a 6-tap, 256-phase polyphase interpolator, taken through the DT2's 2:1
  decimator (a fourth-order all-pass on the even samples, averaged with the odd ones
  four outputs late). Its taps wrap inside the loop window, as the DT2's circular
  buffer does, and each 96 kHz sample keeps the DT2 MAC's whole 16-bit steps. The
  coefficients (256 x 6, and the decimator's four) are read from the owner's DT2 image
  at build time (`dnfw.dt2.rom`, `DT2_SECTION7`) and live in DDR (2026-11-12: in L2 and L1,
  `docs/design/dsp-load/dsp-cost.md`). Against the bit-exact
  model of the DT2's code, ONESHOT's output agrees on 639 samples of 640, the last within
  one 96 kHz LSB (`test_sampler.test_oneshot_is_the_dt2s_reader`). The interpolator's
  rows sum to 0.4045 (-7.9 dB), which the DT2 makes up later in its chain; LEV 100 makes
  it up here, so a sample still plays at its own level.
- **STRETCH** is the DT2's: one read head moves at the note's pitch, and every 2048
  samples it jumps by (T - pitch) x 2048 frames, T the rate that makes the region last
  BARS (clamped to 1/8 .. 4), so that it moves at T on average; for 128 samples after a
  jump the old head crossfades linearly into the new one (both read with two taps, the old
  with the new one's fraction). A note starts by fading in from the second head, as the
  DT2's does. The region loops at STRT (the DT2's STRETCH has no LOOP). Because the head
  reaches the end at the pitch's speed between jumps, a region can end up to one grain
  (43 ms) before BARS.
- **REPITCH** plays the region so that it lasts BARS, whatever the note and TUNE (the
  DT2's takes neither; v0.13..v0.17 transposed it by the note).
- **GRID**: SLCE 0 is **NOTE**: the note picks the slice ((note - OCT) mod the grid; "OCT" below) and the
  sample plays at its own pitch; SLCE 1..63 pick a slice as before, past the grid held at
  the last (the DT2 clamps). The header shows NOTE, and GRID's LEN as the number of slices.
- **WERP** is played as the DT2 plays it (`dt2-coldfire-werp.md`): its ColdFire's segment
  clock, in its own integers, a block at a time -- each block adds (BPM x 120 x 16) >> BARS,
  and a segment ends when the sum reaches 691,200,000 >> log2(segments), the remainder
  carried -- so segments start on blocks and never drift. Each segment is a note of its own
  through the reader (fresh decimator, its first block fading in), in MODE, and the one
  still sounding fades out under it over that block. FWD and FWD LOOP play the segments
  first to last, REV and REV LOOP last to first; the loop modes go round until the next
  note, FWD and REV end after the last.
- **Ends**: a voice that does not loop and reaches its end within the next two blocks is
  faded out over this one and ends (the DT2's look-ahead): no click at a sample's end.
- **Starts**: a note's first block fades in, except ONESHOT from STRT 0, whose attack is
  kept (the DT2's ColdFire sends its declick flag, frame +0x73c, as 0 only then).
- **Retriggers**: a note while the voice sounds renders the old note first, fading out over
  the block, and adds the new one to it -- what the DT2 does with its second voice a track.
- **BARS is 1, 2, 4 or 8** (default 4; from 2026-12-25 also 16 and 32 on STRETCH and REPITCH: `stretch-capicola.md`, section 12) and **WERP's SEG is a segment's length, 1/32, 1/16
  or 1/8 of a bar** (default 1/16), as on the DT2 OS 1.17 (its parameter descriptors and
  formatters; `dt2-coldfire-werp.md`): the sample is (32 >> SEG) << BARS segments, each
  lasting its note value at the tempo, so the whole lasts BARS bars. (v0.13..v0.17 had
  BARS 1/8 .. 16 and SEG 128 .. 1 segments, from an earlier reading.)
- **CFAD** (v0.14, off since v0.15) is gone: the DT2 has no such control.
- What is still ours: the loops follow STRT, LEN, LOOP and PLAY while a note sounds (the
  DT2 takes them at the note; v0.15 asked for this); WERP's clock runs on the DSP (the
  DT2's runs on its ColdFire, to the same arithmetic); the DT2's zero-crossing mute (a
  second declick it chooses by flags not yet read) is not here.

## v0.19: SLICE

The DT2's sixth machine (OS 1.15 on, its manual A.2.5), machine type 13, listed before GRID
as on the DT2. Its page: TUNE, PLAY, OCT, SAMP; SLCE (NOTE, 1..63), LEN (1..64 slices), LEV.

- **The slices are the sample's own**, made on the computer: `tools/dn2samples.py send`
  takes each WAV's **cue points** as its slices (most editors write them; `--slices
  cue`, the default), or `--slices grid:N` (N equal slices), `--slices onsets` (where the
  sound's energy jumps), `--slices none`. Up to 64; each slice runs from its start to the
  next start (the last to the end) and loops at its start. They travel with the sample:
  in the pool its entry's format word counts them (bits 8..15) and the table (start, end,
  loop in frames) follows its frames; the +Drive keeps them with it.
- **The DSP** (`dnfw.sampler.program.slice_bounds`, the DT2's type 5 handler): SLCE k plays
  slice k (past the last, the last); LEN plays on through the next slices; **NOTE** picks
  the slice by the note from OCT up, wrapping after the last, at the sample's own pitch
  (the DT2: "Slices play from C1 and upwards, wrapping around"). A sample with no slices
  plays nothing on SLICE. The DT2's reader, fades and retrigger as the other machines.
- **The page** marks the slices on SYN page 2's waveform (their starts, read as the
  sample loads) and the ones that play.
- Not here: the DT2's on-device SLICE menu and slice editor (CREATE SLICE GRID, transient
  detection, EDIT SLICE POINTS, linear and random locks) -- the slices come from the
  computer instead; and the DT2 keeps slices with the sound (preset), here with the
  sample.

## Checked

- `scripts/sharc_waverider_m5.py` step **3b** (in the ship gate): every sample track's
  buffer and state bit-exact to `dnfw.sampler.program` run on the DSP's memory at its
  entry, every block of nine runs; ONESHOT's KICK matches the sound itself (error
  < 1e-5); TUNE +12 is higher; reversed, looping and GRID tracks sound; PERC beside them
  stays bit-exact; WERP's buffer is 0; OFF, an empty slot and no trigger are silent; a
  second note restarts.
- Step **3c**: good packets land in the pool, one a block; a bad check or an
  offset past the pool writes nothing; random words where the packets go (not the magic)
  change no track buffer of FM Tone, PERC or ONESHOT.
- The ColdFire end in the emulator (`scripts/emu_waverider_menu.py`'s `sysex:` and
  `isr:` steps): HELLO, WRITE, STATUS answered on USB; a write past the mirror refused;
  every packet the frame builder sent is exactly `dnfw.sampler.program.link_packet` of
  the mirror's bytes.
- Step 4: tracks 1-15 bit-identical to stock with track 0 on ONESHOT or WERP.
- Step **3d** (v0.14): a track recording a 330 Hz input block by block: the slot's entry
  and int16 frames are exactly the model's; REC off keeps them; SAMP 124 plays it back,
  every sample track bit-exact. Step 3b also runs CFAD (bit-exact; the loop differs from
  the same loop without it).
- The feeder in the emulator (v0.14): 220 packets after a 2,400-byte write, each
  `link_packet` of the mirror, none touching bytes 1976..2039, every other byte sent.
- `test/test_sampler.py`: CFAD removes the loop's jump; the recorder records, keeps and
  plays back, and waits for THRS; the mailbox refuses the recorder's entries; the pool layout, the int16 kick, each time machine lasting
  BARS at two tempos, STRETCH keeping the pitch while REPITCH does not, the mailbox, the
  host tool's codec and WAV reading.
- The ship gate's SAVE/LOAD: types 8 and 12 round-trip; 13 loads as FM Tone.
- `test/test_waverider_dsp.py`, `test_waverider_mod.py`, `test_waverider_pages.py`.

## Next

1. ~~Keeping recordings, and much more sample memory~~: v0.16. More than 128 MB is
   possible (the DDR has room) once the fast link is heard working on the instrument.
2. A sample list (names) when choosing SAMP, as the DT2's.
3. Closer clones of the DT2's machines (its OS 1.17 is on hand to read) and the
   Machinedrum's (`docs/design/machines/perc.md`).
4. The comb filter.

**v0.22: ONESHOT never has an empty region.** LEN at 0 made the region empty, which ended
the note: silence where the owner expected the shortest, fastest loop, and a held looped
note that met an empty region while the knobs moved (STRT at its end, LEN at 0) stayed
silent when they came back. `oneshot_bounds` now keeps at least 32 frames, or a 508th of
the sample (a quarter of LEN 1's stretch), whichever is more, and holds STRT that far from
the end (`MIN_REGION`). The same bounds serve STRETCH and REPITCH.

## v0.23: SLICE's own menus, its editor, and SLICES on the trig keys

**YES on a SLICE track's page** (slice.c; `slc_page_seen` is set while smp_page.c draws a
SLICE page and cleared by the keys that leave it) opens the DT2's SLICE menu:
- **CREATE SLICE GRID**: SLICES (E) 2..64 and TR.DET (H). YES makes them: an even grid,
  or with TR.DET a slice at each transient (the host tool's onset finder, on the sample
  read back from the +Drive: `smp_analyse`, a 64 KB chunk a UI pass, then `smp_onsets`),
  as many as SLICES at most. NO cancels.
- **EDIT SLICE POINTS**: the sample's waveform (1,024 columns read back from the +Drive)
  with its slices; LEFT/RIGHT pick one, **E** START, **H** END, **D** LOOP, **F** ZOOM
  (1x..32x), FUNC + F the height, **G** POS; a detent is a 128th of the view (FUNC held:
  a frame). FUNC + YES adds a slice at the view's middle, FUNC + NO removes the picked
  one, NO leaves and keeps the edit. A sample with no slices starts as one slice.
- The DT2's CREATE LINEAR/RANDOM LOCKS are not here (they write sequencer locks).

**Where slices made here live.** A sample sent without slices has no room after its
frames for a table, so slices made on the instrument go to the **slice area**: 768 bytes
(64 x start, end, loop) a slot in the recordings' area's last 128 KB
(`SM.SLICE_AREA`; the recordings' area is 128 KB shorter). The entry's format word gets
bit 16 and the count; the DSP then reads that slot's table there (`V['sla']`). Saved:
the slot's sectors to the +Drive, the directory too; sent: the table, then the entry,
through the loader's checked path. At power-on the area loads after the slots when any
entry has bit 16. A v0.22 recording reaching into the area (only if 32 MB of recordings
had been made) keeps the area unused: the menu says SLICE AREA IN USE.

**No slices plays the whole sample** (v0.19..v0.22: nothing played, which is why SLICE
seemed dead on samples sent without cue points).

**SLICES on the trig keys.** In KEYBOARD mode, on a SLICE track whose SLCE is NOTE, trig
key k plays slice k + 1: the KeyboardView's call for a key's notes (`0x40034460(kbd,
&notes, k)` at `0x40058be8`) goes to `slc_keynotes`, which answers the single note OCT + k
(SLCE's NOTE mode plays slice (note - OCT) mod slices); every other track and mode gets
stock's notes. Stock does the rest (held keys, MIDI out, live recording: the notes record
and replay the same slices). The stock TRIG MODE menu has a SLICES entry the DN2 build
disables (value 1024, refused by its setter); it is left alone. The keys' LEDs still show
the keyboard.

**v0.90: the slice keys in order, KEYBOARD folded in C chromatic** (the owner, 2026-12-06).
With KEYBOARD's setup at MODE FOLDED, SCALE CHROMATIC and ROOT C, on a SLICE track with
slices or a GRID track whose SLCE is NOTE, [TRIG] k plays slice k. Each KEYBOARD octave above the
middle one is the next 16 slices (+1: 17-32, +2: 33-48, +3: 49-64). Keys past the last slice,
and every key below the middle octave, are silent. Stock lays folded chromatic out as the
plain keyboard (a chromatic scale has nothing to fold), so the state was free. MODE, SCALE and
ROOT are read through stock's own getters (`0x4003bc16`, `0x4003bdb2`, `0x4003bce2` on the
active track's part of the pattern, `0x4003efa8(0x4018a97a())`), each the track's or the
pattern's as KB SETUP's PER TRACK switch says; the octave through `0x40050564`. The notes are
those the engine already maps to the slices (OCT + slice), so a pattern recorded this way plays
the same slices with the keyboard unfolded, and nothing new is saved. Every other state: v0.48's
notes. Not yet: the screen does not say which 16 slices the keys hold, and the keys' LEDs show
stock's (unfolded) keyboard. Gate step `slices-fold` (`scripts/emu_slices_fold.py`).

## OCT: the octave of the first slice (SLICE and GRID, 2026-12-25)

The User: "for all the sampler that slice (grid and slice) could we set the base octave for the first slice on C knob on
page 2 ?" Knob C of the SYN page, on both of its screens (1/2 and 2/2, the waveform): **OCT**, "Base Octave", the octave whose C
plays the first slice while SLCE is at NOTE. C0 to C10 (notes 0 to 120), four detents an octave. Lower notes wrap as before.
With SLCE at a slice it does nothing and its box is dotted.

- **The names are the DN2's own** (note / 12: note 60 is C5), so the fixed base until now, note 24, reads **C2** and is the
  default. Older text here calls that note C1.
- **The word:** record 261 (sound slot 48), which no other sample machine reads. It is an octave only with the knob's mark:
  `note << 8 | 0xA5`. Any other word is note 24. The slot's default (0x4000) and what WAVETONE, ANALOG 2 or RIFT left there, in the
  sound or in a lock, have no such low byte, so old projects play as they did (`machines.oct_word`, `oct_base`;
  `csrc/sampler/slice_octave.h`). STRETCH's ALGO is the same record with another mark (0x5B), so neither reads the other's word.
- **Saved** with the sound; a new pick in MACHINE SEL sets the default. **Locks:** stock writes a lock past the setter, so
  `lock_set` (`csrc/knobs/notch.c`) gives it the marked word; a turn counts once
  however many trigs are held, so each held trig moves from its own value. **LFOs** do not move it (`smp_lfo_fix`
  puts the word back). It has no CC or NRPN, and a plain value written from a computer has no mark, so it does nothing.
- **FUNC + turn** moves one octave a jump, but stock lets only the jumps towards its own default (0x4000) through: up from a
  low octave, down from a high one.
- **The DSP** reads the word once a block and at a late lock (`program.relatch`); both `by_note()` take the base from there.
- **KEYBOARD's slice keys** and the slice editor's pick follow it. A key whose note would pass 127
  sends the same slice's note one round of slices lower.
- **Room:** `.text` was 14 B from `.rodata`'s window, so seven copies of the detent counter became one (`smp_detents`) and two
  cold routines moved into the padding of the pinned part (`cpage.HOT`).

Gate steps `sliceoct` (`scripts/emu_slice_oct.py`) and `slices-fold`; `test/test_slice_octave.py`; the SHARC runner's sample part.

## v0.25: the playhead, the DT2's sample list and browser, modulated SAMP

- **The playhead.** With no SEND running, the DSP's TDM packet carries each track's play
  position (`POS_MAGIC`, then a unit a track: `POS_NONE` or the read position as a
  fraction of the sample x `POS_ONE`; `program.tdm_tx`). link.c keeps them (`smp_pos`,
  with the period they came in), and the waveform page draws the DT2's double line where
  the active track's voice reads. That follows p-locked starts, LFOs on STRT and LEN,
  WERP's segments and STRETCH's head (its position jumps a grain, 43 ms, at a time). While
  it moves, the page asks the UI loop for redraws at the recorder's rate (25 a second).
  STRETCH and REPITCH also mark the region's bars (BARS: 1, 2, 4, 8, 16, 32), dotted.
- **The sample list** (DT2 manual 9.7): turning SAMP brings it up, and it stays. SAMP or
  UP/DOWN move through the slots. The track plays the outlined one, so its [TRIG]
  previews it. YES (or pushing SAMP) keeps it, NO puts SAMP back as it was, and FUNC + YES
  opens the browser. A page key keeps it, as YES does. The DT2's header goes in the title
  bar ("YES:OK NO:X FN+YES:D"), then the bank (the DN2's one bank, A) and five slots with
  their long names; an empty slot is "---".
- **The browser** (ASSIGN SAMPLE > A0nn): the import tool's folders first, then the
  samples that are in none; a folder's samples inside it. YES/RIGHT opens a folder or
  gives the track the sample, NO/LEFT goes back up, and out at the top. Every sample is
  already in RAM (the pool loads whole at power-on), so picking one only sets SAMP. The
  DT2 copies a +Drive sample into the slot instead.
- **Long names and folders**: the import tool writes a block after the image
  (`META_*`: each slot's folder and name up to 35 characters, 64 folders), pointed at from
  the directory page (`META_PTR`). link.c reads it with the directory. A long name shows
  only while the slot's short name is still what the tool made of it, so a rename on the
  instrument wins. Older firmware ignores the block.
- **Modulation on SAMP** (an LFO, or any of the six sources) steps through the slots that
  hold something, from the one SAMP is set to, wrapping round them, as the DT2's project
  slots hold only loaded samples. Before, it mostly landed on empty slots and played
  nothing. `smp_mod_apply` runs after the stock apply (`0x400db22c`, at `0x40027196`) on
  the per-voice mirror the frame is built from; an unmodulated SAMP is left alone.
  v0.40 (a user's report, `docs/history/user-reports.md` P1): "modulated" is measured against the
  voice's target (`0x80003af0`: the sound's SAMP, or the trig's p-lock), not the sound's
  SAMP, which made a p-lock a scaled offset from the track's SAMP; SLICE's SLCE the same.
  The LFOs are applied after this point (`0x400272d4`), so an LFO's offset is not remapped
  (open: see P1).
- **WERP's SEG** takes three detents a choice, not one (owner: the middle choice was easy
  to skip).

### v0.25: after a recording, as the DT2 (the owner's v0.24 report and photos)

- **The keys.** The DN2's key items carry a bit (1 of the flags word) that v0.22..v0.24
  read as "FUNC held". On the instrument a plain YES carries it too, so YES on TRIM and
  YES on a SLICE track's page did nothing (the emulator's panel never set it). FUNC is now
  kept by `smp_ui_pop` itself (`smp_func_held`), from every FUNC press and release, for
  the recorder, the list, the browser and SLICE; nothing reads that bit.
- **RECORDING.** While the DSP records, the RECORDER shows the DT2's recording screen: the
  meter, the waveform as it comes in (`rec_wave`: 120 columns of the status's peaks; when
  it passes the last, columns pair up), the time, YES: STOP.
- **SAVING, NORMALIZING.** When it stops, the recording is read back and saved to the
  +Drive as before (`smp_save_recording`), and its peak noted (`peak_add`). v0.40: any
  take that is not all zero and peaks under full scale is normalised to full scale (its
  peak to 32,767), as the DT2, the Octatrack and the Digitakt do, however quiet it is (a
  recorded silence becomes a noise source, the owner's wish); no cap, no floor; exact
  zeros stay zero; nothing clips (the gain is floored). v0.30..v0.40 normalised to -6 dBFS
  by +24 dB at most: the owner's "resampled ~6 dB under what was played". The DT2's
  "NORMALIZING...": the +Drive's copy a chunk a pass (`norm_chunk`, a 16.16 gain in
  32-bit arithmetic), then the DSP's through the loader's own path (read, sent,
  VERIFY-checked), the overview redrawn from it. The screen shows which, with a bar.
- **TRIM** (the DT2's 13.2 step 9): Y:SAVE keeps START..END and goes on to the name;
  FN+N:DEL drops the recording; **FN+Y plays START..END while FUNC + YES are held**
  (letting either go stops it); there is no "NO: ALL". E and H move START and END: a
  detent a 1,000th of the recording, up to 12 times that as the knob turns faster, a
  10,000th with FUNC held; the screen is redrawn on each turn.
- **FILE NAME**: U/D the character, L/R the cursor, FN+NO deletes the character at the
  cursor, FN+YES inserts a space there, YES saves, NO keeps the name it has. Seven
  characters (the instrument's slot names).
- **ASSIGN SAMPLE TO TRACK?** over the trim screen: a [TRIG] key, or NO to skip. The
  recording is on the +Drive either way.
- **The preview on the DSP** (`dnfw.sampler.program.pvmix`, `CMD_PREVIEW`). Nothing in the
  sample machines can play a slot without a track's voice (whose amp is shut without a
  note), so the preview is added to the main mix after the engine has made it: the
  per-block driver's call of 0x1c9d3f (the mix into the SPORT page, sw 0x1c9fd2: `CJUMP
  0x1c9d3f (DB)` and its two delay-slot pushes) becomes `JUMP wr_pvmix`. wr_pvmix saves
  every register it uses (R0..R3, R12, R13, I1, ASTAT), adds the preview's next 32 frames
  to both sides of the mix, restores them, and makes the stock's call itself with the
  stock's own three instructions (copied in by the build, `dsp.pvmix_object`); the callee
  returns through the C stack's word to 0x1c9fdb as before. The SHARC runner's step 3f
  runs the site to its return on the stock image and on the build: with no preview the
  two are identical in every register and every word written; with one, the build is
  exactly the stock run on the block the model mixes, every register and every word but
  the preview's own. The command (slot, first frame, end frame) is taken by the recorder;
  the status's state word carries +16 while one plays. 219 bytes of the DSP's 1 MiB upload
  buffer are left.

- **The preview over Overbridge / USB audio** (OS 1.12 branch, after the user heard the preview
  on the outputs but not over Overbridge; depaffect's v0.42 report). Overbridge's main L / R are
  TDM TX slots 0 / 1, filled by stock in the engine (sw 0x1c244d, loop A at 0x1c266c:
  `fix(MIX_BUF x 1.4286, 31)`) on page `TDM_TX + (DM(TDM_PAGE) << 11)`, *before* the driver's
  master-mix call where wr_pvmix adds the preview: the DAC page got it, the TX page never did.
  wr_pvmix now also adds the same two frames to slots 0 and 1 of that page:
  `TX = sat(TX + TRUNC(preview x 1.4286 x 2^31))` (`program.pv_overbridge`; it multiplies
  |preview| and applies the sign with the ALU, so the multiplier's flags end the same whatever
  the sample). Slots 2..13 (the per-track streams) and the DAC path are untouched. Cost while
  a preview plays: +1,015 instructions a block (1,768 -> 2,783 from the site to the stock call,
  32 frames); none otherwise. The SHARC runner's step 3f checks the TX words against the model
  and against the formula (saturation both ways), the other slots and page untouched. Not
  measured: the gain 1.4286 is the docs' reading of the channel table (the runner's arguments to
  0x1c244d do not carry the instrument's main-mix pointer), and Overbridge itself on a unit.

### v0.25: GRID and SLICE: slices to the trigs, KEYBOARD's octave, GRID's icon

- **ALLOCATE SLICE** (the DT2's, its manual A.2.6): YES on a GRID track's page opens
  CREATE LINEAR LOCKS / CREATE RANDOM LOCKS / NO: CANCEL LOCKS; SLICE's menu gains the two
  as well. LINEAR locks SLICE to slice 1, 2, 3 .. on the track's note trigs in order
  (wrapping round the slices); RANDOM a slice at random each, again on each YES; NO puts
  back the SLICE locks there were. The locks are made through the stock's own calls, the
  path a held [TRIG] and a turned knob take (found in the emulator: GRID RECORDING, a held
  trig, a knob turn reach `0x4003ceee` through the active track's parameter set's vtable at
  `0x401db7fc`: +0x40 GET, +0x44 SET (value << 8, as setValue), +0x48 CLEAR); a track's
  note trigs come from its pattern track (`0x4003b2ea(0x4003efa8(owner), track)`, its
  length `0x4004f896`, a note trig at a step `0x4004f0f4`). Gate step 6g.
- **KEYBOARD**, SLICE at NOTE, GRID as well as SLICE: [TRIG] k plays slice k, and the
  keyboard's octave (stock's: KEYBOARD + UP/DOWN) moves the keys on by 16 slices an octave
  (the octave read from the note stock gives [TRIG 9]: 60 at the middle octave).
- **GRID's icon** on page 1: its slice count as a grid of cells, 2 x 1 to 8 x 8.
- **FILE NAME's grid** (the owner's photo of the DT2's): while FUNC is held, the name sits
  over a grid of the characters a slot name takes (A-Z, - _, 0-9, space); FUNC + the arrows
  move through it, and letting FUNC go puts the picked character at the cursor (a blank
  opens the grid at A). FUNC + YES and FUNC + NO still insert and delete.

## v0.31: the +Drive library, faster start, LOAD TO PROJECT

The plan and the owner's decisions are `docs/design/sampling/drive-library-plan.md` (§6a). What v0.31 does:

- **Faster start (priority loading).** At power-on the pool still loads whole (the TDM link's
  ~0.7 MB/s sets the time), but in a new order: the samples the current kit's sample tracks
  use (their SAMP slots) go first, then the rest (`load_order()` in `link.c`,
  `smp_l_order`). The pattern can play while the rest loads; the waveform shows
  **LOADING n%** meanwhile. The gate's link16 `fast` scenario checks that a kit slot's
  middle arrives before the others.
- **The library** (`csrc/sampler/lib.c`): from sector `0x700000` of the +Drive (above the
  pool's image at `0x600000`, inside the free region of `docs/research/storage/drive-storage-research.md`)
  to the end of the device, about 20 GB. A superblock (`DN2L`), an index of 2,048
  64-byte entries (start sector, frames, rate, format, folder, sectors, name of 35
  characters, a check word), 64 folders (INCOMING and RECORDED first), then the samples as
  int16 mono, each a contiguous run of sectors (first fit; a deleted one's room is reused).
  Every read and write is bounds-checked against the region and the device's size before
  the stock block driver (`0x4012c59a` / `0x4012c780`, sector-addressed) is called. A copy of
  the index lives in RAM (`SMP_MIRROR + 1 MB`); counts per folder are cached so the
  browser draws without re-checking every entry.
- **The browser** (FUNC + YES in the sample list) opens at a top level: **PROJECT RAM**
  (the pool's slots, as before, grouped by folder) and **+DRIVE** (the library's folders).
  It opens at that top level with the cursor on the store last used. In +DRIVE: YES ticks a sample (as the DT2), RIGHT opens
  SAMPLE ACTION: **LOAD TO PROJECT** (the ticked ones, or the one under the cursor, into the
  first empty slots: read from the +Drive 64 KB a pass, written into the pool's image and
  its directory, then loaded into the DSP: seconds, not minutes), **LOAD TO TRK** (loads it,
  then sets the track's SAMP to it), DELETE, SELECT ALL; on a folder, LOAD TO PROJECT /
  SELECT ALL / DELETE. A library sample already in the pool (same length and name) loads
  no second copy. In PROJECT RAM, DELETE is called **UNLOAD**. NO goes up a level and closes
  the browser at the top; **NO held** goes to the top; a page key closes it.
- **Sending into the library** (sample link 5, SysEx commands 16..23, little-endian):
  `tools/dn2samples.py lib-send FILES --folder NAME`, `lib-list`, `lib-delete N`, `lib-info`,
  and the import tool's **Into the +Drive library** mode (which also lists and deletes).
  Each sample is sent in order and checked (adler-32 over its bytes) before its index entry
  is written, so a cut-off send leaves no entry. Nothing in the project's pool changes until
  LOAD TO PROJECT on the instrument.
- **Not yet** (v0.32): one pool per project, presets that bring their sample, RENAME and
  preview in +DRIVE, MOVE / CREATE DIR, slices kept in the library, pool banks.

### v0.40: folders inside folders

takton's report (a pack's "TRANCE STARTER PACK/KICKS/..", "../LEADS/.." showed as many
top-level folders all reading "TRANCE STARTER PAC"): the import page sent each file's whole
path as one flat folder name (cut at 31), lib.c kept one flat table of 64 names, and the
browser listed them all at its top, each cut to its first 18 characters (v0.39: head...tail).

- **Storage** (`lib.c`, `dnfw.sampler.libtree`): the same 64 records of 32 bytes. Byte 31 was
  always 0; it now holds `0x80 | parent` for a folder inside a folder (its name then 30
  characters at most). Every older library is all top-level folders and reads as it did, with
  nothing written: no migration. A folder whose parent is not a named folder, or whose line
  of parents is a loop or deeper than **six levels**, is taken as a top-level folder
  (`folder_tree`), so no record can hide a sample. A folder change writes the one sector its
  record is in (before: all four). An older build reads a nested folder by its own name, at
  its top. The old import's flat folders ("TRANCE STARTER PACK/KICKS") stay as they are: delete
  them and import again to get the levels (or MOVE their samples).
- **The browser**: a folder lists its folders, then its samples. YES enters, NO and LEFT go
  up a level onto the folder left, NO held to the top. The title is the path, head...tail
  past 22 characters. A folder's row stands for all it holds: FUNC + YES ticks all of it,
  LOAD TO PROJECT loads all of it, DELETE (asked first, with the count) deletes its samples
  then its folders, deepest first; SELECT ALL on a sample ticks the list's own samples.
  CREATE FOLDER makes it in the open folder (nothing past the sixth level). MOVE HERE takes
  ticked samples into any folder. Preview, multi-select, the LIBID identity, key repeat, the
  FUNC page jump, the pushed-knob page and long names work as at the top.
- **The link** (proto 7): 17's name is a path, each level found or made inside the last; past
  six levels the rest is not made and the sixth is the answer. **30 FOLDER IN** (parent, or
  0xFF for the top; name) -> index, flags (1 made, 2 the parent given back: at the depth
  limit). **31 TREE** -> 6, then each folder's parent (0xFF the top). 26 DROP also refuses a
  folder with a folder inside it.
- **The import page** (`site/index.html`): a dropped folder's folders stay folders, each
  level made with 30 (under the open folder, if one is); past six levels files go into the
  sixth (logged). Its +Drive pane browses the levels and deletes a ticked folder with all it
  holds. On an instrument before v0.40 it sends as before.
- **Gate**: `drive` runs `scripts/emu_drive_nest.py` (three levels, look-alike names, an old
  flat folder; fails on v0.39's code: 10 folders at the top, the pack's folder empty);
  `link16` `nest` (`scripts/emu_lib_nest.py`): an old library read as it was, paths, the
  depth limit, DROP, a power cut after every sector of making a tree and of a DELETE, each
  point's tree the model's; unit tests `test/test_libtree.py`.

## v0.44: BOUNCE, the seventh sample machine

**BOUNCE** (type 17, kind 13, the last entry of MACHINE SEL's sample column) plays its track's
recorder buffer instead of a pool slot: `docs/rectrig.md` has the whole of it. On the DSP it is
STRETCH on a buffer half: SAMP 129..144 name the sixteen halves (eight buffers of two) through
the **buffer directory** at `SM.BUF_DIR` (0xE10 in the directory page: address, frames, steps a
half; no rate, no format: int16 at 48 kHz), and `tempo()` fits a take to its steps where
STRETCH's BARS would. SAMP's record goes to 144 for that; the knob stays within 1..128 and the
ColdFire writes a BOUNCE voice's SAMP (`smp_mod_apply`, `rt_bounce_samp`). The recorder takes a
destination of 128.. as a buffer half (its entry is written in the directory, the take's steps in
the command's word 4 bits 16..30). The pool's own entries, the recorder's four slots and every
other machine are as they were (the SHARC runner: every run bit-exact; its `rec` step records a
take into half 0 and plays SAMP 129 back).

Its SYN page: TUNE, PLAY, (empty), **BUF** (1..8; record 244, PERC's slot 35, free on the
sample machines), STRT, LEN, (empty), LEV. One detent a choice on PLAY as on the others
(`fmt.c` takes a machine's row from `SMP_IDX`, as page.c does: the seven names are no longer
contiguous types, 8..13 and 17, and every table that was indexed by `type - 8` goes through it).

## v0.62: the SLICE editor (impbox's requests)

impbox (Discord, 2026-11-10) asked for four things in EDIT SLICE POINTS; `slice.c` and `link.c`.

- **Live edits.** A slice's key plays the edit without YES: 0.2 s after the knobs rest
  (`live_at`, 300 UI ticks), `edit_poll` sends the table with `smp_slices_set`
  (`slc_live_sends` counts them). YES / NO still close the editor as before.
- **Playing a slice selects it.** A note on a voice of the editor's track whose SLCE is NOTE
  (below 2) picks slice `(note - OCT) mod n`, the DSP's own pick (`slc_follows`). The note is read
  from the frame (CTL_FRAME), so the keyboard, the trig keys and the sequencer all count. Limit:
  the same note again on the same voice is not seen as new, so it does not re-pick.
- **Finer zoom.** ZOOM now goes down to a view of 128 frames (`zmax()`), past v0.23's 32x. When
  the view is 8,192 frames or fewer, the frames themselves are read from the +Drive
  (`smp_frames_read`: int16 only, only while the link is idle, never a recording; the FINE buffer
  at mirror + 0x79000, below META) and drawn signed, min and max a column (`slc_fv_lo`/`hi`). The
  read happens in `edit_poll`, never while drawing; until it lands the 1,024-column picture is
  drawn as before.
- **Zero crossings.** FUNC + turning E (START) or H (END) moves the point to the nearest frame
  whose sign differs from the one before it, within 512 frames, inside the slice's neighbours
  (`snap_zero`, `slc_snaps`). Without FUNC, E and H move as before.
- **CREATE SLICE GRID, FUNC + E** (Wolljamin, Discord 2026-11-19): SLICES jumps through 2, 4, 8,
  16, 32, 64, a detent a jump; from a count between two stops, to the next one. E alone still moves
  one at a time (`slc_grid_jumps` counts the jumps).

**Gate:** `slicefine` (`scripts/emu_slicefine.py`, a link16 scenario with the +Drive played by
Python: a 100-frame-period tone, 120,000 frames, 4 slices): the editor opens on the four slices;
a change is not sent while turning, and is sent once 0.2 s after, the DSP's and the +Drive's table
then the editor's; FUNC + END lands on a zero crossing (the next slice's start with it), END alone
does not snap; the deepest zoom reads its own frames and each column is the sample's lowest and
highest there, zoom 0 reads nothing; a note on the track's voice picks `(note - 24) mod 4`, another
track's note or a fixed SLCE picks nothing; NO closes with the table kept, on the +Drive too;
in CREATE SLICE GRID, FUNC + E goes 13 → 16 → 32 → 16 → 8 → 4 → 2 → 2 and five detents to 64,
while E alone moves one (the negative control).

## Reading back (backup) (sample link 8)

A host (`tools/dn2samples.py`, and the web page that will mirror it) can read back what the
+Drive holds of ours -- the pool image, every project's list, the library -- and put one
project's list back. HELLO's protocol byte is **8** (it was 7); the library's INFO carries no
protocol number and is unchanged. Code: `csrc/sampler/linkread.c` (READ, POOL's dispatch),
`csrc/sampler/pools.c` (POOL LIST, PUT, REREAD), `csrc/sampler/lib.c` (ENTRY).
Gate: `linkread` (`scripts/emu_linkread.py`); host side: `tools/dn2readback.py`,
`test/test_linkread.py`.

Requests and replies are the link's usual frames (`F0 00 20 3C 7D 01`, pack7 of `u16 seq, u8 cmd,
payload`; the reply `u16 seq, u8 cmd | 0x80, u8 status, payload`). Every field below is
**little-endian**, as lib.c's. The commands were free: 11, 14 and 15 (16..23, 26, 30, 31 the
library; 24, 25, 27, 28, 29 taken; 32 TLM; 33..43 the test channel; 44..57 live control).

| status | meaning |
|---|---|
| 0 | ok |
| 1 | refused: an argument, a bound, a list that does not check |
| 2 | unknown command (a build before link 8) |
| 3 | the +Drive refused (the stock block driver returned an error) |
| 4 | busy: something of ours is writing the +Drive -- a whole-image send (BEGIN .. END), a library send or a recording going into the library, a recording or its save (`rec_busy`), LOAD TO PROJECT's queue, a project switch, ERASE MOD DATA (locked, or erasing / verifying / erased); READ also while a PUT runs. Ask again later |

### 11 READ: a quarter of a sector

| | bytes |
|---|---|
| request | `u32 sector, u8 quarter` (0..3) |
| reply | `u32 sector, u8 quarter, 128 bytes`: bytes `128 x quarter .. +127` of that sector |

The reply buffer is 160 bytes (`link.c`'s `rp`, packed into the 192-byte `tx`), so one reply
carries a quarter: a sector is four requests, and each request reads the whole sector again from
the +Drive (nothing cached, so nothing stale). Allowed: `0x600000 <= sector < the device's size`
(the bounds lib.c's `lib_in` checks before the stock block driver: the device up, the sector on
it); anything below `0x600000` (the stock store, the OS) or at/after the end is status 1, a
quarter past 3 too. READ writes nothing.

**Whole sectors (2026-12-25).** Quarter `0x81`, `0x82` or `0x83`: that many whole sectors from `sector` on, 512 bytes each, in
one reply (the same 5 bytes first). A twelfth of the questions for a backup. All of them must be inside the region, else
status 1; a firmware before this answers status 1 too, and the host goes on by quarters.

### 14 POOL: `u8 op` first, echoed first in the reply

**op 0, LIST** `u8 project` (0..127; 128 the legacy list; 255 the pool loaded now, the image's own
directory) -> 48 bytes; any other project is status 1. Read only: answered from what pools.c
keeps (it reads nothing).

| at | field |
|---|---|
| 0 | `u8 project` |
| 1 | `u8 flags`: 1 the lists are on; 2 the project has its own list; 4 it has none and loads the legacy (shared) list, which is what the fields below describe; 8 it is the pool loaded now (the owner); 16 the loaded pool changed since its list was written (the list catches up within a UI pass); 32 it has a banks B..D list; 64 a PUT is running |
| 2 | `u8` the described list's parts: 1 a meta block, 2 a slice area |
| 3 | `u8` the copy in force (0, 1; 0xFF for 255) |
| 4 | `u32` its first sector (its header; for 255 the image's directory page, `0x600001`) |
| 8 | `u32` its sectors: 10 (header, sums, directory), 26 (and the meta block), 218 (and the slice area); 8 for 255 |
| 12 | `u32` its sequence |
| 16 | `u32` the lists' generation |
| 20 | `i32` the owner (-1 an unsaved project) |
| 24 | `u32` the banks B..D list's first sector (0: none), 28 `u32` its sectors (464) |
| 32 | `u32` the pool image's first sector (`0x600000`, its header), 36 `u32` its sectors in use (1 + the image's bytes / 512, rounded up; 0 no image) |
| 40 | `u32` the DSP address of the image's byte 0 (`0x84000000`), 44 `u32` where frames start (`0x1000`) |

A list's sectors (docs/design/sampling/project-pools.md; words big-endian, as written there): `+0` the header
(`DN2K`, version 1, project, sequence, generation, parts, the sums of each part, 0x2000, its
check), `+1` the slots' sums, `+2..+9` the directory page (exactly as the image holds it),
`+10..+25` the meta block, `+26..+217` the slice area. **To read a sample a list names:** its
directory entry `k` at `8 + 16k` holds `u32 address, u32 frames, f32 rate (of 48 kHz), u8 format`
(1 int16, 0 float32), then the slice count and flags; its frames are image bytes
`address - 0x84000000 ..`, which are sector `0x600001 + offset / 512`, byte `offset % 512` (the
frames sit on 64-byte steps, not sectors). Long names are the meta block's slot records
(`12 + 64 x 32 + 40k + 4`, 36 bytes).

**op 4, REREAD** `u8 project` (0..128) -> nothing: the next UI pass reads that list again from the
+Drive with the firmware's own reader (the newest copy whose header and every part check). LIST
then answers from it. (The gate uses it after each simulated power cut.)

**PUT**: one project's list, exactly as READ gives its sectors (the header sector first), back
into that project or another.

| op | request | reply |
|---|---|---|
| 1 BEGIN | `u8 project, u32 bytes, u32 crc32` (zlib's CRC-32 of all the bytes) | -- |
| 2 WRITE | `u32 offset, data` (in order, any piece size the request holds; 512 is one sector) | `u32` the offset it wants next |
| 3 END | -- | `u32` the list's new sequence, `u8` the copy written |

- **Refused (1):** the lists off; the legacy list (128: the UI pass writes it itself) and any
  project past 127; a length other than 10, 26 or 218 sectors; at END: not every byte, a CRC that
  differs, a header that is not a list's (`DN2K`, version 1, its own check, parts 0..3, meta room
  0x2000), a length that is not the one its parts need, any part whose sum differs from the
  header's, a directory whose magic is not `SMP1`, or an entry whose frames are not wholly inside
  the pool (`0x84001000 .. 0x84000000 + 400 MB`).
- **Busy (4):** the project whose pool is loaded now (the owner: its list is written from the
  image; load another project first), a project switch running, ERASE MOD DATA, and everything
  READ waits for. Checked again at END, with the generation (a whole-image send in between voids
  every list) and the list's sequence (nothing else wrote that list meanwhile).
- **The power-cut rule is list_write's:** the parts go into the list's **older** copy as they
  arrive, one sector at a time; the header goes last, with this +Drive's generation, the next
  sequence and the project put into (the header sent supplies everything else, unchanged). A cut
  before the header leaves the newer copy in force: the older copy's old header no longer matches
  its parts. (The gate cuts after every one of a PUT's 218 sectors: the old list, whole, until the
  header lands; then the new one, whole.) After END the UI pass reads the list again, so the
  reserved extents and the RAM copy follow it.
- A PUT idle for 10 s is dropped (what it wrote is named by nothing). A new BEGIN replaces one.
- A list names frames in the image; putting a list back is useful only while those frames are
  there (the same +Drive, no whole-image send since). Each slot's sum is checked when the project
  is loaded: frames that changed play as silence, never as another sample; a slot whose sum is 0
  (not known yet) is not checked.
- **Not covered:** the banks B..D list (`0x6E0600..`, `0x6F0800..`, 464 sectors a copy): LIST
  gives its extent, READ reads it, there is no PUT for it yet.

### 15 LIB ENTRY: what READ needs for a library sample

| | bytes |
|---|---|
| request | `u16 k` |
| reply | `u16 k`, then entry k's 64 bytes as the +Drive holds them: `+0 u32 first sector, +4 u32 frames, +8 f32 rate, +12 u8 format, +13 u8 folder, +14 flags, +16 u32 adler-32 of the frames, +20 u32 sectors, +24 name (36), +60 check` |

An empty or unchecked entry is status 1. LIST (21) is unchanged (it carries no sector numbers).

### 102 PAGE: the library in long replies (2026-12-25)

`u8 op, u16 from` -> `u8 op, u16 next, u16 count`, then as many entries as a reply holds (1,992 bytes, link.c `RP_MAX`), the
empty ones left out. `next` is the next page's `from`, 0xFFFF after the last; `count` is all the library's samples.

| op | an entry |
|---|---|
| 0 samples | `u16 k, u32 frames, u8 folder, u8 format, u8 letters`, the whole name (35 letters at most) |
| 1 folders | `u8 folder, u8 parent` (0xFF: the top)`, u8 letters`, the whole name |

LIST (21), FOLDERS (23), TREE (31) and the names' ends (81, 82) are unchanged: a firmware without PAGE answers "unknown
command" and the host uses those. Any USB mode; no mode switch. The presets' names, machines and tags: 93 LIST
(`app/design/kit-preset-commands.md`).
The frames are `frames x 2` bytes (format 1) from the first sector; their adler-32 is the entry's.

### 103 RENAME: a sample's or a folder's name (2026-12-25)

`u8 op (0 a sample, 1 a folder), u16 k, the name` -> nothing. Status 1: no name, nothing there, an instrument's own folder (0, 1), or
a folder of that name beside it already.

### 104 USED IN: the projects that use each library sample (2026-12-25)

Little-endian. Status 4: not ready yet (the library or the identities are still being read).

| op | request | reply |
|---|---|---|
| 0 READ | `u16 from` | `u8 0, u16 next` (0xFFFF after the last)`, 16 bytes`: the projects whose samples are known (slot s: bit `s & 7` of byte `s >> 3`), then a sample each: `u16 k, 16 bytes` (the projects that use it), or `u16 k + 0x8000` alone (not looked for yet). A sample not listed is used by none of the known projects |
| 1 IDENTITY | `u16 k, u32 sum, u32 hash` | nothing. A sample's identity worked out by the host (`sample-identity.md`): raw USB blocks go to the +Drive unread, so without it the DN2 reads the sample again in the background (4 KB a pass). Status 1: no such sample, its adler-32 is not `sum`, or `hash` has bit 0 clear |

`csrc/sampler/usedin.c`: from the project slots' sidecars, in RAM only (nothing on the +Drive): all 128 slots within about
5 s of the power-on, a SAVE at once, else one slot every half second is compared with the one seen. Never "not used" for what
is not known: a project saved before sidecars existed is unknown until it is saved again. Checked by
`scripts/emu_wsidecar.py` (case alone) and `test/test_usedin.py`.

### 224 folders (2026-12-25)

INFO's folder count is 224 (it was 128); TREE, FOLDERS and PAGE go on past 127 as before. On the +Drive the folders 128..223 have
sectors of their own (`0x6FF808`: a header like `0x6FF800`'s with count 224, then 6 sectors), so the older table is unchanged and an
older firmware reads it as ever. A parent past 127 is kept as `parent - 127` (1..96) in its folder's record. A sample in a folder past 127 keeps
byte +13 = 0 (INCOMING) and has the folder in byte +14: an older firmware shows it in INCOMING and never takes its sectors for free.
Multitone's registry (`DN2F`: `0x6FF800..0x6FF804`) does not have these 7 sectors yet: its ranges are what stage 1's ERASE and the
host both compute, so the line changes together with the next stage 1 (`s1erase.c`, `emu_mt_erase.py`). Until then ERASE of SAMPLES leaves
them, and ERASE of Wishes' data clears them (those folders go; their samples stay, in INCOMING).

### The host tool

    python tools/dn2samples.py read-sector 0x600000     a sector, as hex
    python tools/dn2samples.py pool-list 7              project 7's list (128 legacy, 255 loaded now)
    python tools/dn2samples.py pool-get 7 -o folder/    list.bin (its sectors exactly), pool.json, a WAV a sample
    python tools/dn2samples.py pool-put 7 list.bin      that list back (not into the loaded project)
    python tools/dn2samples.py lib-get 12 -o kick.wav   a library sample, checked against its adler-32

WAVs are mono, 16-bit PCM (format 1) or 32-bit float (format 0), at the sample's own rate
(`rate x 48,000`). Reading is slow by design: 128 bytes a reply, about 4.5 times fewer bytes a
message than a send.

**Unverified on hardware:** the round-trip time of READ on the unit's USB MIDI (each request waits
for its reply), and whether a larger reply (a whole sector) would be safe on the stock SysEx send
path; until measured, the reply stays inside the 192-byte buffer every other reply uses.

## The transfer pause (2026-11-28, a prototype)

The User: "the unit cannot cope with transfer plus daily duties" (!CPU lit and the UI stalled while the web manager
sent samples). Every message of a transfer whose "pause engine" attribute is on (the host's default) carries **bit 15
of its u16 seq** (Multitone's `docs/protocol-7d03.md` section 1; the same on our sample link `7D 01` and on Multitone's
`7D 03`). The host counts seq in bits 0..14; our replies echo all 16 bits unchanged, and nothing of ours compares a
host's seq. There is no start or end command.

`csrc/sampler/pause.c`: `xfer_wants_pause` (called first in `link.c smp_rx`, for every SysEx from USB) reads the bit
straight from the packed body (the first pack7 head byte's `0x40`), the one place it is tested. While such a message
came within the last 2 s: TRANSFER: ENGINE PAUSED in a box over the page (never over a stock dialog), the scope and a
page key's overview closed at its start, and our UI-pass work that can wait skipped (page.c `wr_poll`: the moving
lines, the scope, the routes / DEST / list popups' redraws, the MIXER pages' meters, the wishes record's poll, the
matrix's route layout; meter.c `mtr_poll`: the CPU window, the heap walk, the load labels, the big meter). 2 s after the
last one, everything runs again and stock redraws its page. The sequencer and the audio path are left alone. Stock's
own SysEx (Elektron's protocol: presets, kits) cannot carry the bit. Gate: `xferpause` (`scripts/emu_xfer_pause.py`;
the same messages without the bit as the negative control).
