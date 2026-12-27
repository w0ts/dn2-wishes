# Live control: a USB host follows and drives the sequencer (stage 1 2026-11-23, stages 2, 4, 5 and 6 2026-11-24, stages 7, 8 and 9 2026-11-25; the notes and the playhead in real time, protocol 16, 2026-12-03)

The User's setup: jank (a separate box, the USB host and the clock) with a Launchpad X and the DN2 on a powered
hub, USB only. jank shows the DN2's sequencer on the Launchpad and, later, edits it. The User decided (2026-11-23)
that **the firmware pushes the notes the sequencer plays** (one message per UI pass, unasked), and that the mixer and
step pages are **asked for** (jank asks, the DN2 answers with that page's state).

Priorities (the User): 1. note feedback (push); 2. ERASE on/off per track; 3. STEP SET (trig, then note / vel /
len) between ticks, and set the active track; 4. later: track level, song rows, pattern map.

**Stage 1 (built):** the note push, LIVE, MIXER, STEPS, read-only. **Stage 2 (built 2026-11-24, below):** ERASE,
STEP (set / clear a trig, its note), TRACK (the active track): writes, only while live control is on. **Stage 4
(built 2026-11-24, below):** MIXER's track LEVEL, SCALE (the scale a track plays and stock's scale names), PATTERNS
(which patterns hold trigs), SONG: read-only requests, nothing pushed. **Stage 5 (built 2026-11-24, below):** PLAY
(notes on a track, as stock's keyboard plays them), MESSAGE (a text on the screen), TRACK read. **Stage 6 (built
2026-11-24, below):** SCALE SET, MIXER SET, MUTE SET through stock's own setters; SCALE reports the root and the key
mode; STEPS' `playing` byte from stock's own running test. **Stage 7 (built 2026-11-25, below):** RECORD, stock's own
live recording (on, off, read; from GRID and STEP RECORDING too, as [RECORD] + [PLAY]), and LIVE STATUS's record byte;
PLAY's notes are recorded by stock itself. **Stage 8 (built 2026-11-25, below):** CHAIN, PATTERN, TRANSPORT: chains,
pattern changes (cued or jumped) and the transport (stop, play, pause) through stock's own code, and LIVE STATUS's
sequencer part. **Stage 9 (built 2026-11-25, below):** JANK MENU (a JANK row in SETTINGS opening a page jank draws and
drives with the DN2's keys) and LINK MODE ([PLAY] / [STOP] ask jank, which starts on the bar).

Source: `csrc/livectl/live.c`, `csrc/livectl/edit.c` (stage 2), `csrc/livectl/info.c` (stage 4), `csrc/livectl/play.c`
and `csrc/livectl/msg.c` (stage 5), `csrc/livectl/set.c` (stage 6), `csrc/livectl/rec.c` (stage 7), `csrc/livectl/seq.c` (stage 8), `csrc/livectl/jank.c`, `jank.S` and `linkmode.c` (stage 9), `csrc/livectl/hooks.S`; the requests are dispatched from `csrc/sampler/link.c`
`smp_rx`; since protocol 16 (2026-12-03, `csrc/livectl/rt.c`, "Real time" below) the notes and the playhead leave
from stock's MIDI-out task with stock's own MIDI out, the rest of the pushes from `lc_poll` (`csrc/waverider/page.c`
`wr_poll`). Check: `scripts/emu_live_ctl.py`
(stage 2 `emu_live_ctl2.py`, stage 4 `emu_live_ctl4.py`, stage 5 `emu_live_ctl5.py`, stage 6 `emu_live_ctl6.py`, stage 7 `emu_live_ctl7.py`, stage 8 `emu_live_ctl8.py`, stage 9 `emu_live_ctl9.py`), gate
step `livectl`. All
addresses are stock OS 1.12. **[R]** read from the code, **[M]** measured in the emulator, **[I]** inferred (not
measured).

## When it is on

- **The push is off at power-on** and stays off until a host asks (LIVE ON). It is on only while REMOTE CONTROL
  (SETTINGS > SYSTEM > USB CONFIG) is ON and the host keeps asking: any live request (44..46, 48..54) within **10 s**
  keeps it on (44..57 since stage 6, 44..58 since stage 7, 44..61 since stage 8, 44..65 but 47 and 63 since stage 9); LIVE OFF, REMOTE CONTROL OFF, 10 s without a live request, or USB down (stage 5: not configured,
  unplugged, SysEx off) turn it off. **A unit without a host
  sends nothing**, exactly as stock. jank sends LIVE STATUS (or any other live request) at least every 5 s.
- With REMOTE CONTROL OFF only LIVE STATUS answers; every other live request answers status 7.
- MIXER, STEPS and the stage 4 requests cost nothing when not asked: they run only in the MIDI input task, when the
  request comes.

## The messages

Same framing as the test channel (`docs/guides/tools/remote-ui-protocol.md`): `F0 00 20 3C 7D 01 <pack7(body)> F7`, USB only,
big-endian, request body `u16 seq, u8 cmd, args`, reply body `u16 seq, u8 cmd | 0x80, u8 status, data`. Commands
44..61 were free (33..43 the test channel, 1..32 the sample link). A build without live control answers 44..61 with
status 2; a stage 2 build (LIVE STATUS protocol 2) answers 50..57 with status 2 and MIXER's LEVEL 255; a stage 4 build
(protocol 3) answers 53..57 with status 2 and TRACK with no argument with status 2; a stage 5 build (protocol 4)
answers 55..61 with status 2, and its SCALE reply has the names right after the 6-byte header (no root, no key mode); a
stage 6 build (protocol 5) answers 58..61 with status 2; a stage 7 build (protocol 6) answers 59..61 with status 2; a
stage 8 build (protocol 7) answers 62..65 with status 2 (62..66 were free too).

**Command numbers in use or reserved (2026-12-17):** 1..32 the sample link; 33..43 the test channel; 39 USBBOX (the
USB black box, `docs/research/coldfire/usb-stall.md`); 44..66 and 67 live control (stages 1..10; 67 PAGES); **70 ERASE ALL and 71 REMOVE FIRMWARE
belong to Multitone's shared data.** 68 and 69 are LOOP and LENGTH (stage 11), **72 is PRESET (stage 13)**, 73 GRID SPEED, 74 STEP NOTES, 75 STEP MUTE (stage 15), 76 CUE SET; 77 MOVE and 78 MOVE FOLDER (link 9); 79 STEP PUSH (pushes only);
80 the debug monitor (test channel); 81 TAILS and 82 FTAILS (the library); 83 PEEK (the +Drive's pool image); 84 LAMPS STATUS, 85 LAMP ORDER and
86 STORE PROBE (2.0); **87 USB MODE** (a host's temporary USB mode, `docs/design/system/usb-temp-mode.md`); 88 MATRIX EDIT
and 89 MATRIX NOTICE (a push; `docs/design/modulation/matrix-edit.md`); **90 WISHES EDIT and 91 WISHES NOTICE** (a push;
LIVE STATUS protocol 19, `wishes-edit.md`); 92 KIT and 93 PRESET STORE (`csrc/kitcmd`); **94 TRACK FILL** (LIVE STATUS protocol 22, below); 100 DEBUG LOG (`csrc/livectl/dbglog.c`). 95..99 and 101+ are free; check every branch before taking one (a generic FM-1 Launchpad layer was
dropped on 2026-11-26: the FM-1 hosts the Launchpad itself).

### 44 LIVE

| sub | args | |
|---|---|---|
| 0 STATUS | `u8 0` | the status below (answers with REMOTE CONTROL OFF too) |
| 1 ON | `u8 1, u8 what` | `what` bit 0 = push the notes; bit 1 jank is the DAC (protocol 15); bit 2 = push each track's playhead, 79 STEP PUSH (protocol 16); bit 3 = the host's DAC follows the cue's VOL, which the DN2 then leaves out of the USB gains (protocol 17, `docs/design/sampling/cue-usb.md` section 12); bit 4 = the host is the User's own app (protocol 18, 2026-12-17, the User: "No popup for the app"): the DN2 shows no USB note (`csrc/usbfs/usbnote.c`) for this live control, neither when it starts nor when it ends, whatever other bits come with it; everything else as any live control (the writes need it on, the lease); bit 5 = the cue pair on Overbridge (protocol 21); bit 6 = the host draws the JANK menu (protocol 23, `LC_MENU`, below: SETTINGS shows its JANK row only while it is held); other bits: status 2. `what` 0 = off. Notes still queued from an earlier session are dropped first |
| 2 OFF | `u8 2` | |

Status data (31 bytes; more with each stage, below): `u8 live protocol (1; 2 with stage 2, 3 with stage 4, 4 with
stage 5, 5 with stage 6, 6 with stage 7, 7 with stage 8; 19 with 90 WISHES EDIT; 20 today: a machine type may be 64..95, a lamp's machine on its runtime slot, which LAMPS STATUS op 4 names, the list in `csrc/livectl/live.c` LC_PROTO), u8 push on (the what bits, bit 4 the app since protocol 18), u8 seconds of lease left, u8 ring size
(64; 128 since protocol 16), u8 most notes a push (16), u32 notes made (queued by the sequencer hook), u32 notes sent, u32 notes lost (the
ring was full), u32 notes dropped (push turned off or USB down with notes queued), u32 push messages sent, u32 passes
a push waited for room in USB's ring, u16 the next push's sequence number`.

### 45 MIXER

args none → data (106 bytes): `u32 mute mask (bit t = track t+1), u32 solo mask, u8 active track (0..15), u8 16`,
then 16 × `{u8 VOL, u8 PAN, u8 DEL send, u8 REV send, u8 CHR send, u8 LEVEL}`.

- Each value is the high byte (0..127) of the sound's parameter slot (u16 at `sound + 0x14 + 2·slot`, sound =
  `kit + 52 + 1163·t`, kit = `[0x800052a0]`): VOL slot 90, PAN 89 (64 = centre), DEL 86, REV 87, CHR 88. **[R]**
  (`docs/research/coldfire/lp-research.md` Q4)
- Mute `0x80005218`, solo `0x8000521c`. **[R]** (mute measured on 1.11, `docs/research/coldfire/mute-research.md`)
- **LEVEL (stage 4; 255 before, protocol 1 and 2):** the track's LEVEL (CC 95, parameter id 10), the high byte (0..127)
  of the u16 at `kit + 0x14 + 2·t`, the same kit as the sound slots. **[R]** stock's write `0x40032a24..0x40032a2e`
  (`move.w` of the value & 0xff00 to the kit + 2·(track + 10)); **[M]** the LEVEL encoder turned in the emulator on
  track 1, then track 3: the only kit bytes written were `kit + 0x14` and `kit + 0x18` (100 → 99), by `0x40032a2e`.
  The frame ISR's copy is `0x80003af0 + 2·k` (`0x400258da`), not read here.

### 46 STEPS

args `u8 track (0..15, 255 = the active track), u8 page (0.., 255 = the page holding the playing step, page 0 when
stopped)` → data (104 bytes): `u8 track, u8 page, u8 pages, u8 length, u8 playing step (255 stopped), u8 playing
(1/0), u8 active track, u8 pattern index (0..127: bank = /16, A..H)`, then 16 × `{u16 trig flags, u8 note, u8 vel,
u8 len, u8 notes}` for steps `16·page .. 16·page + 15`.

- **`playing` (stage 6, protocol 5):** stock's own running test `0x400d86c0`, `(0x42c5b994 | 0x42c5b918) == 1`, the
  test its UI makes (`0x40055dec`, `0x4001fd52`) **[R]**. **[M]** (`emu_live_ctl6.py`): after PLAY both words are 1;
  after STOP both 0; after a MIDI START or CONTINUE (stock's handlers `0x40120cc2` / `0x40120d68`, called with
  transport receive on) both 1; after a MIDI STOP (`0x40120dfe`) both 2. Before stage 6 the byte was
  `0x42c5b918 == 1` alone. On the unit (lp4, 2026-11-24) that byte read 0 while the step bytes advanced: not reproduced
  here (0x42c5b918 was 1 in every start path tried: PLAY, MIDI START, MIDI CONTINUE) **[M]**; stock's code sets
  `0x42c5b994` to 1 first in its start (`0x400d82ec`, `0x400d7b76`) and `0x42c5b918` after (or, with a count-in, at the
  end of it, `0x400d9e04`) **[R]**, so the new test also counts a start whose `0x42c5b918` is not 1 yet. **To check on
  the unit** with jank as the clock.

- Status 2: a track over 15, or a page at or past `pages` (`pages` = length / 16, rounded up).
- `length`: the pattern's (`P + 0x1dd54`), or the track's own (`P + 1701 t + 0x48c`) when the pattern is in
  per-track mode (`P + 0x1dd59` = 1), the same test the sequencer makes (`0x400d9130`). **[R]**
- `trig flags`: the step's u16 as stock keeps it (`P + 1701 t + 2 s`). Bit 0 = a trig; a note trig placed by stock
  reads `0x0381`, a lock trig `0x7801` (`docs/design/modulation/slides.md`, measured). The other bits are passed raw. **[R]**
- `note, vel, len`: the step's first note entry (`P + 0x6a50 + 6·idx`, idx = s16 at `P + 0x12a50 + 256 t + 2 s`;
  bytes +2 note, +3 velocity, +4 length); a velocity or length below 0 is the track's default (`+0x480`, `+0x481`);
  no entry: the track's NOTE / VEL / LEN (`+0x485`, `+0x480`, `+0x481`). `notes`: how many entries the step's chord
  has (0: none, the track's defaults). A step with no trig still reports the defaults; jank shows flags bit 0. **[R]**
  [M] by the check (written values read back).
- `len` is stock's length code (0..127, as the LEN parameter stores it), not converted to steps **[I]**: the mapping
  code to steps is not read.
- `playing step`: byte `0x42c5b964 + t`, the step the sequencer's tick hands to the note builders, while `playing` is 1
  (else 255). **[R]**, see "Timing" for what it is relative to the sound.

### 47 the note push (DN2 → host, never a request)

    F0 00 20 3C 7D 01 <pack7( u16 push seq, u8 0xAF, u8 0, u8 n, u16 lost, n x {u8 track, u8 step, u8 note,
                                                                         u8 velocity, u8 length, u8 flags} )> F7

- It has the reply's shape: `cmd | 0x80` = 0xAF, status 0. `push seq` counts pushes from power-on (wraps at 65,536);
  it is not a host's seq. A host request 47 gets status 2.
- `n` 1..16 notes, in the order the sequencer made them (by step, then track 1..16, then the chord's order).
- `lost`: notes lost or dropped since power-on (low 16 bits): if it moved between two pushes, notes are missing.
- `track` 0..15, `step` 0..127 (the track's step), `note` (MIDI note number as stored in the step, before the
  track's transpose and the keyboard's scale **[I]**, see below), `velocity` 1..127, `length` stock's code.
- **The `length` code in steps [R], documentation only (not measured):** stock's LEN names, one per code at
  `0x402a1488` (drawn by `0x400cc418`), read as sixteenth-note steps: codes 0..14 → 0.125 + c/16 (".125" .. "1/16"
  = 1 step), 15..30 → 1 + (c − 14)/16 (.. "1/8" = 2), 31..46 → 2 + (c − 30)/8 (.. "1/4" = 4), 47..62 → 4 + (c − 46)/4
  (.. "1/2" = 8), 63..78 → 8 + (c − 62)/2 (.. 16), 79..94 → 16 + (c − 78) (.. 32), 95..110 → 32 + 2(c − 94)
  (.. 64), 111..126 → 64 + 4(c − 110) (.. 128), 127 "INF" (held until the next note **[I]**). The code the
  sequencer turns into ticks (and whether a track's speed scales it) is not read: a pad lit for that many steps at
  the track's speed is the best reading today **[I]**.
- `flags`: bit 0 a MIDI track, bit 1 from `0x400d907a` (the first step at PLAY, a pattern's start, a preview; not
  the tick), bit 2 a chord's second or later note, bit 3 the trig has no note entry (the track's NOTE / VEL / LEN).
- At most 16 notes and 103 bytes before packing, 125 bytes on the wire: one `SYSEX_SEND` chunk (it splits at 144),
  so another task's message never lands inside a push.
- **Since protocol 16 (2026-12-03)** the format is unchanged, but a note is pushed when it **sounds**: in stock's
  MIDI-out task's pass for the audio ISR call that releases it (the same pass that sends a MIDI track's note-on), no
  longer when the tick builds it, one step earlier ("Real time" below). Flag bit 1 (the start record) is unchanged.

### 79 STEP PUSH, each track's playhead (DN2 → host, protocol 16, with LIVE ON bit 2)

    F0 00 20 3C 7D 01 <pack7( u16 push seq, u8 0xCF, u8 0, u16 mask, k x {u8 step} )> F7

- The reply's shape (`cmd | 0x80` = 0xCF, status 0), the same push seq as 47. `mask` bit t: track t's step changed;
  one byte per set bit, tracks in order: the track's **playing** step (0..127, the step of the page STEPS reports, as
  STEPS' `playing step` maps it) at the moment it starts to sound, **every step, with a note or not**.
- Sent in the same MIDI-out pass as the notes of that step, before them (47 follows in the same pass). PLAY's
  first step (the start step STOP built) is pushed at PLAY's first audio ISR call with notes.
- A host request 79 gets status 2. LIVE ON without bit 2 sends none (an older jank: notes only, as before).

## Hook points (OS 1.12) [R], their guards in `coldfire.py` `LC_GUARDS`

The sequencer is the timer ISR `0x400d99de` (vector 121). For each track at a step it calls a note builder: the
voice builder `0x400d87b8` (audio track) or the MIDI builder `0x400d8cbe` (kit `+0x5cda` bit t set), with seven
arguments `(track, pattern, kit, step, record or 0, out, out)`. A builder returns 0 (nothing played: no trig, a
condition or probability that failed, a muted path) or the record it filled. Both call sites of each builder end in
one place, where the result is tested:

| site | stock (replayed by the shim) | shim | reached from |
|---|---|---|---|
| `0x400da0b8` | `move.l %d0,%d5 ; lea 28(%sp),%sp` (then `beq.s` at `0x400da0be`) | `lc_tick` | the tick ISR: `0x400da098` voice, `0x400da0b4` MIDI |
| `0x400d9236` | `lea 28(%sp),%sp ; tst.l %d0` (then `beq.s` at `0x400d923c`) | `lc_start` | `0x400d907a`: `0x400d91ea` voice, `0x400d9232` MIDI |
| `0x400da184` (protocol 16) | `jsr 0x40138e3c` (the tick queues the record at its time; the call is redirected) | `lc_ins` | the tick ISR, every record it queues |
| `0x40026f26` (protocol 16) | `tst.l -180(%fp) ; beq.s 0x40026f68` (stock posts its MIDI-out message or not) | `lc_isr` | the audio ISR, after its release loop |
| `0x4012ac98` (protocol 16) | `pea 0x445ff870` (the MIDI-out task's loop head, before its wait) | `lc_mout` | stock's MIDI-out task, after each pass |

`0x400d907a` builds each track's **start record** into the track's own state block (`0x444694c4 + 108 t`), ahead
of time: at STOP for the next PLAY **[M]** (the emulator: 16 calls right after STOP, none at PLAY; the first step
after PLAY is not the tick's, the tick's first call is the second step), at a pattern switch (`0x400d93a6`,
`0x400d9402`) and from the UI (`0x4003d810` .. `0x4006c7ca`, previews **[I]**). It can run in a task, so the ring
write masks interrupts.

So the two sites are treated differently:

- `lc_tick` (the tick: these notes play now): `lc_on` clear or d0 = 0 → the replayed instructions only. Else d0, d1,
  a0, a1 saved, `lc_note(record, &arguments, 0)`, restored, then the replay (the flags `beq.s` reads are set by the
  replayed instruction, after the call).
- `lc_start` (rare: STOP, a switch, an edit): always `lc_note(record, &arguments, 1)`, push on or off. The notes of
  the record (none if it made nothing) are **kept per track** in our RAM, replacing that track's earlier ones, and go
  to the ring when the sequencer plays them: before the next tick note, or at the first UI pass that sees it
  playing (stage 6: stock's running test, as STEPS' `playing`; before: `0x42c5b918` = 1), whichever comes first. With the push off they are only kept (nothing is sent), so a
  host that connects while the unit is stopped still gets PLAY's first step. They carry flag bit 1. A start record
  built during play (a pattern switch) is pushed up to a step before its notes play **[I]**.

What `lc_note` reads [R]:

- voice record: `+32` the step's first note entry (`0x400d8b9e`), `+38/+39/+40` note, velocity, length when it has
  none (`0x400d8b72..`);
- MIDI: the node's `+24` is the MIDI record (`0x400d8f9c`), its `+24` the first entry (`0x400d9056`), `+38..` the
  same defaults;
- the chord's next entry: s16 at `P + 0x13a50 + 2·idx`, up to 8 notes.

The entry is the one stock's own consumers read (the MIDI task `0x4012b420..`, the voice path `0x400d8a46`), so the
pushed note is the step's stored note. What the sound finally plays may differ: the track's transpose and in-key
offset are added later by the voice / MIDI path **[I]** (`docs/research/coldfire/lp-research.md` Q3: the MIDI task adds
`0x446173c4[0x39e + t]`); a NOTE p-lock on the step is not in the entry **[I]**.

## Timing

**Since protocol 16 (2026-12-03, `csrc/livectl/rt.c`): the notes and the playhead leave with stock's own MIDI out**
(the User: "this is midi it should be sent like midi, tight"; "the notes played, the playhead, they are not 'ui'
updates"; "notes, playhead, must be tight"). Everything else (the mixer and step pages, ERASE and mute state, knobs,
LIVE STATUS, cue, MESSAGE, the JANK page's pushes 63 / 64 / 66) stays on the UI pass or request-reply.

How stock sends MIDI out (OS 1.12) **[R]**, **[M]** where said:

- The tick ISR builds each track's step **one step ahead** of the sound **[M]** (a record built at period 290 is
  released at 564; at 81 BPM a step is 278 periods) and queues its records with their due time
  (`0x40138e3c(record, time)`, called at `0x400da184`). A track's step change is a type-9 record due at
  `(d4 - 1) x 900000 + 0x42c4f900` (`0x400da054`); its notes at that time plus their micro timing.
- The audio ISR (1,500 a second) releases what is due (`time - now < 0`, `0x40026efa`; each record dispatched at
  `0x40026186`) and, when it released MIDI-out work, posts a **type-1 message** (its `now` at +8, the list at +16;
  `0x40026f2c`) to stock's **MIDI-out task** (prio 8, TCB `0x46679e7c`, queue `0x445ff870`). That task's pass sends
  the MIDI bytes (`0x4012a36c`: DIN and USB) and waits again (`0x4012ac98`). The same ISR call may post a type-3
  message first (same `now`); the note-ons go with the type 1.
- The MIDI clock is sent from the tick ISR itself (`0x4012343e`), not by that task.
- STEPS' `playing step` (`0x42c5b964 + t`) is the step the tick builds: one step ahead of the sound.

What the build does (hooks in "Hook points"):

- `lc_tick` (`lc_built`): at each track's step start, the step change (due as stock's type-9 record) and the built
  record's notes are **staged** with live control on; `lc_ins` (`lc_due`) gives the notes the record's own queue time.
- `lc_isr` (`lc_rt_isr`, in the audio ISR right after stock's release loop): what is due at the ISR's `now` moves to
  the ready ring (notes, 128) or the per-track playhead slots, tagged with `now`. If stock posts nothing in that call,
  one type-1 message of our own is posted (no list: the task only flushes), so the task still runs its pass then.
- `lc_mout` (`lc_rt_mout`, in the MIDI-out task at its loop head, after a type-1 pass): everything ready whose tag is
  that message's `now` (or older) is sent: one 79 STEP PUSH (tracks whose playhead moved), then the notes as 47
  pushes (16 a message). **So a step's notes and playhead leave in the very pass that sends stock's note-on for that
  step**, at the moment it sounds (no longer a step early), whatever the UI does.
- Held only when a message of ours is still in stock's sender (`ubx_send_at`: a lower-priority task's reply or push
  between two 144-byte chunks; no interleaving) or USB is not up / has no room (`lc_waits`, as before): then it goes
  when that message ends (`lc_rt_kick`, from `link.c` after its reply) or at the next pass, counted in `lc_rt_late`.
  A send that finds another one running (a lower-priority task's, preempted) leaves its work to it, which goes on to
  the newest pass's `now` as soon as it runs again. The UI pass (`lc_poll`) sends only what waited 100 ms (the
  MIDI-out task never ran: stock's shutdown path `0x4058f54c` skips its post) or what is held.
- A record still queued when STOP is pressed (built a step ahead) stays in stock's queue and is released after the
  next PLAY at its own time **[M]** (the emulator: 277 periods after the second PLAY); the staged notes stay too and go
  with that release. PLAY's first step (the start record STOP built) is pushed with its notes at PLAY's first audio
  ISR call.

Measured (`scripts/emu_live_rt.py`, the coupled emulator in faithful timing, stock's MIDI-out task running by itself
in the UI slice and observed; track 1 a MIDI track on channel 1 so stock sends real note-ons, track 3 an audio
track; emu_live_ctl's plan, 81 BPM, two loops of 16 steps; `--load ui`: a knob turn every 8 periods and a page change,
a full redraw, every 60) **[M]**:

| build | load | notes vs stock's note-on (MIDI track) | notes vs their release (audio track) | playhead vs stock's type-9 release |
|---|---|---|---|---|
| control, main 3226d999 (UI pass) | none | -8 / -6 / -6 passes; -182 / -174 / -156 ms (n 12) | -7 / -6.5 / -5 passes; -182 / -173 / -153 ms (n 4) | no playhead push (STEPS: one step ahead) |
| control, main 3226d999 (UI pass) | UI | -13 / -6 / -6 passes; -188 / -183 / -159 ms (n 12) | -7 / -6.5 / -5 passes; -183 / -172 / -153 ms (n 4) | none |
| protocol 16 | none | **0 / 0 / 0 passes**; 0 / 0 / 0.67 ms (n 12) | **0 / 0 / 0 passes**; 0 / 0 / 0 ms (n 4) | **0 / 0 / 0 passes**; 0 / 0 / 0.67 ms (n 512) |
| protocol 16 | UI | **0 / 0 / 0 passes**; 0 / 0 / 0.67 ms (n 12) | **0 / 0 / 0 passes**; 0 / 0 / 0.67 ms (n 4) | **0 / 0 / 0 passes**; 0 / 0 / 0.67 ms (n 512) |

(min / median / max; a negative gap: the push left before the sound.) The control pushed every note about one step
(185 ms at 81 BPM) **before** it sounded, at the UI pass after the tick built it. Protocol 16: every note and every
step change in stock's own pass for that moment, with and without UI load; nothing late, lost or overwritten
(`lc_rt_late` 0, `lc_lost` 0, `lc_rt_over` 0), every track's playhead every step in order. The ms are the
emulator's frames (0.67 ms each): a pass that runs in the frame after its ISR shows 0.67 ms. On the emulator the
task runs when the UI slice yields (post to pass 0..15 periods, median 1 to 2, the same for stock's note-on and ours);
on the unit the prio-8 task runs as soon as the audio ISR returns **[I]**.

**Not measured, so not claimed:** the hold case (a reply of ours split into two chunks at the very moment a step
sounds) never happened in these runs; when it happens the step leaves right after that reply's last chunk (`lc_rt_kick`),
at most one 144-byte chunk later **[I]**. USB itself is stubbed (the messages are captured at `SYSEX_SEND`).

## Cost (ColdFire)

**Protocol 16 (2026-12-03, `scripts/emu_live_rt.py`)** **[M]**: every instruction executed in `live.o`, `rt.o` and
`hooks.S`, by context; emu_live_ctl's plan with track 1 a MIDI track, 81 BPM, 9,522 audio frames (6.3 s), 544 step
changes and 17 notes pushed in 47 messages, LIVE ON 5 (notes and playhead). % of the CPU = instructions / the cycles
of the time run at 264 MHz, one instruction a cycle **[I]** (as below):

| where | instructions | per unit | % of the CPU |
|---|---|---|---|
| audio ISR (`lc_isr`, `lc_rt_isr`: the release test, the moves, our own post) | 598,213 | 63 an audio frame | 0.036 |
| tick ISR (`lc_tick`, `lc_built`, `lc_ins`, `lc_due`: staging each track's step and notes) | 77,579 | 143 a track's step | 0.005 |
| MIDI-out task (`lc_mout`, `lc_rt_mout`: build, pack; stock's `SYSEX_SEND` stubbed, not counted) | 49,638 | about 1,060 a message | 0.003 |
| UI pass (`lc_poll`: the stale test, the stage-9 pushes) and requests | 28,744 | | 0.002 |
| **all** | **754,174** | | **0.045** |

The UI load (`--load ui`) changes only the UI pass's share (41,658, 0.0025 %). The control (main 3226d999, notes
only, from the UI pass) spent 28,611 in the same run (0.002 %). **Push off** (`lc_on` 0): `lc_isr` 5 instructions an
audio frame (`tst.b`, `beq`, and stock's own test it replays: `tst.l`, `beq`, `jmp`), `lc_mout` 4 a MIDI-out pass,
`lc_ins` 3 a queued record, `lc_tick` 5 a builder call: about 7,500 instructions a second, 0.003 % of the CPU
(`emu_live_ctl.py --push off`: 3,894 in the tick ISR, 1,116 in the MIDI-out task over 10,560 frames). The frame
the ColdFire hands the DSP is identical push on and off, and the sequencer's builder calls identical to stock's (the
gate's `livectl` comparison).

Before protocol 16, counted in the emulator (`emu_live_ctl.py`: every instruction executed inside `live.o` and
`hooks.S`, by context; the pattern above, 81 BPM, 784 builder calls) **[M]**:

- **Push off:** 5 instructions per builder call (`tst.b`, `beq`, the two replayed, the `jmp`): 80 a sequencer entry
  for 16 tracks, nothing written. The tick's code is otherwise stock's.
- **Push on:** about 196 instructions per pushed note on average (4,710 more than push off for 24 notes, the kept
  start-record notes included); the worst sequencer entry 438 (a three-note chord with the other 15 tracks' calls).
  At one instruction a cycle and 264 MHz **[I]**, 438 instructions are about 1.7 us, 0.25 % of one audio frame
  (667 us).
- **STOP (UI task):** the 16 start records' notes kept: up to ~960 instructions, once a STOP.
- **UI pass:** `lc_poll` with nothing queued: about 15 instructions; a pass that sends a push: at most 974 (build,
  pack; stock's `SYSEX_SEND` not counted: stubbed in the emulator; one chunk, about 42 USB packets).
- **Requests:** about 400 instructions each on average (STEPS the longest), in the MIDI task.
- **Bound:** at most one push a UI pass, 16 notes a push: ~480 notes/s at 30 passes/s. The ring holds 64 notes;
  a busy pattern (16 tracks × a chord every sixteenth at 300 BPM = 320 notes/s) fits.
- **USB ring:** a push is sent only while stock's USB ring has room for it plus 1,024 bytes kept for stock's own
  senders (`0x4058f224` queued + the push's packets ≤ 4,091 − 1,024), and never in the case where stock's sender
  waits for the ring to wrap. Else it waits for the next pass (counted in LIVE STATUS); the ring overflowing counts
  the lost notes. **Not airtight [I]:** a higher-priority sender (the MIDI task, prio 7/8) can fill the USB ring
  between the check and the send; the sender then waits for the host to read, as it does for stock's own messages.

## What the check covers (`scripts/emu_live_ctl.py`, gate step `livectl`)

From the stock-booted snapshot (`ui1200M`), the build installed, the ColdFire alone on the coupled emulator (the UI,
the audio ISR, the sequencer's own timer ISR at the tempo's rate). Track 1: steps 1, 5, 9 (a three-note chord), 13
with note entries; track 3: steps 3 and 11 with no entry (the track's NOTE / VEL / LEN 48 / 110 / 6); every other
trig of the pattern cleared; 16 steps. LIVE ON, PLAY, half a loop, STOP, PLAY, two and a half loops:

- push on: every note the sequencer made is pushed once, exactly (track, step, note, velocity, length, flags), in
  its order; PLAY's first step from the start record STOP built; nothing lost; LIVE STATUS's counters equal what was
  captured; LIVE OFF turns it off. STEPS (tracks 1 and 3, a page past the length) and MIXER read back RAM;
- push never asked: not one message;
- the stock image, same snapshot, same keys: the sequencer's 784 builder calls (track, step, record made, first
  note entry) identical with the push on, off and on stock; every period's ColdFire frame identical push on / off.

Protocol 16 (`scripts/emu_live_rt.py`, runs `rt` and `rtload` of the same step): track 1 made a MIDI track; every
pushed note in stock's note-on pass, every audio-track note in the pass of its release, every track's playhead each
step in the pass of stock's type-9 release (gap 0 passes, min = max), with the UI idle and loaded; nothing late, lost
or overwritten; LIVE STATUS protocol 16.

Not covered there: MIDI tracks in `emu_live_ctl.py` (the snapshot's project has none; `emu_live_rt.py` makes one), USB itself (stock's
sender is stubbed: the messages are captured at `SYSEX_SEND`), the 10 s lease running out (the check renews it),
the USB ring's room test with a real queue.

## Failure behaviour

| case | behaviour |
|---|---|
| no host, REMOTE CONTROL ON | push off (never asked): nothing sent, nothing queued |
| host stops asking (unplugged, crashed) | 10 s later the push turns off by itself; queued notes dropped |
| USB not configured (`0xfc0b01c4` = 0) or SysEx off (`0x446488d0` = 0); or `0x4058f220` != 1 for over a second (2026-12-01: stock's watchdog sets it 0 whenever the host pauses reading IN 50 ms and back to 1 when it polls; that alone ended live control, jank's "NOT CONNECTED"; now the pushes wait meanwhile; `emu_usb_stall.py` part `lease`) | live control ends at the next UI pass (stage 5; before: the queued notes were dropped and the push stayed on until the lease ran out): queued notes dropped, counted, ERASE off, PLAY's notes ended |
| host stops reading, USB still up | the push waits while the USB ring is over its budget; the 64-note ring (128 since protocol 16) fills, further notes are counted lost; the sequencer never waits |
| ring full in the ISR | the note is counted lost; nothing waits |
| REMOTE CONTROL turned OFF | the push turns off at the next UI pass; requests answer 7 (LIVE STATUS still answers) |
| live control ends with PLAY notes held (any of the above, or LIVE OFF) | the next UI pass sends stock's note off for every one (stage 5) |

## Stage 2: ERASE, STEP, TRACK (built 2026-11-24, `csrc/livectl/edit.c`)

Every write needs live control on (REMOTE CONTROL ON and the host's lease: LIVE ON, then a live request at least every
10 s); else status 4 (status 7 with REMOTE CONTROL OFF, as every live request). LIVE OFF, the lease running out or
REMOTE CONTROL OFF turn ERASE off and drop the writes not yet applied. LIVE STATUS is protocol 2 (53 bytes, below).

### 44 LIVE sub 3: ERASE

`u8 3, u16 tracks` (bit t: erase on for track t; 0 = all off) → LIVE STATUS. Kept in RAM only (off at power-on).

**"Erased" means deleted (the User, 2026-11-23).** The hook runs in the sequencer's tick ISR **before the note
builder reads the step** (`0x400da036`, `hooks.S lc_pre`; `%d2` the track, `%d5` the pattern the builder is handed,
`%d7` the step byte `0x42c5b964 + t`) **[R]**. For a track whose bit is set and a step with a trig (bit 0), the step's
trig bits are cleared as stock's trig removal clears them (bit 0 and `0x7800`; a note trig `0x0381` reads `0x0380`
after, as stock leaves it) **[M]**, so the builder finds no trig and builds nothing on that very pass: the step never
sounds and is not pushed. The step's note entries are not freed in the ISR (the pool's allocation map, `P + 0x17a50`,
1 = free, belongs to the UI task) **[M]**: the step is queued (64 places) and the next UI pass runs **stock's own trig
removal** on it (`0x40054850(track object, step, 0)`, what GRID RECORDING's [TRIG] calls) **[M]**, which frees the
entries, the chord's and the step's locks, and tells undo and the views. A step whose trig was placed back meanwhile
is left alone. The check: after ERASE the pattern (whole, pool map included) is byte for byte the pattern stock's
toggle leaves when the same trigs are removed by hand.

- The track object: `app + 17428 + 2388 · (the UI's pattern index) + 0x70 + 132 · t` (`0x4003efa8`, `0x4003b2ea`)
  **[R]**, its `+16` the track's data (`pattern + 1701 t`) **[M]**. Used only when that `+16` is the erased pattern's
  track; otherwise (the UI shows another pattern) the clean-up is skipped and counted: the step stays deleted (no
  trig), its entries stay taken until the pattern is cleared or reloaded.
- **Not erased: PLAY's first step.** It is played from the start record built at STOP (`0x400d907a`), not by the
  tick; the tick erases it on the next pass. **[M]** (stage 1's measurement). Decision for the User if it matters.

### 48 STEP

`u8 track, u8 step, u8 op, u8 note, u8 vel, u8 len` → data `u8 track, u8 step, u8 op, u8 writes waiting`.

- op 0 clear (the trig removed), 1 set a trig (stock places it with its default entry), 2 set a note: the trig placed
  if there is none, then the step's first note entry gets `note` (0..127), `vel` (1..127, 255 = the track's VEL),
  `len` (0..127 stock's length code, 255 = the track's LEN). Status 2: a track over 15, a step over 127, an op over
  2, a note over 127, a velocity 0 or over 127 (not 255), a length over 127 (not 255); status 5: 16 writes already
  waiting.
- Queued by the MIDI task; the UI task applies them at its next pass, **between two ticks**, through stock's trig
  toggle `0x40054850` (allocates the entry, sets the trig bits `0x0381`, tells undo and the views); the entry's three
  bytes written with interrupts masked. A write whose step is past the track's length, or whose track is not in the
  UI's pattern, is refused at that pass (counted in LIVE STATUS). The check: the pattern written through STEP is
  byte for byte the pattern stock's toggle and the same entry bytes make. Read STEPS (46) to see the result.

### 49 TRACK

`u8 track` (0..15) → data `u8 track`. The UI task selects it at its next pass through stock's select
`0x400717f8(track)`, what [TRK] + [TRIG n] calls (the active track at `0x42432a6c`, the screen, the track's popup)
**[M]**. The check: the active track after it is the one asked, as after stock's select.

### LIVE STATUS, protocol 2

The 31 bytes of protocol 1, then `u16 erase mask, u32 steps erased (in the tick), u32 erased steps cleared by stock's
trig removal, u32 erased steps not cleared (queue full, another pattern shown, a trig placed back), u32 STEP / TRACK
writes applied, u32 STEP writes refused (at the UI pass, or dropped by LIVE OFF)`.

### Cost (ColdFire) [M], `scripts/emu_live_ctl2.py`

- **ERASE off:** 3 instructions more per track per tick (`tst.w`, `beq`, `jmp`; the kit load replayed), about 48 a
  sequencer entry for 16 tracks.
- **ERASE on:** about 18 in the shim and 10 (a track not erased) to about 40 (a step erased) in `lc_erase`, per track
  per tick: at most about 930 instructions a sequencer entry with 16 tracks erasing, about 3.5 us at 264 MHz **[I]**,
  0.5 % of an audio frame. The clean-up: our part at most ~620 instructions a UI pass, plus stock's trig removal per
  erased step (what a [TRIG] press costs).
- **No host:** `lc_edit_poll` is two tests a UI pass.

### What the gate checks (`livectl`, `scripts/emu_live_ctl2.py`, runs `edit` and `editref`)

Build: a write before LIVE ON refused (4); malformed STEPs refused (2); the pattern written through STEP; TRACK to
track 3 and back; PLAY a loop; ERASE track 1: each of its four trig steps the tick reaches afterwards builds no record
and is not pushed, track 3 plays on; LIVE STATUS 4 erased, 4 cleared, 0 skipped, 8 writes, 0 refused; LIVE OFF turns
ERASE off. Stock image: the same writes through stock's toggle and select, the same PLAY, the four trigs removed by
hand. The pattern's hash after the clean-up, after the writes and at the end must be equal. The stage-1 runs (push
on, off, stock) are the control: the sequencer's builder calls and the ColdFire frame unchanged with the new hook.

Not covered: MIDI tracks (path [R] only), a pattern switch while erasing (skipped clean-up, [R]), the 10 s lease,
the TRACE log of writes (not done: the test channel is a test-build feature).

## Stage 4: LEVEL, SCALE, PATTERNS, SONG (built 2026-11-24, `csrc/livectl/info.c`)

Read-only requests in the style of MIXER and STEPS: answered in the MIDI input task when asked (REMOTE CONTROL ON; each
keeps the lease like any live request), nothing pushed, nothing run when not asked. LIVE STATUS reports protocol 3.
MIXER's LEVEL byte is filled (above). jank's order: Note (SCALE), Step, Mixer (LEVEL), Session / song (PATTERNS, SONG).

### 50 SCALE

`u8 track (0..15, 255 = the active track), u8 first name (0..35), u8 kind (0 long names, 1 short)` (missing bytes:
255, 0, 0) → data `u8 track, u8 scale, u8 per track, u8 names (36), u8 first, u8 n`, **then (stage 6, LIVE STATUS
protocol 5) `u8 root` (data[6]), `u8 key mode` (data[7])**, then n × `{u8 length, chars}` from data[8] (ASCII, no
terminator), as many names from `first` as fit in 98 bytes (100 before stage 6, with the names from data[6]): the long
names take 5 replies, the short names 2 [M]; the host asks again from `first + n` until 36. Status 2: a track over 15,
`first` over 35, `kind` over 1. A host reads data[6..7] only when LIVE STATUS reports protocol 5 or more (jank's rule).
jank polls `track 255, first 35, kind 1` every second (the header, root, key mode and one short name, 14 bytes).

- `scale`: the name index (0..35) of the scale the track plays now, in stock's list: **0 = Chromatic** (stock's "no
  scale", the byte -1), 1 = Ionian (Maj) .. 35 = Locr. bb3 bb7. **Stock names scale value v by entry v + 1**: [R] the
  KEYBOARD SETUP page `0x400233f6` and the keyboard title `0x4005e0aa` call the name getter with the value + 1;
  [M] the page opened in the emulator ([FUNC] + [KEYBOARD]) with the scale byte at -1, 0, 1, 5, 33, 34 drew names 0, 1,
  2, 6, 34, 35 (stock's short-name getter `0x40150376` hooked). So the getter's clamp 0..34 and the 36 names agree:
  the first name is the "none" value, none is unused.
- `per track`: 1 when the pattern keeps a scale per track (pattern settings `P + 0x1dd61` bit 2), then the value is
  the s8 at the track's `P + 1701·t + 0x492`; 0: the pattern's, s8 at `P + 0x1dd5d`. Below 0 counts as -1, over 34 as
  34, as stock's getters (`0x40050744`, `0x4003aa0a`, the choice `0x4003bdb2` / `0x4003ac0c`) **[R]**, [M] by the check
  (both modes, an out-of-range byte included). P is the playing pattern, as STEPS.
- The names: stock's own getters `0x40150386` (long, table `0x402a1368`) and `0x40150376` (short, `0x402a13f8`),
  called by index **[R]**; [M] equal to stock's strings in the check.
- **`root` (stage 6):** 0..11, the semitone (0 = C), not a MIDI note. Pattern settings `P + 0x1dd61` bit 1 set: the
  track's `+0x494` (stock's setter `0x4005099c` stores the root there mod 12 and its octave, note / 12, at `+0x491`),
  else the pattern's `P + 0x1dd5f` (stored mod 12 by `0x4003af50`) **[R]**; **[M]** the page's ROOT encoder (F) turned
  in both modes: those bytes move, and SCALE's root equals stock's root getter `0x4003bce2` for the active track. The
  octave is not reported.
- **`key mode` (stage 6):** the page's field E: 0 none, 1 Folded, 2 Ch.Root, 3 Ch.Center, 4 Ch.Spread, 5 Chord Memory
  (stock's names, table `0x401dfec4`; entry 0 is an empty string) **[R]**. Bit 0 of `P + 0x1dd61` set: the track's
  `+0x493`, else the pattern's `P + 0x1dd5e` **[R]** (`0x4003bc16`, `0x4005062c`, `0x4003aea8`); **[M]** encoder E
  turned in both modes moves those bytes (the snapshot's value 1 → 2), and SCALE's key mode equals stock's getter
  `0x4003bc16` for the active track. Passed raw (a byte outside 0..5 is reported as it is).
- Not reported: the intervals of each scale (stock's table `0x4020e358`, 35 × 8 u32, read on the jank side).

### 51 PATTERNS

`u8 bank (0..7, 255 = the playing pattern's bank)` → data `u8 bank, u8 playing pattern (0..127), u16 mask` (bit k:
pattern `16·bank + k` holds a trig: A01 = bank 0 bit 0). Status 2: a bank over 7 (not 255).

- "Holds a trig" is **stock's own test** `0x4003b3fa` (pattern data → 1 when none of its 16 tracks has one), called
  for each of the 16 patterns: a track holds one when a step's u16 flags have bit 0 (over its 128 steps), or, when its
  `+0x498` is set, when one of its s16 at `+0x4a4 + 2·s` is 0 or more (`0x40050ab4`) **[R]**. The same function stock's
  own pattern-empty checks call (`0x4003b3b8` per pattern model, `0x4003e54c`).
- The 128 patterns are all in RAM, at `0x4121998c + 122,478·n` **[M]** (each block's own index word `+0x1de6a` is n;
  the project of the snapshot holds trigs in A01..B16 and H16, read in RAM and by stock's test alike).
- Cost **[M]**: a bank of 16 patterns with no trig (every track's 128 steps read) 201,360 instructions (about 0.8 ms at
  264 MHz **[I]**), in the MIDI task; a bank whose patterns hold trigs early ~800. So one bank a request: a whole map is
  8 requests, and jank asks for it when it opens its session view, not every pass.

### 52 SONG

`u8 song (0..15 = stock's songs 1..16, 255 = the selected song), u8 first row (0..98)` → data `u8 song, u8 song mode
(1: the sequencer plays the song), u8 rows (0..99), u8 row now (255 none), u8 passes (how many times the row now has
already played), u8 cued row (255 none), u8 end (0 LOOP, 1 STOP), u8 tempo per song (1) or per row (0), u16 song tempo
(BPM × 120), u8 first, u8 n`, then n × 9 bytes `{u8 pattern (0..127), u8 repeats (the row plays repeats + 1 times),
u8 label, u16 tempo (BPM × 120), u16 mute mask (bit t: track t+1 muted), u16 length (steps; 0 and 1: the pattern's
own)}`, up to 10 rows a reply (99 rows: 10 requests). Status 2: a song over 15 (not 255), a first row over 98.

Where it is read:

| what | where | |
|---|---|---|
| song s's rows | `L = 0x423ff4eb + 3,694·s` (the array's block s + 1; block 0 at `0x423fe67d` has no song object): row r at `L + 16 + 37·r`, `u32 L + 3679` rows (at most 99) | [R] loader `0x400debce`, getters `0x40049fe2..`; [M] stock's song object s (App + 323,092 + 84·s) returns this L (s = 0, 2, 15) |
| row +0 u32 pattern, +4 u32 repeats (0..31), +9 u32 tempo (BPM × 120, 3600..36000), +13 u16 mutes, +15 u32 length | | [R] setters `0x4004ad10`, `0x4004a05a`, `0x4004a4c0`, `0x4004a10a`; [M] below |
| row +8 u8 label: 0 none, 1 the pattern's name, 2.. INTRO, OUTRO, BRIDGE, CHORUS, VERSE, SOLO, FILL, RISE, PEAK, DROP, BREAK, JAM, NOISE, FX, FADE, MISC, TEST, PAUSE, OTHER (`0x4028c56c`) | | [R] the editor's draw `0x4007dd22` |
| song + 3687 s8 END (-1 LOOP, -2 STOP), + 3688 u32 the song's tempo, + 3693 u8 tempo PER SONG | | [R] `0x4007dc56`, `0x40136e68`, `0x4004a536` |
| the selected song | u32 `0x42432a8d` (project settings + 44, 0..15) | [R] `0x4004743a` |
| song mode | the sequencer's provider u32 `0x42c5bac0` is the song player's `0x402a131c` | [R] `0x4013715e`; [M] stock's mode setter `0x40047320(settings, 1)` puts it there, `(…, 0)` takes it away |
| the player | u32 `0x4463fcfc` the song it is in (L), s32 `0x4463fd04` its row, `0x4463fd08` the cued row, `0x4463fd10` the row's passes so far | [R] `0x40136d9c..0x4013732c`; [M] below |

Row now, passes and cued row are reported only while song mode is on and the player is in the song asked; else 255, 0,
255. Not reported: each row's 16 transposes (`+19..+34`, s8; no reader in the player was found [R], so they may be
stored only), its swing (`+35`), the song's name, the song position (bar:beat).

**[M], the check:** 12 rows made in song 3 by stock's own insert (`0x4004ade8`) and setters, read back in two
replies equal to stock's getters and the row's bytes. Then song 1, three rows of 16 steps (pattern 2 with repeats 1,
pattern 5 at 150 BPM, pattern 9), song mode on by stock's setter, PLAY: at every 10 periods SONG's row and passes equal
the player's; the sequencer played row 0 twice, then rows 1, 2 and row 0 again, each time the row's pattern as SONG
reported it; each pass lasted the row's 16 steps at the row's reported tempo within 8 % (row 1: 2,420 frames, 2,400
expected at 150 BPM). So pattern, repeats (+1), tempo (BPM × 120), length and the row / pass are measured; the mute
mask and the label are read from the code and checked only against stock's getter and the bytes.

**Cost [M]:** a reply of 10 rows 828 instructions (SCALE: a page of names about 1,800 with stock's getters).

### What the gate checks (`livectl`, `scripts/emu_live_ctl4.py`, run `info`)

From the stock-booted snapshot, the build installed, the ColdFire alone:

- SCALE: tracks 1 and 3, per track and per pattern, scale bytes -1, 0, 5, 33, 34, 40, -7: the reply's index equals
  the name index stock's KEYBOARD SETUP page draws for that track (opened with [FUNC] + [KEYBOARD], the active track set
  by stock's select), for the track asked and for 255; the per-track byte; the 36 long and 36 short names paged and
  equal to stock's strings; bad arguments status 2.
- LEVEL: MIXER's 16 LEVEL bytes equal the kit's; the LEVEL encoder turned (the panel, encoder channel 8) on track 1,
  then on track 3: the byte follows the value stock wrote, only that track's moves.
- PATTERNS: every bank's mask equal to stock's test on each of the 128 patterns and to the RAM (a trig bit); then one
  pattern's trigs removed and a trig placed in two patterns that held none, every bank again; 255; bank 8 refused.
- SONG: as above (rows against stock's getters; song mode played and timed).

Not covered: MIDI tracks' LEVEL (the same kit word, [R] only), a track with `+0x498` set (none in the snapshot's
project: stock's test reads its `+0x4a4` entries instead, [R] only), what the unit draws for the scale names (the
check compares with stock's code, not a screen).

## Stage 5: PLAY, MESSAGE, TRACK read (built 2026-11-24, `csrc/livectl/play.c`, `csrc/livectl/msg.c`)

The same rules as stage 2: live control on (REMOTE CONTROL ON and the lease), else status 4; REMOTE CONTROL OFF status
7; bad arguments status 2. LIVE STATUS reports protocol 4.

### 49 TRACK, read

No argument → data `u8 track`: the active track now (`0x42432a6c`, 0..15), answered in the MIDI task. **[M]**: after
stock's select (`0x400717f8`) of tracks 3, 10 and 1 the reply is each one. With an argument TRACK is unchanged (stage 2).

### 53 PLAY

`u8 track (0..15, 255 = the active track), u8 op, u8 note, u8 vel` → data `u8 track (the active track's number when
255 was sent), u8 op`.

| op | what |
|---|---|
| 0 | note off for `note` on the track; `note` 255: the track's own note that op 2 started. Only a note PLAY holds there is ended: a key the User holds is left alone |
| 1 | note on `note` at `vel` (1..127; 0: the track's VEL) |
| 2 | note on with the track's own NOTE and VEL (`note`, `vel` ignored) |
| 3 | every note PLAY holds on the track off; track 255: on every track |

Status 2: a track over 15 and not 255, an op over 3, a note over 127 (except 255 with op 0), a velocity over 127, fewer
than 4 argument bytes. Status 5: 32 requests already waiting (the queue's size).

**The path [M].** A [TRIG] key in KEYBOARD mode is handled in the UI task: `0x400576a4(keyboard view, track, note,
vel, -1, -1, -1)` calls stock's note on **`0x40121db2(track, note, vel, 0x40, 0, -1, -1, -1, -1)`**; the key's release,
`0x4005776c(view, track, note)`, calls stock's note off **`0x40121b0a(track, note, 0x40)`** (the emulator, the keys'
calls logged; `0x40` is the keys' source, the MIDI input passes its own; the `0` is the keys' held-step test, 0 when no
step is held). PLAY calls those two with exactly those arguments. What follows is stock's: `0x40121db2` forks on the
track (`0x40027c18` / `0x40027c36`, the kit's MIDI mask copy `0x8000537c`) to the voice path (`0x4013801c`, its record
queued for the audio ISR under masked interrupts, `0x40138f16`) or to the MIDI note sender (`0x4012bb90`), and keeps
the per-track per-note count `0x445e3364` **[R]**. So the track's sound, its transpose and the voices it takes are
stock's own work after it, and a MIDI track sends on its own channel **[R]**.

- **The keys' velocity is the track's VEL** (pattern `+ 1701·t + 0x480`) **[M]**: VEL set to 77 made the key play 77.
  PLAY's `vel` 0 and op 2 read the same byte (the playing pattern's); op 2's note is the track's NOTE (`+0x485`).
- **In key:** the keyboard turns a key into a note before `0x400576a4` (the snapshot's track 1 is in a scale: [TRIG 9],
  11, 13 played 60, 65, 70) **[M]**. PLAY plays the note it is given; the host chooses the notes.
- **Not made:** the keyboard's TRIG KEY DST echo (`0x400576a4`'s `jmp 0x40123510`, a note on the track's MIDI channel
  when the setting includes EXT, and nothing internal when it is EXT alone) **[R]**. PLAY always plays the track
  itself, whatever the MIDI settings (the User's rule).
- **Two keys:** stock's keyboard ends a held key's note when another key is pressed on the track (measured: [TRIG 9]
  held, [TRIG 11] pressed: note off 60, then note on 65) **[M]**. PLAY holds every note it is sent (a chord: each note
  its own voice) **[M]**, as notes from a MIDI input would **[I]**.

**Timing.** The MIDI task checks and queues the request (32 places); the UI task plays the queue at its next pass
(`lc_play_poll` from `lc_poll`, `wr_poll`): the same task the keys are played in, so nothing new runs in the MIDI task
and no task safety of stock's note path is assumed. On the unit a pass is about every 33 ms, so a note sounds 0..~35 ms
after the request arrives, plus the ISR's next frame **[I]** (the pass rate is `docs/research/coldfire/display-path.md`'s).

**Held notes.** Every note on PLAY sends is counted per track and note in our RAM (`held[16][128]`, and per track);
each note off of op 0 / 3 takes one off. When live control ends (LIVE OFF, the lease, REMOTE CONTROL OFF, USB down)
the next UI pass sends one note off for each count left, and drops the requests still queued (counted). The same
note sent twice is held twice, as stock counts it.

**Cost [M]** (`emu_live_ctl5.py`, our instructions in `play.c`'s UI pass; stock's note on / off not counted): with
nothing queued, two tests (`lc_on`, the queue) **[R]**; the most in one pass over the whole check 2,609 (the check has
a pass that plays 32 queued requests and one that ends 32 held notes, a holding track's 128 counts scanned); stock's
note on / off on top of it, what a key costs. The request itself, in the MIDI task: a few dozen instructions **[I]**
(not counted).

### 54 MESSAGE

`u8 duration in 100 ms units (0: 1 s), then 1..20 characters` → no data. Status 2: no character, more than 20, or a
character outside 0x20..0x7e.

- The MIDI task copies the text under masked interrupts; the UI pass (`lc_msg_poll` from `wr_poll`) takes the newest,
  asks stock for a redraw (`0x4011d5de`), and `wr_screen` draws a box (x 2..125, y 22..38 from the bottom, framed)
  with the text centred in it over the finished frame, after everything of ours (`lc_msg_draw`). When its time is up
  stock's redraw brings the page back. A new message replaces the one showing (its own time from then).
- The letters are stock's: `TEXT` `0x4011573c` with the grid label font `0x44508ed8`, as the list popup (`popup.c`).
  Every character 0x21..0x7e draws in it, each 1..5 pixels wide, the next one column after **[M]** (each drawn alone);
  their widths are in `msg.c` to centre the text.
- Never over a stock dialog (the `dialogs` rule, `page.c` `wr_dialog_up`): a dialog up closes the message
  (`dialog_yield`), and one that arrives under a dialog is not shown. While it shows nothing of ours is drawn alone over
  the frame (the scope, the overviews, the meters, the popups' moving layers wait: their `*_end` see it).
- It writes nothing but its own RAM: no parameter, no setting, no pattern.

Stock's own short notices (e.g. "SONG SAVED!", `0x4007f932`) are C++ view objects built through several calls
(`0x4018bb64`, `0x4018844a`); calling them from our code was not tried: our overlay is drawn as our other screens are.

### LIVE STATUS, protocol 4 (64 bytes)

The 53 bytes of protocol 2 / 3, then `u16 tracks holding PLAY notes (bit t), u8 PLAY notes held (up to 255), u32 PLAY
requests played, u32 PLAY requests dropped (live control ended before the UI pass)`.

### What the gate checks (`livectl`, `scripts/emu_live_ctl5.py`, runs `play`, `playref`, `msg`)

From the stock-booted snapshot, track 1 selected and KEYBOARD on in every run:

- `play` (the build): PLAY op 2 (NOTE 60, VEL 100), its off by note 255, op 1 with vel 0 (65), op 1 with vel 90 (70),
  each off; `playref` (the stock image): the same notes from [TRIG 9], [TRIG 11], [TRIG 13] pressed and let go, VEL set
  to 100 / 90. Per step the gate requires equal: stock's note on / off calls and their arguments, the 64-byte record
  each hands the voice path, every voice's track, key and velocity in each frame that carries note bits, the frame's
  note-on / off masks, stock's count. A MIDI track (track 4: the kit's MIDI mask and its copy set in both runs): the
  record handed to the MIDI sender `0x4012bb90`, equal.
- `play` alone: a three-note chord held (three voices, stock's counts 1) and ended note by note; live control ended
  with two notes held by LIVE OFF, the lease (its time moved past 10 s), REMOTE CONTROL OFF and USB down: each time
  both note offs sent and stock's counts 0; LIVE STATUS nothing held after; 32 requests queued, the 33rd status 5,
  then all ended by LIVE OFF; the TRACK read; bad arguments status 2, before LIVE ON status 4.
- `msg` (the build): the page settled, then MESSAGE "LAUNCHPAD SCENE 3" for 1.5 s: the box and text drawn (centred,
  columns 32..94), a second message replacing it, gone 1 s after the second (1,516 frames after the first), the page
  pixel for pixel as before; the sequencer playing while a message shows: the same builder calls in 1,200 periods as
  without (64 and 64); the kit, the playing pattern and the settings unchanged; bad texts status 2, before LIVE ON 4.

Not covered: the MIDI bytes themselves (stock's MIDI byte sender `0x40123484` is stubbed and was not reached: USB and
SysEx are off in the emulator; the MIDI record handed on is compared), what the DN2 sounds (the ColdFire alone, no
DSP), the 33 ms pass rate on the unit.

## Stage 6: SCALE SET, MIXER SET, MUTE SET (built 2026-11-24, `csrc/livectl/set.c`)

The same rules as stages 2 and 5: live control on (REMOTE CONTROL ON and the lease), else status 4; REMOTE CONTROL OFF
status 7; bad arguments status 2; 16 writes already waiting status 5. The MIDI task checks and queues (16 places, one
queue for the three); the UI task applies the queue at its next pass (`lc_set_poll` from `lc_poll`), the task stock's
pages run their encoders and keys in. LIVE OFF, the lease, REMOTE CONTROL OFF or USB down drop what still waits
(counted). Each reply echoes what was asked (track 255 replaced by the active track's number): read SCALE (50) or MIXER
(45) after the next pass for the result. LIVE STATUS reports protocol 5. Also in stage 6: SCALE's root and key mode
(50, above) and STEPS' `playing` byte (46, above).

### 55 SCALE SET

`u8 track (0..15, 255 = the active track), u8 scale (0..35), u8 root (0..11, 255 = unchanged)` → data `u8 track, u8
scale, u8 root`. Status 2: a track over 15 and not 255, a scale over 35, a root over 11 and not 255, fewer than 3 bytes.

- `scale` is SCALE's name index: 0 = Chromatic = stock's -1 ("no scale"), i = stock's value i − 1 (stage 4's mapping,
  [M]). `root` is the semitone, 0 = C.
- **Where it goes [M]** (the KEYBOARD SETUP page, [FUNC] + [KEYBOARD]: its encoders are E key mode, F ROOT, G SCALE; each
  turned in both modes, every setter call logged): the page calls `0x4003be0c(pattern model, value)` (SCALE) and
  `0x4003bd40(pattern model, octave × 12 + root)` (ROOT) for the active track; they test the pattern settings' byte
  `P + 0x1dd61` (bit 2 SCALE, bit 1 ROOT per track) and call the track model's setter (`0x4005077e` scale into track
  `+0x492`, `0x4005099c` root into `+0x494` and its octave into `+0x491`) or the pattern settings model's
  (`0x4003aa44` into `P + 0x1dd5d`, `0x4003af50` root mod 12 into `P + 0x1dd5f`). The pattern model is the UI pattern's,
  `0x4003efa8(app)` (measured equal to the page's), its settings model at `+ 44`, track t's model at `+ 112 + 132 t`
  (the stage 2 track object). SCALE SET calls those same four setters, for any track; each one clamps as stock does
  and tells the views (`vtable + 16`). Like the page, it calls a setter only when the value changes [M].
- **The root's octave is kept:** the track's root is set as `octave × 12 + root` with the octave read by stock's getter
  `0x40050564` (`+0x491`). The page's ROOT encoder passing B → C or C → B moves that octave **[R]** (`0x40022000..`);
  SCALE SET never does. The root setter clamps a note to 115 **[R]**: with octave 9 a root above G is stored as G (as
  the page would).
- Used only while the UI's pattern is the playing pattern (its track model's `+16` is the playing pattern's track);
  else refused at the pass (counted in LIVE STATUS).
- **[M] the check:** the pattern's scale and root (pattern mode), then per track (bits 1 and 2): track 3's (not the
  active track) and track 1's (by 255), scale and root, and a scale alone: after each, the whole pattern (122,478
  bytes) equal to the pattern stock's page leaves after the same edit with its encoders, and the same setter called
  with the same value (the pattern root's value mod 12: the page passes octave × 12 + root).

### 56 MIXER SET

`u8 track (0..15, 255 = the active track), u8 param (0 VOL, 1 PAN, 2 DEL send, 3 REV send, 4 CHR send, 5 LEVEL), u8
value (0..127)` → data `u8 track, u8 param, u8 value`. Status 2: a track over 15 and not 255, a param over 5, a value
over 127, fewer than 3 bytes.

- **The path [M]** (the AMP page's encoders G PAN, H VOL; the FX page's E DEL, F REV, G CHR; the LEVEL encoder; every call
  logged): the page's `0x40063fd6` hands the encoder's delta to the track's sound model (`0x400312fe(app + 244, track)`,
  measured equal) through its `vtable + 44` (`0x4003780e`), which adds it to the slot's value and calls stock's setter
  **`0x40037326(model, id, u16, track, 1, 1, 1, 1)`**: it clamps the value to the parameter's range, writes the slot
  (`0x40037b74`), records a p-lock only while live recording (its first flag, `0x4003f1ae`), tells the views, and the
  views hand the value to the frame's voice parameter copies (`0x4002585a(value, track, slot)`, `0x80003af0`: what the
  frame ISR sends the DSP). MIXER SET calls `0x40037326` with the same arguments except the p-lock flag, 0: a host's set
  never records a lock, and a held trig's lock is not touched (the page edits a lock only through its own object for
  the held step). Ids **[M]**: VOL 72 (slot 90), PAN 71 (89), DEL 68 (86), REV 69 (87), CHR 67 (88), each id's slot by
  stock's `0x400dbe28`.
- **LEVEL [M]:** the LEVEL encoder calls `0x40049556(app + 48, track, u16, 1)`, which calls `0x40032998(app + 244, ...)`
  (stage 4's write, `kit + 0x14 + 2t`); the last 1 echoes CC 95 out when the MIDI settings ask. MIXER SET calls it with 0
  (as stock's own CC 95 input handler, `0x4003f0ec`, does), so nothing is echoed to MIDI.
- **The low byte:** `value` is the high byte. The encoders add their delta to the whole u16 and keep the slot's low
  byte **[M]** (a slot at 0x3c37 turned up reads 0x4037), stock's setter clamping it (0x7f37 → 0x7f00); MIXER SET writes
  `value << 8 | the slot's low byte`, clamped by the same setter: what the encoder leaves at that value. LEVEL's low byte
  is always 0 (`0x40032a24` masks it) **[R]**, [M].
- **[M] the check:** VOL (with a low byte 0x37 put in the slot first), PAN, the three sends, LEVEL on track 1 (by 255),
  VOL and LEVEL on track 3 (not active), VOL to 127 (clamped to 0x7f00): after each, every u16 the step changed in the
  kit and in the frame's voice parameter copies (0x80003af0 .. 0x80005218) and the last setter calls (id, value, track;
  the value handed to the frame) equal to what stock's page leaves after turning its encoder to the same value;
  `0x4003f1ae` (the p-lock recorder) never called by ours.
- Not covered: a MIDI track's VOL / PAN / sends (the same model call; whether a MIDI machine's model is the same class
  is not measured **[I]**), what the DSP sounds (the ColdFire alone).

### 57 MUTE SET

`u8 which (0 mute), u16 mask (bit t = track t + 1)` → data `u8 which, u16 the mask asked`. Status 2: `which` not 0,
fewer than 3 bytes.

- **SOLO removed (protocol 24, 2026-12-22; the User: "solo does not exist on the dn2 and we should drop that").** `which` 1
  is refused with status 2, as an unknown `which`, in every state; stock's solo masks are not touched. Why: stock's solo
  (project settings `+40`, copied to `0x8000521c`) makes the audio ISR drop the SEQUENCER's trigs of every track outside
  it (`0x40025ed2`: the mask tested is `~solo` when a solo is set; `0x400264c2`: an event with `+20 == 1`, a sequencer
  trig, takes the no-note path), while the keys' notes, which skip that test, still play. The DN2's panel can neither
  show nor clear a solo (no key is named SOLO). On 2026-12-22 a Launchpad's mixer pads, which Fades turns into SOLO pads
  while the DN2 reports no cue, sent twelve SOLO masks (read back from `set.c`'s queue in a RAM dump); the last left T9,
  T13 and T14 soloed, and track 1's four trigs played nothing while its keys played, until a restart. A solo set by MIDI
  CC 93 still reaches stock (stock's own path); MIXER (45) keeps reporting both masks, read only, so a host can see a
  solo and warn about it. MUTE is unchanged.

- **The path [M]:** [FUNC] + [TRIG n] calls `0x4004989a(app + 48, track, 1)`, stock's mute toggle, which calls
  **`0x40049746(app + 48, track, on, 1)`**: the project settings' mute mask (`+36`, `0x42432a85`) changed, the views told;
  the next view pass copies the masks to the ISR's `0x80005218` / `0x8000521c` (`0x40025a58`); the last 1 echoes CC 94
  out when the MIDI settings ask (a CC 94 received from MIDI calls it with 0, `0x40123040`). Solo: `0x400498ee`, the
  same with `+40` and CC 93 **[R]**. MUTE SET calls the mute (or solo) setter with echo 0 for each track whose bit
  differs from the mask now.
- **[M] the check:** tracks 3 and 5 muted, track 3 unmuted, track 2 soloed, solo off, every mute off: after each the
  settings' masks and the ISR's copies equal to stock's after [FUNC] + [TRIG] on the same tracks; the solo against
  stock's solo setter called on the stock image (no panel path to solo was found on the DN2: none of its 54 keys is
  named MUTE or SOLO) **[I]** for the solo's UI. Since protocol 24 the check refuses SOLO twice (set, then off, around a
  solo stock's own setter makes, as CC 93 does): status 2, every mask unchanged, MIXER reporting the solo
  (`scripts/emu_live_ctl6.py`, the gate's `livectl-edit`).

### STEPS `playing` (46)

Above, under 46: stock's running test now. **[M]** the check: STEPS' `playing` is stock's test == 1 and its step not
255 exactly then: stopped 0, PLAY 1, STOP 0, MIDI START 1, MIDI STOP 0, MIDI CONTINUE 1, MIDI STOP 0.

### LIVE STATUS, protocol 5 (72 bytes)

The 64 bytes of protocol 4, then `u32 SCALE / MIXER / MUTE SET writes applied, u32 refused (at the UI pass, or dropped
when live control ended)`.

### Cost (ColdFire) [M], `scripts/emu_live_ctl6.py`

Our instructions in `set.c`'s UI pass (stock's setters not counted): with nothing queued two tests (`lc_on`, the queue)
**[R]**; the most in one pass over the check 294, 3,717 for its 19 writes; stock's setters on top of them, what an
encoder step or a [TRIG] press costs. The requests in the MIDI task: a few dozen instructions **[I]** (not counted).

### What the gate checks (`livectl`, `scripts/emu_live_ctl6.py`, runs `set`, `setref`)

From the stock-booted snapshot, track 1 selected. `set` (the build): the 19 steps above through lc_rx; after each scale
step SCALE (50) read back (scale, root, key mode against the RAM, and stock's getters `0x4003bdb2`, `0x4003bce2`,
`0x4003bc16` for the active track; jank's one-second poll `255, 35, 1` answered with the header, root, key mode and one
name); after each mixer / mute step MIXER (45) read back; bad arguments 2, before LIVE ON 4; 17 writes before a pass
(the 17th status 5) dropped by LIVE OFF (counted, nothing changed); STEPS' `playing` as above. `setref` (the stock
image): the same steps through stock's pages. The gate requires every step's pattern hash, kit and frame changes, masks
and last setter calls equal, and the final bytes.

Not covered: MIDI tracks (VOL / PAN / sends [I]), the solo's panel path (none found), what the DN2 sounds, a pattern
switch between the request and the pass (refused, [R]), the 33 ms pass rate on the unit.

## Stage 7: RECORD (built 2026-11-25, `csrc/livectl/rec.c`)

A USB host turns the DN2's own live recording on and off; the notes PLAY (53) sends while it is on are recorded by
stock itself. The same rules as stages 2, 5 and 6: live control on (REMOTE CONTROL ON and the lease), else status 4;
REMOTE CONTROL OFF status 7; bad arguments status 2. LIVE STATUS reports protocol 6. The User's decisions (2026-11-25):
RECORD 1 while stopped only arms (jank is the clock); RECORD 1 from GRID or STEP RECORDING is allowed and leaves the
unit as the DN2's own [RECORD] + [PLAY] does; a PLAY note for another track than the active one is recorded on that
track, as stock does.

### 58 RECORD

`u8 on (0 off, 1 on, 255 read)` → data `u8 on`: for 0 / 1 the value asked (applied at the next UI pass); for 255 the
live record state now (stock's `+625`, armed). Status 2: no argument, or a value other than 0, 1, 255. A stage 6 build
(protocol 5) answers 58 with status 2.

- **Stock's record state [R]:** one object, `0x4018b2a4()` (its pointer kept at `0x446488c8` from power-on): `+617`
  recording allowed, `+624` GRID RECORDING, `+625` LIVE RECORDING (armed), `+626` STEP RECORDING. Stock's live test
  `0x40055dec(obj)` = the sequencer running (`0x400d86c0` == 1) and `+625`; the RECORD LED is lit exactly when that
  test is 1 **[M]**.
- **[RECORD] + [PLAY] [R], [M]** (TransportView's key handler `0x40072b9e`, PLAY with RECORD held while the live test is
  0, `0x40072e38`): `0x40055d48(obj, 0)` GRID off, `0x40055e48(obj, 0)` STEP off, `0x40055e06(obj, 1)` LIVE on; then,
  when the TransportView's `+136` is set (GRID RECORDING took the KEYBOARD: `[RECORD]` saved the KEYBOARD there and
  turned it off, `0x40072d8c`), `+136` cleared and `0x40047002(TransportView[116], 1)` (KEYBOARD on, the views told);
  then the sequencer started when it is stopped. **RECORD 1 runs exactly these steps** whenever the key would (the live
  test 0), GRID and STEP RECORDING included, **without the start**: the host is the clock. RECORD 0 runs what [PLAY]
  does while live (`0x40072e0e`): `0x40055e06(obj, 0)`, `0x40055b68(obj)` (the double-press window closed).
- **The TransportView [R], [M]:** the key handler's object is MainScreenView's field `+420` (`0x40060e72` builds it,
  the swap at `0x400619c4`); MainScreenView is kept at `0x44648980` by `0x4018ea30` (its control block `0x44648984`).
  Measured: the handler's `this` (0x447c3c00) equals MainScreenView + 420. RECORD uses it only when the control block's
  use count is not 0, its vtable is `0x401e2ca4` and its `+108` is the record object; else a RECORD 1 from GRID or STEP
  RECORDING is not applied (counted, `lc_rrefused`). Status 6 is not used.
- **Stock's own quirks, kept [M]:** [RECORD] twice (GRID on, then off) leaves the KEYBOARD off with `+136` still set; the
  next [RECORD] + [PLAY], or RECORD 1, gives it back. [RECORD] + [STOP] (STEP RECORDING) turns the KEYBOARD off
  without saving it; from a GRID RECORDING that saved it first, RECORD 1 / the key give it back.
- **Not made:** the key's "Live Rec: Quantized" / "Unquantized" notice (`0x4005628c`, shown when live recording
  starts while playing) **[R]**; the screen shows the RECORD LED and stock's own view state only.
- **The notes [M]:** stock's note on `0x40121db2` records them itself while live recording is on, the keys' and PLAY's
  alike, on the track it is given (another track than the active one included). One entry a step and track: a later
  note on the same step replaces the earlier one (stock's).
- **Armed while stopped, then the host's clock [M]:** RECORD 1 stopped sets `+625` (record byte 1); a MIDI START then
  starts the sequencer in live recording (live test 1, record byte 3); a MIDI STOP stops it and **keeps `+625` (still
  armed, record byte 1)**, unlike stock's [STOP] key, which clears it.
- **Live control ending** (LIVE OFF, the lease, REMOTE CONTROL OFF, USB down) leaves stock's record state as it is
  **[M]**: live recording stays on, as if the User had set it with the keys. A RECORD still waiting for its UI pass is
  dropped (counted).

### LIVE STATUS, protocol 6 (73 bytes)

The 72 bytes of protocol 5, then `u8 record`: bit 0 armed (`+625`), bit 1 recording (armed and the sequencer running:
stock's live test), bit 2 live recording quantised (the project settings' `u32 +236`, stock's getter `0x4004875e`),
bit 3 GRID RECORDING, bit 4 STEP RECORDING (both only while `+617` allows recording, as stock's getters `0x40055cca`,
`0x40055e38`).

### Cost (ColdFire) [M], `scripts/emu_live_ctl7.py`

Our instructions in `rec.c` (stock's setters not counted): the UI pass with nothing asked 9 (`lc_rec_poll`), at most
65 when a RECORD is applied; the record byte at most 25; the request in the MIDI task at most 31.

### What the gate checks (`livectl`, `scripts/emu_live_ctl7.py`, runs `rec`, `recref`)

From the stock-booted snapshot, track 1 selected, KEYBOARD on, VEL 90. `rec` (the build) and `recref` (the stock
image) make the same moves, RECORD on the build where stock uses its keys; the notes come from the same [TRIG] keys in
both runs (a PLAY request reaches stock's note on 0..3 frames later than a key pressed at the same moment, measured,
and a frame can change a recorded length or micro timing, so PLAY against the keys stays stage 5's exact comparison of
the calls). After every step the record object's bytes `+616..+627`, the live test, the RECORD / PLAY LEDs, the
KEYBOARD and the TransportView's `+136` must be equal, and after each record pass the whole pattern (122,478 bytes) and
track 1's steps:

1. armed while stopped (RECORD 1 / nothing on stock), then [PLAY] / [RECORD] + [PLAY]: a pass of three notes,
   unquantised; RECORD 1 while playing / [RECORD] + [PLAY]: a pass quantised; RECORD 0 / [PLAY]; STOP;
2. playing, [RECORD] (GRID RECORDING, the KEYBOARD taken), then RECORD 1 / [RECORD] + [PLAY]: the KEYBOARD back, a
   pass, off; the same from [RECORD] + [STOP] (STEP RECORDING).

The build alone, then: GRID RECORDING, RECORD 1, three PLAY notes on track 1: stock's note on / off called with them,
each recorded on the step the playhead was at with its note and velocity; RECORD 255 and the record byte read back
after stock's keys ([RECORD] + [PLAY], [PLAY], STOP, GRID RECORDING stopped: RECORD 1 arms it, GRID off, the KEYBOARD
back, the sequencer left stopped), the quantise bit against stock's getter; PLAY on track 3 while live recording (on
track 3's step); live control ended four ways with live recording on (left on); a RECORD dropped by LIVE OFF; armed,
then MIDI START and MIDI STOP; refusals 2, 4, 7.

Not covered: the DN2 itself, the "Live Rec" notice (not made), what the recorded notes sound like (the ColdFire alone).

## Stage 8: CHAIN, PATTERN, TRANSPORT (built 2026-11-25, `csrc/livectl/seq.c`)

A USB host makes chains, changes the pattern (cued or jumped) and runs the transport, each through stock's own code.
The User's decisions (2026-11-25): follow stock everywhere; TRANSPORT is for jank when it has no Link peers (the DN2 is
then the clock: "you should just press play on the dn2. and that's it"). The same rules as stages 2 and 5..7: live
control on (REMOTE CONTROL ON and the lease), else status 4; REMOTE CONTROL OFF status 7; bad arguments status 2; 8
writes already waiting status 5. The MIDI task checks and queues the writes (one queue for the three commands, in the
order they came); the UI task applies them at its next pass (`lc_seq_poll` from `lc_poll`, after RECORD's), the task
stock's keys run in. LIVE OFF, the lease, REMOTE CONTROL OFF or USB down drop what still waits (counted). Reads are
answered at once (live control on). LIVE STATUS reports protocol 7.

### 59 CHAIN

| op | args | data | |
|---|---|---|---|
| 0 SET | `u8 n (2..64), n × u8 pattern (0..127)` | `u8 0, u8 n` | what the PTN view does when a chain is made |
| 1 CLEAR | none | `u8 1, u8 1` | what PTN + [TRIG] does on the playing pattern |
| 255 READ | `[u8 first]` (0 when missing) | `u8 mode, u16 count, u16 position (0xFFFF: cued, nothing taken yet), u8 first, u8 k, k × u8 pattern` | stock's chain queue now, `k` up to 128 entries from `first` |

Status 2: an op other than 0, 1, 255; `n` under 2 or over 64, fewer pattern bytes than `n`, a pattern over 127. A
pattern number is bank × 16 + trig (A01 = 0). In READ a queue entry that is not one of the 128 patterns reads 255.

- **Stock's chain queue [R]** (the pattern provider `0x4028c728`): `s32 0x42c4f910` position (-1 cued), `u32 0x42c4f914`
  count, 24-byte entries from `0x42c4f918` (at most 2048): `+0` the pattern (`0x4121998c + 122,478 n`), `+4` its kit
  (`0x4210d08c + 23,921 n`), `+8 / +10` s16 -1, `+12` u16 0, `+16` -1, `+20` 0xff; `+14..15` and `+21..23` are left as
  the builder's memory was (stack or heap). The cue `0x400d9554(entries, n)` copies them, position -1; stopped it
  applies the first at once. The sequencer takes the next entry at each pattern end; **chains loop** (the position
  wraps to 0) [M] (stage 8's read in the emulator).
- **The mode** (`u32 0x42432a91`, project settings + 48: 0 pattern, 1 song, 2 chain): stock's getter `0x40047386(app +
  48)` and setter `0x40047320(app + 48, mode)`; the setter's listener installs the provider and, going 1 or 2 → 0,
  cues the UI pattern itself, **inside the setter's call** [M] (the setter called while a chain played: the cue from
  `0x4004383e` in the same frame).
- **SET [R], [M]:** the PTN view makes a chain at `0x400fa9c4` (PTN held, a TRIG held, more TRIGs): `0x400fa044(view,
  2)` (the setter only when the getter says another mode), then `0x400fa480(view, vector of pattern numbers)`: the
  entries built, stock's notice "Playing Chain!" (`0x4005628c(view[120], text)`), the cue, and a signal stock sends
  after a cue (`0x401a76c0` on `0x4018cbbc() + 64`). SET runs exactly these two. `0x400fa480` reads nothing of the view
  but `+120` [R]; measured: the PTN view's `+120` is the record state object `0x4018b2a4()` (`0x446488c8`) and its
  `+128` is `app + 48` [M]. SET hands it a stand-in (`lc_ptnv`: `+120` that object, `+128` app + 48, the rest 0).
- **CLEAR [R]:** PTN + [TRIG] (`0x400fadd8`) calls `0x400fa2ea(view, pattern)` (the UI pattern set by `0x40046f60`, one
  entry cued, the same signal) then `0x400fa044(view, 0)`. CLEAR runs them with the playing pattern (`0x42c5b9a0`),
  on the same stand-in: `0x400fa2ea` reads `+128`, `+160` (0: no kit change cued; with it set it would cue a kit
  change and show "Kit Change Cued") and calls `0x4011ca9a(view)` (`+23` tested, `+20` set, `+44` the view to redraw:
  0, none) [R]. With DIRECT JUMP on, the build's PTN + TRIG jumps (csrc/jump hooks that cue); CLEAR then does too.
- **Song mode:** SET from song mode leaves it (the setter to 2), as the gesture does [M] (the check). A program change
  still cancels a chain (stock's, [M] by the read).

### 60 PATTERN

`u8 pattern (0..127), u8 how` → data `u8 pattern, u8 how`; `how 255` → data `u8 playing, u8 next (255: the same),
u8 mode, u8 transport (as TRANSPORT's read), u8 jump bits` (bit 0 the DIRECT JUMP mod's `jmp_armed`: waiting for the
next tick; bit 1 `jmp_pending`: armed for the next step; bit 2 stock's armed word `0x42c5baac`: a switch at the next
boundary). Status 2: fewer than 2 bytes, `how` other than 0, 1, 255, a pattern over 127 (when not 255).

- **how 0 (cue) [R]:** the program change's way (stock's consumer `0x4002f4a8`, which tests `0x446488d0` and the
  pattern ≤ 127, builds one entry and cues it): the switch at the playing pattern's end, the UI pattern left as it is
  until then. When the mode is not 0 the setter is called with 0 first (its listener cues the UI pattern; the cue right
  after replaces it): a chain or song mode is left. Nothing of PROG CH IN / RECEIVE is read. Refused at the pass when
  `0x446488d0` is 0 (counted), as stock's consumer ignores the program change then.
- **how 1 (jump):** the same, then, while the sequencer plays (`0x42c5b918` == 1, the DIRECT JUMP mod's own test), the
  mod's `jmp_armed` set: the switch at the next step, the new pattern going on from where the playing one was
  (`docs/design/ui/jump.md`), whatever the DIRECT JUMP setting. Stopped it is a cue (stopped, stock applies a cue at once).
- **next [R]:** armed (`0x42c5baac`), the armed pattern (`0x42c5b9a4`); else, with the pattern provider, its peek
  (`0x400d788c`: the entry after the position, the first when cued or past the end); with the song player, 255.

### 61 TRANSPORT

`u8 op`: 0 STOP, 1 PLAY, 2 PAUSE → data `u8 op`; 255 → data `u8 state`: 0 stopped, 1 playing, 2 paused. Status 2: no
op, or another value.

- **state [R], [M]:** stock's running words `0x42c5b918` / `0x42c5b994`: 1 when `(0x42c5b994 | 0x42c5b918) == 1`
  (stock's running test `0x400d86c0`), 2 when one is 2, else 0. Measured: [PLAY] stopped → 1 / 1; [PLAY] playing → 2 / 2
  (stock's pause `0x400d929c` sets both, the transport model's `+72` 0 and `+73` 1); [PLAY] paused → 1 / 1 (a
  continue); [STOP] → 0 / 0 (probe 4). A MIDI STOP also sets 2 / 2 (stage 6): TRANSPORT reads it as paused.
- **The keys [R], [M]** (TransportView's handler `0x40072b9e`, RECORD and STOP not held): [PLAY] with live recording
  running (stock's live test) turns it off (`0x40055e06(obj, 0)`, `0x40055b68(obj)`); else, when the transport model
  (`0x4018ad00()`, its `+72` by `0x400f6f90`) says it does not play, stock's start `0x400d806a(0)` (a start, or a
  continue when paused), then, when live recording runs, the notice "Live Rec: Quantized" / "Unquantized"
  (`0x4005628c(obj, text)`, by the quantise setting); when it plays, stock's pause `0x400d929c()`. [STOP]: with live
  recording running, `0x40055b68(obj)`; `0x40055e06(obj, 0)` (live recording off, always: a [STOP] disarms); stock's
  stop `0x400d97ca(0, 0)`. Measured: one [STOP] press called `0x400d97ca` only (the handler's other path,
  `0x400d9932`, runs on a press whose event flag bit 2 is set: not seen on a single press, not made) [M].
- **STOP** runs [STOP]'s steps. **PLAY** runs [PLAY]'s when the model says it does not play (a start or a continue;
  armed by RECORD 1, live recording starts and the notice shows, as with the key [M]), and nothing when it plays.
  **PAUSE** runs [PLAY]'s when the model says it plays: a pause, or, **while live recording, live recording off (the
  sequencer keeps playing), as the key does**; a second PAUSE then pauses. Nothing when it does not play.
- Nothing of TRANSPORT / CLOCK RECEIVE is read; stock's own start / stop send MIDI transport and clock out per its
  TRANSPORT SEND / CLOCK SEND settings, as the keys do (the check compares what reaches stock's MIDI senders).

### LIVE STATUS, protocol 7 (89 bytes)

The 73 bytes of protocol 6 at their offsets, then `u8 transport (as 61's read), u8 playing pattern (0..127, 255 not
one of the 128), u8 next (as 60's, 255 the same), u8 mode (0 pattern, 1 song, 2 chain), u16 chain count, u16 chain
position (0xFFFF cued), u32 CHAIN / PATTERN / TRANSPORT writes applied, u32 refused (at the pass, or dropped when live
control ended)` (bytes 73..88).

### Cost (ColdFire) [I]

`lc_seq_poll` with nothing queued: two tests (`lc_on`, the queue) [R]; a write: a few dozen of our instructions plus
stock's own code (what the key or gesture costs; SET's 0x400fa480 allocates the entries on stock's heap and frees
them, as the gesture). The reads: about 10 instructions an entry (CHAIN READ, at most 128). Not counted in the emulator.

### What the gate checks (`livectl`, `scripts/emu_live_ctl8.py`, runs `chain`, `chainref`, `jump`, `jumpref`)

From the stock-booted snapshot (`ui1200M`), patterns A01..A16 cut to 4 steps (both runs), PROG CH RECEIVE on (for
stock's program change). `chain` (the build: 59 / 60 / 61 / 58 through `lc_rx`) and `chainref` (the stock image: its
own PTN gestures, [PLAY], [STOP], a program change in through its handler `0x40121296` after its mode setter when the
mode was another, live recording armed by its setter `0x40055e06`) make the same moves in the same periods: a chain set
stopped (2 4 1 / PTN held, TRIG 3 held, 5, 2), PLAY, the chain walked; a chain set while playing; PATTERN 8 in chain mode;
a chain, CLEAR on the playing pattern / PTN + its TRIG; PATTERN 5 in pattern mode; PAUSE, PLAY (a continue), PLAY while
playing (nothing / no key); song mode (stock's setter), a chain set from it; STOP playing, STOP stopped; armed, PLAY
(live recording starts, "Live Rec" notice), PAUSE while live recording (live recording off), PAUSE (a pause), STOP
paused; armed, PLAY, STOP while live recording. After every step (28) the gate requires equal: the chain queue
(position, count, each entry's `+0..+13`, `+16..+20`), the mode word, the playing and armed next patterns, the armed
word, the provider, the UI pattern, the running words, the transport model's `+72..+73`, the record object's
`+616..+627`, the notice's text, the 54 LEDs (colour and mode), the bytes handed to stock's MIDI senders, and every
pattern switch during the step (the new pattern, the master counter, each track's step). While it plays a step is
sampled at the same place of a step in both runs (a request lands up to a UI pass after a key: a fixed delay can fall
either side of a beat LED's change). PTN + TRIG also shows the pressed TRIG's pattern name (the PTN view's
`0x400f9ec8`, a key's feedback, not the cue's): the notice is not compared from CLEAR's step until the next chain sets
it in both runs. Two [STOP] presses close together are stock's double press (`0x400d9932`): the check keeps them 300
periods apart.

`jump` / `jumpref` (both the build): playing, in the middle of a step, PATTERN 2 how 1 / DIRECT JUMP on by PTN + YES,
then PTN + TRIG 3 at the same period: the step it was made at, the switch (pattern, counter, every track's step), the
mod's jump count and start step must be equal.

The build alone, after `chain`: CHAIN READ (from 0 and 1, the 64-pattern chain from 60), PATTERN read, TRANSPORT read
and LIVE STATUS's 16 bytes against the RAM (queue, words, the provider's peek, the mod's jump bits), stopped, playing,
a chain cued and playing, paused, stopped; a jump while playing (the jump bits, the pattern 600 periods later) and while
stopped (applied at once, nothing armed); bad arguments 2 (11 cases), before LIVE ON 4, REMOTE CONTROL OFF 7, the 9th
write before a pass 5, 8 writes dropped by LIVE OFF (refused + 8), PATTERN refused at the pass when `0x446488d0` reads
0 (refused + 1, the queue unchanged, live control still on).

Measured with it [M] (the dev build on main 83781149): the 28 states equal; the jump equal (made at step 4 → the
switch at the next step, every track going on at step 6, one jump); every read equal to the RAM; nothing reached stock's
MIDI senders in either run (why was not measured: stock's pause sends 0xFC only when `0x42432b29` is set [R], probably
TRANSPORT SEND [I]; the MIDI bytes of a start / stop are not exercised here).

Not covered: the DN2 itself; MIDI transport / clock out (above); a double [STOP] (not made by TRANSPORT); the PTN view's
own screen (SET / CLEAR show stock's notice on the record object, not the PTN view, which is not open); song mode
beyond leaving it.

## Stage 9: JANK MENU and LINK MODE (built 2026-11-25, `csrc/livectl/jank.c`, `jank.S`, `linkmode.c`)

The User (via jank, 2026-11-25: "both at once"): a JANK entry in stock's SETTINGS menu opening a page that jank draws
(all of jank's own menu; jank hides items itself) and drives with the DN2's keys; and LINK MODE: while jank turns it on,
[PLAY] / [STOP] ask jank instead of starting / stopping, so the start lands on the Ableton Link bar ("stop because when
we play we start on bar"). Requests 62, 64, 65 follow the usual rules (live control on, else status 4; REMOTE CONTROL OFF
7; bad arguments 2) and renew the lease; 63 and 66 are the DN2's pushes only (a request 63 or 66 answers status 2).
Dispatch: 44..65 except 47 and 63. LIVE STATUS reports protocol 8.

### The JANK row (SETTINGS)

- **Stock [R], [M]:** SETTINGS is `DigisharcSettingsMenu` (constructor `0x4009ffb2`, vtable `0x401ec7c8`; its View at
  `+56`, vtable `0x401ec864`, is what the screen's view list holds). Its rows are built by the rebuild
  `0x4009fbe0(menu)`, called at the end of the constructor (at boot) and by a listener the constructor registers
  (`0x4009ffa4`); opening SETTINGS does **not** rebuild [M]. Each row: `NEW(0x54)`,
  `0x40117504(item, const char *label, &yes, icon, &turn)` (two `std::function`s, the turn empty), the menu's vtable `+8`
  adds it. Up to nine rows (OUTBOX 8 only with an Outbox), SYSTEM last; then, at `0x4009ff88`, the cursor (`%d4`) is put
  back through vtable `+28`.
- **Ours:** `0x4009ff88` (`movea.l (%a2),%a0 ; pea 2`, 6 bytes, `JANK_MENU_SITE`) becomes `jmp jk_menu_hook`, which calls
  `jk_row(menu)` and replays the two instructions, back to `0x4009ff8e`. `jk_row` makes one row as stock makes its own:
  label "JANK", YES a `std::function` {closure `{menu}`, stock's 4-byte closure manager `0x4009f89c` (SYSTEM's), invoker
  `jk_yes`}, MIDI CONFIG's icon object `0x44645d5c`, the turn empty. It is the last row, so stock's rows keep their
  indexes and the restored cursor; every rebuild adds it again. Guards (`coldfire.py` `LC_GUARDS`): the 6 bytes, the
  instructions around the site, the rebuild's entry, the row constructor, the add, SYSTEM's YES and its manager, the icon,
  `std::function`'s destructor (it does nothing for an empty function).
- **Only with a menu host (protocol 23, 2026-12-22; the User: "could the jank menu entry only appear when a real yank or
  optimist (emulating jank) is connected ?").** LIVE ON's bit 6, `LC_MENU` (`0x40`), says "this host draws the JANK
  menu": the User's jank and Optimist keep it in their LIVE ON bits (`jank-menu-host.md`); Fades (Launchpad, cue) and the
  Wishes app never set it. `jk_row` adds the row only while live control is on (REMOTE CONTROL ON, the lease alive) with
  that bit; LIVE STATUS byte 0 says 23 or more (24 since 57 MUTE SET lost SOLO), byte 1 echoes the bits. Opening SETTINGS does not rebuild its rows, so when the
  bit comes or goes `jk_poll` (the UI pass) asks the menu's own rebuild `0x4009fbe0` (what its listener `0x4009ffa4`
  runs), once, the first pass SETTINGS' View is the screen's top view: **live while SETTINGS is open**, else at its next
  open. The cursor comes back through the menu's setter (vtable + 28, `0x401168b8`), which clamps an index past the end
  to the last row, so the cursor on JANK lands on SYSTEM. A JANK page open when the host leaves (LIVE OFF, the lease, USB,
  REMOTE CONTROL OFF) or drops the bit closes, reason 3 (pushed as OPEN (0, 3) only while live control is still on);
  until protocol 22 it stayed open saying NOT CONNECTED. No host: the build's SETTINGS is stock's, pixel for pixel.
  Guards: the constructor's two vtables, the setter, its clamp, the listener (`coldfire.py` `LC_GUARDS`).
- A snapshot booted by stock (`ui1200M`, the livectl step's) holds stock's rows only: the check asks the menu's own
  rebuild once, as its listener does, and JANK appears. The build's own boot builds it from the constructor (the boot,
  machines, engine and fuzz steps run through it).

### The page

An overlay, as TUNING is: `page.c wr_screen` draws it over the finished frame while it is open (`jk_visible`), the
SETTINGS list stays under it. 7 lines of up to 31 characters in the grid label font (`TEXT 0x4011573c`, font
`0x44508ed8`), text bottoms at y 56, 47, 38, 29, 20, 11, 2 (9 px apart). Each line at the left (from x 2), centred or
split (stage 9b, below: its length byte's bits 6 and 7). Line 0 may be a title (a rule under it at y 54, never
inverted). On the selected line: with no cursor (255) the line is inverted (x 1..126, y − 1..y + 6); with a cursor only
that character's cell is inverted, the line not (a block cursor, as jank's TEXT editor: the column before the character
to its last column, y − 1..y + 6; past the line's end a cell 3 pixels wide after the last character, when it fits by
x 126; on a character not drawn, nothing). A character that would reach past column 126 is not drawn (whole characters
only). Widths are the font's measured ones (`msg.c GLYPH_W`, a space 2 columns with the gap). Live control off: "JANK NOT CONNECTED" / "NO: BACK"; on, no page
within a second of the open (or of live control coming back): "WAITING FOR JANK...". Nothing of ours is drawn alone over
the page (the moving controls, the scope, the meters wait while it is open); live control's MESSAGE (54) still shows over
it. A stock dialog or the screen saver closes it (`page.c dialog_yield`, reason 4).

### Keys while the page is open (`jk_pop`, from `rec.c smp_ui_pop`, after the stock-question test)

| key | |
|---|---|
| NO 12 | taken from stock (its repeats and release too); the page closes here (reason 1, the OPEN push says so), never pushed (the User, 2026-12-01: "no should exit") |
| UP 11, DOWN 14, LEFT 13, RIGHT 15 (jank's navigation: jank reads LEFT as its NO, a level back, RIGHT as its YES), YES 10, FUNC 17, the encoder pushes 41..48 | taken from stock; press (kind 1) and release (kind 2) pushed; repeats dropped |
| encoders A..H turned | taken; pushed as kind 3, code 1..8, the delta (s8) |
| the [TRIG] keys, KEYBOARD 18, RECORD 19, PLAY 20, STOP 21 | stock's (the page stays open) |
| any other key: the page keys 1..8 (SETTINGS included), TEMPO, TRK, PAGE, PTN, SONG, LEVEL, VOICE, ARP, PLUS, STACK, MINUS | the page closes (reason 1) and the key goes on to stock |

A key whose press the page took has its repeats and release taken too (the release pushed if its press was). With live
control off nothing is pushed. A turn right after an encoder's push is that push's wobble and is
held back before us (the routes popup's `mxp_seen`), as on every page.

### 62 JANK PAGE (host → DN2)

`u8 flags (bit 0 CLOSE, bit 1 line 0 is a title, bits 2..7 0), u8 sel (0..n − 1, 255 none), u8 cursor column (0..31, 255
none), u8 n (0..7), n × {u8 len, (len & 31) characters 0x20..0x7e}` → no data. CLOSE: the page closes (reason 2), the
rest is ignored (the flags byte alone is enough). Status 2: an unknown flag, n over 7, sel ≥ n (not 255), a cursor over 31
(not 255), a len byte with bit 5 set, or with bits 6 and 7 both set, a character outside 0x20..0x7e, missing or extra
bytes. Max body 228 B.

A line's len byte (stage 9b, 2026-11-26; the User via jank: "Right edge, as jank"):

| bits | |
|---|---|
| 0..4 | the length, 0..31 |
| 5 | 0 (else status 2) |
| 6 | the line centred between x 1 and 126 (its first pixel at 1 + (126 − width) / 2, rounded down) |
| 7 | split at its FIRST double space: the part before drawn at the left (from x 2), the part after right-aligned (its last pixel at x 126); the two spaces are not drawn. No double space: a plain line. Too long for both: the left part's last characters are dropped (whole characters) so that at least 2 dark columns stay between the parts; the right part is never cut (wider than the whole line alone, its first characters go and the left part with them) |
| 6 and 7 | status 2 |
| neither | at the left, as before |

The cursor column counts in the line as sent: on a split line it includes the two spaces; on either of them the cell is
drawn at the end of the left part (where a character after it would start); past the end of a split line there is no
room by x 126, so no cell. Example: `0x80 | 20, "LINK TRANSPORT  BOTH"` draws "LINK TRANSPORT" from x 2 and "BOTH" ending at
x 126. The MIDI task checks it
whole and copies it for the UI pass (masked); the pass shows it when the page is open (a page received while it is closed
is not shown: the next open waits for a new one, which jank sends on the OPEN push).

### 63 JANK KEY (push, `0xBF`)

`u16 push seq, 0xBF, 0, u8 n (1..8), n × {u8 kind (1 down, 2 up, 3 turn), u8 code, s8 delta}`. Events wait in a ring of 16
(the UI task's); one push takes up to 8. Events lost (the ring full, or not yet pushed when live control ends or the page
closes) are counted.

### 64 JANK OPEN (push `0xC0`; a request 64 reads the same)

`u8 open, u8 reason, u16 pages drawn (since power-on)`. Reasons: 0 opened from the menu, 1 closed by a key, 2 closed by 62
CLOSE, 3 live control lost while open (the page stays, NOT CONNECTED; pushed as open 1, reason 3 when live control is
back), 4 closed by a stock dialog or the screen saver. Pushed at every change, and again every second while the page is
open and no page has come since the open (or since live control came back).

### 65 LINK MODE (host → DN2) and 66 LINK REQUEST (push `0xC2`)

| op | args | |
|---|---|---|
| 0 OFF | none | link mode off; the pending start and its LED dropped |
| 1 ON | none | link mode on (off at power-on) |
| 2 PENDING | `u16 ms, u8 request id` | acks that start request (no re-send); `ms` to the bar is kept |
| 3 CANCEL | none | the pending start dropped (no re-send) |
| 4 ACK | `u8 request id` | acks that stop request (no re-send) |
| 255 READ | none | → `u8 on, u8 pending, u8 transport (0 stopped, 1 playing, 2 paused)` |

Status 2: another op or the wrong length; 5: four writes already waiting. Writes are applied at the next UI pass.

66: `u16 push seq, 0xC2, 0, u8 op (0 stop, 1 start), u8 flags (bit 0 RECORD held, bit 1 a second STOP within 400 ms of
the last stop request, bit 2 it was paused), u8 transport, u8 request id (wraps)`. Pushed at the UI pass of the press,
again once 500 ms later unless acked (65 PENDING / ACK with its id, 65 CANCEL, or the transport moved as asked: a start
playing; a stop no longer playing and not in its old state).

The keys while link mode is on (and live control on), a fresh press, FUNC not held (`lk_pop`, before `jk_pop`):

| press | when | DN2 |
|---|---|---|
| PLAY | stopped or paused | start request (op 1; flag 4 when paused); a start pending |
| RECORD held + PLAY | stopped or paused | start request, flag 1 (jank: RECORD 58 op 1, then MIDI START) |
| PLAY | playing | stop request (op 0) |
| STOP | playing, paused, or a start pending | stop request (flag 2 for a second within 400 ms); the pending start ends |
| STOP | stopped, nothing pending | stock's |
| PLAY | live recording running | stock's (punch-out) |
| RECORD held + PLAY | playing | stock's |
| PLAY with STOP held; FUNC + PLAY / STOP; RECORD + STOP | any | stock's |

A taken key's repeats and release are taken too. jank's TRANSPORT 61 and MIDI START / STOP never pass the key queue (no
loop). **Stock's [RECORD] press toggles GRID RECORDING** (TransportView `0x40072d2e..0x40072db0`, not live, not step
recording [R]): with RECORD held + PLAY taken, GRID RECORDING stays on until jank's RECORD 58 op 1, which turns it off as
[RECORD] + [PLAY] does; after a CANCEL it stays on, as after a lone [RECORD] press.

While a start is pending **the PLAY LED blinks green**: ours, the compose's view walk (`rec.c bn_led_walk`) claims PLAY
(logical 11) first, (2, 33) and (1, 1) in turn, 250 ms each, `LED_DIRTY` at each change. Stock 1.12 does not blink an
LED by its mode: `LED_SET 0x4002c318` keeps the mode only for its "claimed" test and mode 1's forced backlight, and the
driver `0x40132428` sends `[0xB9, phys, value]` alone [R]; with mode 3 the emulator's driver value stayed 33 for 0.6 s
[M]. The notice "LINK: START AT BAR" in live control's MESSAGE box (msg.c `lc_msg_local`, 2 s, as usbnote.c; the User, 2026-12-03: not stock's title-bar line) at the press's UI pass. The pending start
ends when the sequencer plays, on CANCEL, on a STOP press, after 10 s, or when link mode goes off.

Link mode is off at power-on; it is cleared, with the pending start and the LED, at the first UI pass after live control
ends (LIVE OFF, the 10 s lease, REMOTE CONTROL OFF, USB down): [PLAY] / [STOP] are stock's again and a new 65 ON is
needed. Nothing here writes TRANSPORT / CLOCK RECEIVE.

### Pushes

All pushes (47, 63, 64, 66) share one `u16` push seq (LIVE STATUS bytes 29..30) and go out from `lc_poll`, at most one a
UI pass, only while live control is on, USB up and stock's ring has room: LINK REQUEST first, then JANK OPEN, then JANK
KEY, then the notes.

### LIVE STATUS, protocol 8 (116 bytes)

The 89 bytes of protocol 7 at their offsets, then (bytes 89..115): `u8 jank open, u8 jank reason, u8 the page's sel (255
none or no page), u16 pages drawn, u32 pages received, u32 key events pushed, u32 key events lost, u8 link on, u8 start
pending, u8 last request op (255 none), u8 its flags, u8 its id, u8 acked, u32 requests made`.

### Cost (ColdFire) [I]

Page closed and link mode off: two short tests in `smp_ui_pop` (the taken masks, the open byte), one in `wr_screen`, a
few in `jk_poll` and `lk_poll` a pass. Open: the 7-line draw whenever stock draws (a page, a key, the waiting texts ask
for one). While a start is pending the PLAY LED asks a compose every 250 ms. Not counted in the emulator.

### What the gate checks (`livectl`, `scripts/emu_live_ctl9.py`, runs `jank`, `jankref`, `link`)

All from the stock-booted snapshot (`ui1200M`), every SysEx captured at stock's sender.

- `jank` (the build) and `jankref` (the stock image): SETTINGS opened by its key, the menu's own rebuild asked (the
  cursor kept), UP to the top, then DOWN: the cursor and the rows' pixels (the scroll bar, x ≥ 120, aside) equal in
  both runs, every step (protocol 23: no host, no JANK row, `jk_rows` 0). Then on the build: LIVE ON `{1, 0x01}`: still
  no row, no rebuild; LIVE ON `{1, 0x41}` with SETTINGS open: one rebuild at once (`jk_rebuilds` 1, `jk_rows` 1), the
  cursor kept, one more DOWN reaches JANK (8). Later: LIVE OFF while the page is open (closed, reason 3, nothing pushed,
  the row gone, the cursor on SYSTEM, the list stock's), LIVE ON `{1, 0x41}` (the row back, no OPEN push), the bit
  dropped with `{1, 0x01}` while open (closed, OPEN (0, 3) pushed, the row gone), the lease run out while open (closed,
  the row gone), the host coming with SETTINGS closed (no rebuild then, the row when it opens). The NOT CONNECTED
  screen is no longer reached from the menu (its old checks are gone).
- `jank`, after that: 62 / 64 before LIVE ON (4); LIVE ON (protocol 24, 131 bytes) as above; ten bad pages (2); 63 and 66 as requests (2);
  YES: one OPEN push (1, 0); a second on: WAITING drawn alone, OPEN pushed again; a page (title, six lines, the third
  selected, no cursor, a line of 31 "@" and one of 31 "1"): the rule a full row, the title drawn, the selected
  band at least 60 % lit and its edge columns dark, the long lines ending at column 121..126, column 127 dark but for
  the rule; a page with no title and no selection; stage 9b: len bytes with bit 5, with bits 6 and 7, refused (2); a
  page of a centred line, a split line, a split line too long, a split line with no double space beside the same line
  plain, and "A  B  C": the lit columns exactly where the font's widths put them (the centred line's first and last,
  the split parts' first and last, the right parts' last at 126, the long line's left part cut to whole characters
  with no lit column in the gap, the first double space the one that splits), the no-double-space line pixel for pixel
  the plain one, column 127 dark; the cursor, against the same page with no selection, the pixels that changed exactly
  the cell's (a plain line's character, past the end, a split line's left and right parts, both of its double spaces,
  a centred line), none for a character not drawn, the whole line with no cursor; A turned +1 and −2, then UP, DOWN,
  LEFT, RIGHT, YES, NO, FUNC, A's push tapped, DOWN held 400 periods, a [TRIG] key: the KEY pushes are exactly the turns
  (summing to −1), then each key's press and release in order, one press and one release for the held key, nothing for
  the [TRIG] key; the menu's cursor unchanged, the page still open; the TRIG page key: closed (reason 1), pushed, SETTINGS
  gone (stock took the key); reopened, 62 CLOSE: OPEN (1, 0) then (0, 2); the host's ends listed above; the screen
  saver (stock's own count, set just short): the TimeoutView up, the page closed (reason 4, pushed), the glass black and
  still black 600 periods on, a key wakes it with the page closed; every push's seq one more than the last.
- `link` (the build): 65 before LIVE ON (4), bad ops (2), READ; then each row of the table above twice from the same
  state (TRANSPORT 61, RECORD 58, GRID RECORDING off by stock's setter): link mode off, the control (stock's own keys),
  and on. A host row pushes exactly its request (op, flags, transport) with a new id, and nothing of stock's transport
  runs (start `0x400d806a`, stop `0x400d97ca`, pause `0x400d929c` not called; the running words and the live recording
  state unchanged; a RECORD press's own GRID toggle aside). A stock row pushes nothing and ends exactly as with link mode
  off (running words, live recording, the record object's `+616..+627`, the calls of stock's start / stop / pause / live
  recording setter). Then: a start pending: the LED claimed, the driver's PLAY value seen both 33 and 1 over 900 periods,
  the notice "LINK: START AT BAR", the request pushed once more 500 ms on and then never; PENDING with its id: no re-send,
  `ms` kept; MIDI START (stock's handler): playing, nothing pending, the LED no longer claimed; a stop request ACKed: no
  re-send; a stop request ended by MIDI STOP + TRANSPORT 61 STOP: acked, no re-send; CANCEL: no re-send, nothing pending;
  STOP while pending: a stop request (transport 0), nothing pending; the 10 s end (FRAMES moved, the lease renewed);
  LIVE OFF: link mode off, [PLAY] starts the sequencer by stock's start, nothing pushed; LIVE ON again: link mode still
  off.

Measured with it [M] (the dev build on main 5c45329d + stage 9, `jank` / `jankref` / `link` all PASS): SETTINGS walked
0..7 the same as stock's, rows' pixels equal, JANK at 8; the page's rule 128 pixels, the selected band 88 % lit, the
cursor cell 22 %, the 31 "@" line ending at column 126 (21 characters drawn), the 31 "1" at 124 (all 31); 28 pushes in
seq 0..27; the saver: glass black, page closed, OPEN (0, 4) pushed; the 14 LINK MODE rows as specified (stock's rows
equal to link mode off in words, live recording, the record object and stock's calls); the PLAY LED's driver value 33
and 1 in turn; the request re-sent once (same id) and never again.


Measured with stage 9b [M] (the dev build on main 7dfde5af + 9b, `jank` PASS): the centred "CENTRE" at x 52..74, the
split "LINK TRANSPORT  BOTH" at 2..54 and 112..126, 18 of the 22 "@" kept before "VAL" (116..126), "A  B  C" split at
its first double space; every cursor cell's pixels exactly the 4 columns × 8 rows expected (1,008 for the line).
(The first try drew the right parts ending at x 125: caught by this check, fixed.)

Not covered: the DN2 itself (jank's own side: the page it sends, its MIDI START on the bar); the long key hold's
auto-repeat as jank does it; the dialogs other than the screen saver (the `dialogs` step covers that nothing of ours
shows over them; the page closes by the same `dialog_yield`).

## Stage 10: PAGES, the loop selector (2026-11-29, `csrc/livectl/set.c`, `live.c`; `scripts/emu_live_ctl10.py`)

The Launchpad's loop selector (the lower right quarter of its step mode) sets which pages of the pattern the Digitone plays.
LIVE STATUS reports protocol 9 (117 bytes). Branch `claude/lp-loops`, not merged, not on the DN2.

### 67 PAGES

Request `u8 mask` (bit i = page i + 1 = TRIG 9 + i; 0 = every page) -> reply `u8 mask`, **the mask asked, an echo** made in the
MIDI task. The write is queued like SCALE SET (the same 16-deep queue) and applied by the UI task at its next pass, with
stock's own calls, in this order: `0x4003b5b0(PM, mask)`, `0x400d907a(-1)`, then LED_DIRTY. PM = `0x4003efa8(APP())`, the UI
pattern's model; `0x4003b5b0` stores the byte at PM + 0x938 (read back by `0x4003b6a0`) and writes each of the 16 tracks'
playlist (track data + 0x5a4 the count N, + 0x5a5 + 2 i the steps, u16 big-endian, clipped to the track's length); `0x400d907a(-1)`
seeks every track's next notes again. These are the three calls stock's TRIG 9-16 handler (PAGE held, GRID RECORDING; code
`0x4006bf5c..0x4006bf86`) makes after it XORs one bit; PAGE + NO makes the same calls with mask 0.

- Status 2: no argument (any mask byte is accepted). Status 4: live control off (7 with REMOTE CONTROL OFF, as every live request).
  Status 5: 16 writes already queued.
- **A refused PAGES shows by the mask not changing, not by a status** (the check is made in the UI pass, as SCALE SET's): the UI
  pattern is not the playing one, the pattern's model is not the sequencer's. It is counted in LIVE STATUS's refused word
  (bytes 68..71, shared with the stage 6 writes). The host reads the mask back (STEPS byte 104 or LIVE STATUS byte 116).
- A mask whose pages all lie past the pattern's length stores the byte and writes N = 0: everything plays.

### Where the mask is read

- **STEPS (46): data[104]** = the mask, one byte after the 8-byte header and the 16 step entries: the answer is **105 bytes**.
  An old firmware answers 104: a host reads "no byte" as mask 0. The header and the entries do not move.
- **LIVE STATUS (44): protocol 9, 117 bytes; the mask is byte 116**, after protocol 8's bytes (89..115 are protocol 8's JANK and
  LINK parts and do not move). A host reads it only when the answer has 117 bytes (protocol 9).
- Both report the mask of the UI pattern **only while it is the playing pattern**, else 0.
- **STEPS' `playing step` is the MAPPED step**: when N (track data + 0x5a4) is not 0 it is `list[raw mod N]` as the note
  builders play it (`0x400d8812`, `0x400d8d14` map the step the same way; the counter 0x42c5b964 + t still runs over the
  track's full length). With N = 0 it is the counter, as before.
- **jank mismatch to reconcile (jank not touched here):** jank's `jank_dn2live.h` reads the LIVE STATUS mask at byte 89
  (`JDL_P7_LOOP_BYTE`), valid when the answer is over 89 bytes. Protocol 8 already uses byte 89 (jank open), so on
  this firmware that byte is not the mask. jank should read byte 116, when the answer is 117 bytes. STEPS byte 104 agrees.

### Measured [M] (`emu_live_ctl10.py`, the throwaway build, 64-step pattern, a trig and its own note entry on every step of tracks 1 and 3)

The check reads what the stock note builders really play (their first note entry, where the tick and the start call
them), so the mapping is the stock code's, not this code's reading of it.

- Masks 0x02, 0x05, 0x07, 0x30, 0x08 and 0: PM + 0x938 = the mask; every track's N and list as expected (one page: N 16,
  steps from 16; pages 1 + 3: N 32; page 4: steps from 48); the last `0x4003b5b0` call's mask the one asked; `0x400d907a(-1)`
  ran after it; the played steps equal list[raw mod N]; mask 0 clears (N 0, every step plays). Masks 0x30 (pages 5 and 6, past
  64 steps): byte 0x30, N 0, everything plays.
- Cost: 144 ColdFire instructions at most in one UI pass.
- **The 3-page / 64-step quirk is real.** Mask 0x07 gives N = 48. The counter runs 0..63, and 48..63 map to list[0..15]: raw 47
  plays step 47, raw 48 plays step 0, raw 63 plays step 15. Three pages of a 64-step pattern therefore play P1 P2 P3 P1 and
  then wrap, P1 twice per loop. The same happens for any N that does not divide the length. **Options for jank:** offer only
  page sets whose step count divides the length (1, 2 or 4 pages of 4, or 1 or 2 of a 32-step pattern: a contiguous range
  starting at a multiple of its own size), or warn; or the Digitone builds the list itself to the pattern's length (not done:
  stock's `0x4005147a` is called unchanged).
- UI pattern change (stopped: PTN + TRIG moves the sequencer's pattern with the UI's, so UI and playing stay the same; a PAGES queued before the change is applied at the next UI pass, about 1 frame, to the pattern shown then if it is the playing one, else refused): the new pattern's byte is 0 (the model's constructor), the old pattern's model keeps its mask (5) and its
  lists (32) while the sequencer plays it, and **coming back to it** the byte reads 0 and N is 0 on every track: no stale
  playlist stays behind with a zero mask.
- Stock's panel gesture: see "What the check does", below.

### What the check does

Two runs on the stock-booted snapshot, compared by the gate: the build (cmd 67) and the stock image. The stock run presses
[RECORD] (GRID RECORDING), holds [PAGE], presses TRIG 9 + i for each bit that differs ([NO] for 0), and, **when that does not
set the mask in the emulator, calls the same two stock functions directly** (`panel_gesture_failed_for` says which masks;
**measured: the panel gesture set none of the 8 masks in the emulator**, so the stock control is the direct call of stock's two
functions; the conditions the handler tests (the record object's +617 and +624, a flag on the object at a2[120] + 68) were not
identified). The played-step comparison does not depend on it: those are the stock note builders' own results in both runs. In both runs: the byte, the 16 lists, the 54 LEDs, the last set and
re-seek calls, the start records, and the steps the stock builders play for 40 calls a track (88 for the quirk) after PLAY (a tick whose builder made no record is skipped: at least two thirds of the calls must show a step; on the stock image, with no mask set too, track 1's builder made no record at raw steps 9, 12, 13 and 24..29, not understood, not on the build run).
Build only: STEPS at three points of the run (the mapped step equals the builder's step at that moment, byte 104 = the mask),
LIVE STATUS (protocol 9, 117 bytes, byte 116), status 4 before LIVE ON and after LIVE OFF, status 2 with no argument, the UI
pattern not the playing one (the counted refusal, nothing written). Not checked on the DN2.

## Stage 11: LOOP and LENGTH, the Launchpad's step loop (2026-11-29, `csrc/livectl/set.c`, `live.c`; `scripts/emu_live_ctl11.py`)

Version 2 of the Launchpad's loop selector (the lower right 4 x 4 pads: blocks of 8 steps, up to 128; a range of blocks loops
those steps; a double tap loops one block; a range past the clip's end extends the clip). The Digitone side is two requests and
two bytes in each read. LIVE STATUS reports protocol 10 (119 bytes). Branch `claude/lp-loops-steps`, not merged, not on the DN2.

### 68 LOOP, 69 LENGTH

- **68 LOOP** request `u8 start_step` (0..127), `u8 len_steps` (0..128; 0 = clear: every step plays) -> reply the same two bytes (an
  echo; the loop applied is read back from STEPS / LIVE STATUS). Pattern-wide (every track). Queued with the other writes (the same
  16-deep queue) and applied by the UI task, with the same guards as PAGES: live control on (status 4, 7 with REMOTE CONTROL OFF),
  the UI pattern must be the playing one, else it is refused and counted in the refused word (LIVE STATUS bytes 68..71), nothing is
  written. Status 2: a missing argument, start above 127, length above 128. Status 5: 16 writes already queued.
- **69 LENGTH** request `u8 track` (255 = the pattern's length for every track; 0..15 one track, only while the pattern is in
  per-track length mode), `u8 steps` (1..128) -> reply the same two bytes. Status 2 for steps 0 or above 128, a track above 15 other
  than 255, and a single track while the pattern has one length for all (what stock's PAGE SETUP has no control for); 4 and 5 as above.
  Applied by stock's own setter `0x4003b620(pattern model, track, steps)`, the call PAGE SETUP's encoder makes: pattern-wide mode it
  sets the pattern's length (`0x4003a6c2`), per-track mode it sets that track's (`0x4004fd8c`). Stock keeps 2 as the least length
  (steps 1 is stored as 2). 255 in per-track mode calls the setter for each of the 16 tracks; in the other mode it calls it 16 times
  with the same result.
- **New steps are not cleared.** Stock keeps the steps past a clip's length in the pattern; a clip shortened and made longer again
  shows them again. A clip longer than it ever was has empty new steps. The host that wants empty new steps over steps that were cut
  off has to erase them (ERASE / STEP).

### How the loop is played

Stock keeps one mask byte per pattern (pattern model + 0x938) and writes from it each track's played list (track data + 0x5a4 the
count N, + 0x5a5 + 2 i the steps, u16 big-endian); the note builders play `list[raw step mod N]`. A loop needs a list of steps, not
pages, so the UI pass writes the lists itself: for every track the steps `start .. start + len - 1` that are below that track's
length (stock's getter `0x4004f896`), then the byte (the pages the loop touches, below), then `0x400d907a(-1)` and the redraw, as
PAGES. A loop never reaches past a track's length (measured for every track, in per-track mode too). Steps past 127 do not exist: a
length above `128 - start` is cut to that.

- **The page byte** (STEPS 104, LIVE STATUS 116, the Digitone's own green TRIG display) is the pages the loop touches, 0 = all
  (nothing looped). A loop of 8 steps from step 8 gives 0x01; 56..71 gives 0x18.
- **A loop wholly past a track's length** leaves that track with N = 0: everything plays (stock's page set does the same). The loop
  is still the loop asked and is still reported (80 + 8 in a 64-step clip: byte 0x20, all lists empty).
- **A length change keeps the loop.** Stock's per-track length setter calls its page setter again with the stored byte, which
  overwrites the lists with whole pages. The loop is therefore written again after every LENGTH, clipped to the new lengths: a
  shortened clip clips it (32+16 in 64 steps, shortened to 40: steps 32..39), a clip shortened below it leaves N = 0, and made longer
  again the loop is back (32..39). Measured with `emu_live_ctl11.py`.
- **A loop is the loop only while the byte says so.** The host's loop is remembered (start, length, the byte it wrote). STEPS and
  LIVE STATUS report it only when the pattern's byte still is that one: PAGES (67) or stock's panel gesture sets another byte and the
  loop reads 0, 0. A UI pattern change gives the new pattern a byte of 0 (its constructor); the loop reads 0, 0 there and also after
  coming back (the old pattern's byte reads 0 and its lists N = 0: no stale list stays).
- **The quirk, unchanged from PAGES:** a loop whose length N does not divide the track's length replays wrongly at the end: the
  counter runs over the whole length, raw steps past N k map to `list[0..]`. 8 + 24 in 64 steps plays steps 8..31 and then, for raw
  steps 24..47, 8..31 again, and 48..63 plays 8..23. The Launchpad offers only lengths that divide the clip's length (8, 16, 32 of
  64). It does not crash for others (measured).

### Where it is read (protocol 10)

- **STEPS (46): 107 bytes.** data[104] = the page byte (as protocol 9), **data[105] = loop start step, data[106] = loop length in
  steps (0 = no loop)**. The header and the 16 step entries do not move.
- **LIVE STATUS (44): protocol 10, 119 bytes**: byte 116 = the page byte (protocol 9), **byte 117 = loop start, byte 118 = loop
  length**. Bytes 0..115 do not move.
- An old reader (protocol 9: STEPS 105 bytes, LIVE STATUS 117) reads the same positions for everything it knew; it only sees two
  more bytes at the end. A client that insists the protocol byte is exactly 9 would stop: protocol is now 10 (jank's reader and
  every `emu_live_ctl*` check were moved to 10 / 119 here). Both read the loop of the UI pattern only while it is the playing one.

### Measured [M] (`emu_live_ctl11.py`; the build against the stock image from the same snapshot)

- Positives, each with a control (the same pattern played with no loop: every step 0..63 plays, so a step left out would show):
  8 steps from 8 in 64 steps and in 16 steps; 16 from 16; 32 from 32; the whole 64; 16 from 56 (clipped to 56..63); 8 from 80
  (nothing clipped in, all play); 24 from 8 (the quirk); cleared. List, byte, the played steps (equal to `list[raw mod N]`, with the
  loosened check of PAGES unchanged: at least two thirds of the calls show a step), STEPS' playing step equal to the builders'.
- Against stock's own results the same rows where a loop is a set of whole pages (16, 32, whole, clear, 16-step control): the byte,
  every list, the LEDs, the re-seek and the steps played are the same on both images; the lengths (pattern-wide, 255 and one
  track in per-track mode) are the same as stock's own `0x4003b620` leaves.
- LENGTH 16 -> 48 under a loop (8+8): stays, written again; then 8 steps from 32 in the new area; shrunk past it: all lists N = 0,
  loop still reported; out again: back. Per-track lengths: 255 sets all 16, one track sets one; a loop clipped per track (track 3
  of 16 steps with 16+16 loops: N = 0, the track with 32 steps N = 16).
- Status 2 for the 11 bad requests, 4 before LIVE ON and after LIVE OFF, 5 for the 17th queued (LOOP and LENGTH); the refusal with the
  UI pattern not the playing one: refused word +1, the model, its lists, the lengths and the 2400 bytes of the model unchanged.
- Cost: see the report line `cost` of the run: a UI pass that drains 16 queued writes at most 49,328 ColdFire instructions of ours
  (about 3,000 for one loop of 16 steps); PAGES' own pass stays at stock's calls.

## Stage 12: change signals, so the host need not poll (2026-11-30, `csrc/livectl/chg.c`, `hooks.S`; `scripts/emu_live_ctl13.py`)

The Launchpad host (jank) re-reads STEPS to find out what changed. Stage 12 adds five bytes to LIVE STATUS that change when
something it shows changes, so it reads one cheap answer and fetches only then. LIVE STATUS reported **protocol 11, 124 bytes** here (protocol 12, 125 bytes since stage 13, below);
bytes 0..118 do not move. A host reads the new bytes only when the answer has 124 bytes. (`jank_dn2live`'s reader should check
protocol 11 / 124 bytes for these; a reader that insists on protocol 10 stops, as with every earlier bump.) Not on the DN2 yet.

| byte | meaning |
|---|---|
| 119 | **edit counter**, u8, wraps: any change of the UI pattern's steps, trigs, notes, p-locks (see "what it covers") or a UI pattern change |
| 120 | **the active track**, 0..15 (stock's UI track, read when the answer is made) |
| 121 | **mute / solo counter**, u8, wraps: the mute mask or the solo mask changed |
| 122 | **loop / length counter**, u8, wraps: the played-page byte, the loop (as bytes 116..118 report it), the pattern's length, its per-track mode or any track's length changed |
| 123 | the UI pattern's index 0..127 (255 out of range) |

A host compares each counter with the last it saw; the value itself means nothing. The first read after power-on is a baseline.
Bytes 121 and 122 are made by the UI pass (every pass, live control on or not): they follow a change within one pass (a few
tens of ms). Byte 119 follows an edit at once (the hook) or, for a UI pattern change, within one pass.

### Where each is hooked

- **Edit counter, the hook:** stock's models send every view a **change notice**, vtable slot 16 (the trig toggle 0x40054690, the
  per-step setters 0x40051c34 .. 0x400523xx, the pool operations 0x4004f5xx / 0x4004faxx, the track swap 0x40041cc0 end
  in `obj->vtable[16](obj, event)`, event 0x401dec48 "step N changed" or 0). Two vtable words are patched
  (coldfire.py `LC_VT_SLOTS`): the track model class's slot (0x401def50, stock 0x40052ed2, a `jmp 0x4019bda4`) and the pattern
  model class's (0x401dc688, stock 0x4003c51a) -> `lc_edit_trk` / `lc_edit_pat` (hooks.S): `lea lc_edits,%a0 ; addq.l #1,(%a0)`
  then a `jmp` to stock's own function (the notice's callers pass everything on the stack; a0 held the function pointer and is
  dead). Five instructions' worth of bytes: 14 bytes each. Stock's bytes at 0x40052ed2, 0x4003c51a and 0x4019bda4 are checked at
  build time (`LC_GUARDS`) and the two vtable words are the `edit` calls' stock bytes.
- **STEP's note bytes:** edit.c writes the entry's note, velocity and length itself, past stock's notice: it adds one to
  `lc_edits` after them (inside its masked write).
- **UI pattern change:** stock switches models without a change notice (measured: PTN + TRIG sends none), so the UI pass
  (`lc_chg_poll`) compares the UI pattern word (0x42432a81) and bumps the edit counter.
- **Mute / solo, loop / length:** no hook. The UI pass compares the settings' mute and solo words (0x42432a85, 0x42432a89), the
  three bytes `lc_loop_put` already reports (mask, loop start, length) and the playing pattern's length, mode and 16 track lengths
  (18 words) with the last pass's. About 520 ColdFire instructions of ours in the pass (measured), no pattern data is scanned.

### What it covers and what it does not

- Covers (measured, `emu_live_ctl13.py`): STEP set / note / clear; stock's own trig toggle and step byte setter called directly;
  the panel's GRID RECORDING [TRIG]; a UI pattern change and back; MUTE SET / SOLO (57) and stock's own setters; PAGES, LOOP,
  LENGTH; TRACK. Each moves exactly its counter(s) (the mix counter does not move on a step edit, and so on); nothing moves
  stopped or playing with no action (controls, 120 periods each).
- Does **not** cover: a write to the pattern that does not end in a change notice (none was found, but not every stock
  edit path was exercised: copy / paste / clear / the track swap and live recording's writes were read in the code, not driven),
  a loop kept the same but whose reported bytes are 0 (UI pattern not the playing one: LIVE STATUS reports none then), a
  project load. A counter may also move for a change that leaves the data equal (a trig toggled twice moves it twice).
  An edit counter on the **UI** pattern; STEPS reads the **playing** pattern (the same while the User edits what plays).
- The u8 wraps: two reads 256 changes apart look equal. A host that polls at least every few seconds is safe in practice.
- The notes push (47) is unchanged: it gains no trailer (an unknown host's length check could stop on it).

### Measured [M] (`emu_live_ctl13.py`)

Counters after each action (the whole table is in the run's log): see the check. Cost: `lc_chg_poll` about 520 instructions a UI pass;
the hooks 3 instructions a change notice (a notice is sent by an edit only: none in 120 idle or playing periods).

## Stage 13: the mixer counter, protocol 12 (2026-11-30, `csrc/livectl/chg.c`; `scripts/emu_live_ctl13.py`)

Stage 12 left the faders out: the host polled MIXER every 2 s to see a volume, pan or send move. Stage 13 adds ONE byte. LIVE STATUS
reports **protocol 12, 125 bytes**; bytes 0..123 do not move.

| byte | meaning |
|---|---|
| 124 | **mixer counter**, u8, wraps: any track's VOL, PAN, DEL, REV, CHR or LEVEL changed (the six bytes per track that MIXER reports, 96 in all) |

Made by the UI pass (`lc_chg_poll`, every pass, live control on or not): it reads the 16 tracks' six values from the playing kit exactly
as `mixer()` in live.c does (kit pointer + 52 + 1163 * track + slot 90 / 89 / 86 / 87 / 88, and the kit's LEVEL word) and compares them with
the last pass's copy (`chg_fad`, 96 bytes). A difference bumps `lc_fadchg`. It follows any cause that changes those kit bytes (panel
encoder, MIXER SET, a pattern or kit load) within one pass (a few tens of ms). Nothing in the audio or tick path; no stock hook (a hook
on the sound model's writes would miss a kit load). The first pass is the baseline. A host reads the byte only when the answer has 125
bytes (protocol 12); the mute / solo counter (121) stays as it was.

Cost: **`lc_chg_poll` measured 2,728 ColdFire instructions per UI pass (at most 2,737; 326 passes, `emu_live_ctl13.py` `cost`), of which about 2,200 are stage 13's** (stage 12's part was about 520). About 25 instructions a byte; a table-driven or word-wise compare could cut it if the pass budget needs it. Memory: `chg_fad` 96 bytes of data, `lc_fadchg` 1 byte.

Measured [M] (`emu_live_ctl13.py`, extended in place): MIXER SET of each of the six params moves byte 124 and no other counter; setting
the same value again moves nothing; the panel's own AMP page VOL encoder moves it; step edits, mute / solo, loop / length, track and
pattern changes do not move it (controls, stopped and playing, 120 periods each).

Not covered: a kit change the playing kit pointer does not show (the kit pointer is the ISR's copy, as MIXER reads it).

## Stage 14: PRESET (72), "Load in current track" (2026-11-30, `csrc/livectl/preset.c`; `scripts/emu_live_ctl14.py`, gate step `presettrack`)

Design: `docs/design/ui/preset-to-track.md`. A +Drive preset goes into a track as a preview; the DN2's YES keeps it, NO (or the host's
DISCARD) puts the track's own sound back. LIVE STATUS reports **protocol 13** (12 is stage 13's mixer counter, byte 124), no new
bytes: a manager checks the protocol for the command; a build without it answers 72 with status 2. Not on the DN2 yet.

| op | args | reply data |
|---|---|---|
| 0 LOAD | `u8 0, u8 bank (0..7 = A..H), u16 slot (1..256), u8 track (0..15, 255 = the active track)` | `u8 state (2: queued), u8 track (0-based), u8 0, 16 x 0` |
| 1 KEEP | `u8 1` | `u8 0, u8 was` |
| 2 DISCARD | `u8 2` | `u8 0, u8 was` |
| 3 STATE | `u8 3` | `u8 state (0 none, 1 pending, 2 a LOAD queued), u8 track (0-based), u16 seconds pending, u8 how it last ended, u8 machine, name[16] (ASCII, NUL padded)` |

`how`: 0 none, 1 kept by the host, 2 discarded by the host, 3 kept on the DN2 (YES), 4 discarded on the DN2 (NO), 5 dropped (the kit or
the UI pattern changed under it: nothing restored), 6 refused (not now), 7 the slot is empty or unreadable (nothing changed).

- **Live request rules as every write:** any 72 refreshes the 10 s lease (every request does while REMOTE CONTROL is on); live control off
  (no LIVE ON, or the lease ended): status 4 for **every op, STATE included** (a manager turns live control on, reads, and off again);
  REMOTE CONTROL OFF status 7; bad arguments status 2; the queue (4) full status 5. LIVE ON is `44 [1, 1]` (sub 1, want 1): the second
  byte is the wanted state, 0 turns it off.
- **Statuses against the design:** 3 (the slot is empty) and the machine / dialog refusals are decided in the UI task, where stock's
  library and its views live, so LOAD answers status 0 "queued" and the outcome is STATE's `how` (7 empty, 6 refused) after the next
  UI pass (the manager polls STATE once a second anyway). **Status 6 is answered at once** only for the case the MIDI task can see: a
  LOAD on another track while a preview is pending. Everything else of the design's status 6 list comes as `how` 6: a stock question,
  a popup or the JANK page up, a MIDI or unreadable track. The reply's machine / name of LOAD are zero: they are in STATE once applied.
- **KEEP / DISCARD with nothing pending** answer status 0, `was` 0. Queued ops run in order, so LOAD then KEEP in one burst works.
- **One preview at a time, on one track.** A second LOAD on the same track while pending previews the new preset and keeps the first
  snapshot: DISCARD returns the track's own sound.
- **A link drop leaves the preview pending** (no timer): the modal stays up on the DN2 and its YES / NO answer it; the host reads STATE
  when it is back. Measured: many UI passes with live control off change nothing.
- **A project, kit or UI pattern change while pending:** detected at the next UI pass (the kit pointer 0x800052a0 or the UI pattern
  differs from the snapshot's): the preview is dropped, `how` 5, nothing restored. Stock's own project / kit load is **not** made to
  refuse (that needs a patch into stock's load paths, not cheap); the refusal is the manager's side: it greys its other loads while STATE is pending.
- **The modal** (`pt_draw`, page.c after the message): `PREVIEW TRACK n`, the name, `YES KEEP   NO DISCARD`; the unit's YES / NO are taken
  (`pt_pop`, rec.c, before the LINK MODE and JANK keys; a press's repeats and release go with it) only while a preview is pending and
  no stock question is up; every other key is stock's. A stock dialog or the saver hides the modal, the preview stays pending.

### How the load is done [M: read in the stock 1.12 disassembly, then run in the emulator]

The design's reading of the PRESET view's YES lambda `0x400b05a4` was wrong: that lambda **copies the track's sound out** (a SAVE: the
machine test for MIDI is there because a MIDI track has no sound to save; its memcpy is `(new object, track's sound, 0x48b)`, through
`0x40043f5e`). The load into a track is the SysEx "Received PRESET" path, `0x400d64c4` (case: library index <= 2047, track <= 15):

1. `lib = 0x4018e0a8()`; the loader is the library vtable + 48 = `0x4012f422`: arguments (lib, index) on the stack, **the result
   (shared pointer: live sound, control block) written through `%a0`**; it reads the sector with `0x4012e194(lib, stored 364 B, index)`,
   converts with `0x400dd34e(live, stored + 5)`; index above 2047 or an unreadable / empty sector: an empty result.
2. `0x40031ba4(kit, live sound, track)` with `kit` = app + 244 (the object `*(0x4018e89e() + 65624)` is, measured): checks the track,
   copies 1,163 bytes into the track's sound (through stock's memcpy, so the wishes record follows), runs the machine-change and filter
   notices (`0x40031880`, `0x40031a56`) and tells the views. Then the shared pointer is released (`0x401883ac(&control block)`).
3. The track's own live sound is at `kit + 0x6c + 960 t`, its vtable + 40 answers the data's address (what the set-sound reads).
4. The track's machine type: `0x4003134e(0x4003e41a(app), track)`, 4 = MIDI, -1 none.

DISCARD calls step 2 again with the snapshot as the sound (the same code that did the load undoes it). The library index is
`bank x 256 + slot - 1` **[I, not verified against a real library]**; the sound's name is 16 bytes at + 4 (`0x40043f5e` copies them), the
machine byte read at + 222 **[I]**.

### What the gate checks (`presettrack`, `scripts/emu_live_ctl14.py`, about 25 s, 2.1 GB peak)

The +Drive library is not in the emulator: the one routine that reads a preset's sector (`0x4012e194`) is a stub serving stored sounds
that stock's own SAVE made from a live sound; everything after it is stock's. Checked (43 checks): LOAD gives exactly the bytes stock's
own call of the loader plus the set-sound gives; DISCARD gives the original 1,163 bytes and the whole 23,921-byte kit back byte for byte;
KEEP; a second LOAD keeps the first snapshot; another track refused; a MIDI track refused (the kit of the snapshot has none: a stand-in
for the machine test says track 12 is MIDI); an empty slot (how 7); the unit's YES and NO; a link drop (STATE status 4, still pending after
many passes, NO answers it, pending again when the link is back); a UI pattern change drops it; the frame through `smp_rx` (status 0);
protocol 13, 125 bytes.

**Not verified (no hardware, no real library):** the index mapping, the machine byte, a real +Drive sector read, the wishes record
following the snapshot (the snapshot is a static buffer of ours: whether the wishes table tracks a copy into it is **not measured**),
the PRESET / SAVE / MANAGE views as "stock view up" (only a dialog, a question, the saver and the JANK page refuse), the modal's
look on the glass, and a preview made while stock's UI is mid-edit.


## Stage 15: the Launchpad's step commands (2026-11-30, `csrc/livectl/edit.c`; `scripts/emu_live_ctl15.py`; branch `claude/lpcmd`)

What the Launchpad (jank, `docs/launchpad.md`) needs of the Digitone, in the User's order: 1. a step's chord (STEP ops 3 ADD and 4 REMOVE,
the chord read), 2. step mute, 3. grid speed, 4. undo / redo. LIVE STATUS is not touched by this stage (no new byte: protocol and length
stay as main's (protocol 13 = PRESET), and the cue moves to protocol 14). Each command below is its own commit.

### 48 STEP, ops 3 ADD and 4 REMOVE (a step's chord)

Same request as STEP: `u8 track, u8 step, u8 op, u8 note, u8 vel, u8 len` -> `u8 track, u8 step, u8 op, u8 writes waiting`.

- **op 3 ADD** `note` (0..127), `vel` (1..127, 255 = the track's), `len` (0..127, 255 = the track's): on a step with a trig the note is
  appended to the chord (the first note stays the step's main note); a note already in the chord is left (status 0, nothing changes); on
  a step with no trig it is op 2 (the trig is placed, its entry takes the note). **Status 2 when the chord already holds 8 notes** and
  the note is not one of them (checked in the MIDI task against the playing pattern's data; a chord filled meanwhile by earlier queued
  writes is refused at the UI pass and counted in LIVE STATUS's refused word).
- **op 4 REMOVE** `note` (vel, len ignored): the first entry with that note goes; a note not in the chord, or a step with no trig:
  nothing (status 0). Removing the last note is stock's trig removal (`0x40054850(obj, step, 0)`: the trig, the entry and the locks go,
  as [TRIG] off in GRID RECORDING).
- Status 2 for an op over 4, a note over 127, a bad vel / len as STEP; 4 / 7 not live; 5 16 writes waiting (as STEP).

**How:** a step's chord is the pool chain `P_FIRST[16][128]` -> `P_NEXT[8192]` of 6-byte entries (`+2 note, +3 vel, +4 len, +5` a byte
the trig toggle writes 0) **[R]**. Stock has one routine that sets a step's WHOLE chord: `0x400350b6(note model = track object +48,
track = object +60, step, vector)`, the vector `{begin, end, cap}` of 4-byte records `{note, vel, len, +5}` **[R]**; it frees the step's
entries, allocates one per record with the pool's own allocator (`0x40034f26`), chains them, fills the entry bytes, clears the
allocation map's bits and tells the views (`0x401db75c` "chord of step N changed") **[R]**. The trig toggle's note-entry maker
(`0x400544d8`) calls it with one record (the track's NOTE, 255, 255, 0). ADD / REMOVE read the chain (`chord_get`), edit the records and
call that routine (`chord_put`), in the UI pass, between two ticks, as every STEP write (`lc_edit_poll`).

### 74 STEP NOTES (read, all of a step's notes)

STEPS (46) gives only the step's first entry and a count; the Digitone's data holds the whole chord, so no STEPS change is needed:
a new read-only request, answered in the MIDI task like STEPS (no live lease needed, only REMOTE CONTROL ON; status 7 otherwise).

`u8 track (0..15), u8 step (0..127)` -> `u8 track, u8 step, u8 n (0..8)`, then `n x {u8 note, u8 vel, u8 len}` (3 + 3n bytes, at most 27):
the step's chord in its order, the first being the step's main note (STEPS' note). vel / len as STEPS gives them (an entry's -1 is
the track's VEL / LEN). A step with no trig: n 0. Status 2: a track over 15, a step over 127, fewer arguments. The link's receive
path routes 73..75 to `lc_rx` (`csrc/sampler/link.c`, its own `else if`, so it does not touch the live-control line cue also edits); jank
asks it for the held step. Cost: at most 9 chain links read, estimated about 250 instructions in the MIDI task **[I]** (not counted
separately in the check). Checked: every checkpoint of the chord check above (and the 8-note chord) against the pool's own chain; a step
with no trig answers n 0 (control); bad arguments 2; also through `smp_rx` (`emu_live_ctl12.py`: status 0 and 2, with cmd 74 answering 2).

### 75 STEP MUTE

`u8 track (0..15), u8 step (0..127), u8 mute (1 muted, 0 on)` -> `u8 track, u8 step, u8 mute, u8 writes waiting` (STEP's reply). The step
keeps its note and its trig and does not play. Status 2: bad arguments, or a mute (1) of a step with no trig (nothing to mute; checked
in the MIDI task); 4 / 7 not live; 5 queue full. Queued with STEP's writes and applied by the UI pass.

**The data has the bit.** A step's flags (`P + 1701 t + 2 s`) bit 2 (value 4) is stock's trig mute: both paths of the sequencer's note
builder return no record for a step whose flags AND 4 is not zero (`0x400d8d4a`, then `0x400d8d76` / `0x400d8d7c`) **[R]**. Stock has
a dedicated setter, `0x40054988(track object, step, on)` (its siblings for flags 8, 0x10, 0x20 follow it), which calls the generic flag
setter `0x40054690(obj, step, 4, on)` and its change notice; STEP MUTE calls it in the UI pass. **The STEPS read already gives the bit**:
the 16-bit trig flags are passed raw, so jank's `jdl_step.muted` is `flags & 4` (the `0x0381` of a note trig reads `0x0385` muted); no
read change and no LIVE STATUS byte.

**The tick.** Nothing added. The UI pass does one stock call per mute (about the cost of a trig toggle without the entry maker).

**Checked** (`emu_live_ctl15.py`, `mute_part`): four trig steps on track 1 play 2 loops (control: every trig step makes a record in
the tick); step 9 muted: its flags bit 2 set, no other step's; STEPS' flags for it carry the bit; 2 loops: the builders make no record
for step 9 and do for the others; unmuted: the pattern is byte for byte the one before the mute, and step 9 plays again. The stock
run does the same through `0x40054988` and the checkpoint hashes (`mute_pre`, `mute_on`, `mute_off`) must be stock's. Bad arguments and
a mute of a step with no trig answer 2 and leave the pattern unchanged.

**Undo (the User's question: "one undo level per hold").** The Digitone has no undo for step edits. Stock's undo is a single slot
for clear and paste only (the strings `UNDO CLEAR`, `UNDO PASTE`, `UNDO PASTE ROW`, and a second press of the same CLEAR / PASTE key
combination undoes it, `docs/design/modulation/slides.md` "measured on the way"); a grid-recording trig or chord edit opens no level, and
(measured earlier, not re-measured here) the change notice of an edit clears that slot. STEP writes, ops 0..4, are the same as the
panel's: no undo level per hold or per write, and a pending CLEAR / PASTE undo is lost, as it is when the User edits a step on the
panel. So jank's `len 1 on the first act` has no effect on the Digitone; there is nothing to open.

**The tick.** Nothing is added to the tick or the audio path. The chain is read in the MIDI task only to refuse a full ADD (at most 9
entries read, bounded). The edit itself is stock's routine in the UI task: while it runs the step's chain is briefly empty (it frees
then rebuilds), so a tick reaching that very step in that window may skip its notes once: the same window stock's own chord edit has.

**Cost [M]** (`emu_live_ctl15.py`, 21 requests, 8-note chords included): 5,432 of our instructions in the UI pass in all (`lc_edit_poll`,
`apply_op`, `chord_op`, `chord_get`, `chord_put`, `track_obj`), about 260 a request; stock's `0x400350b6` runs on top of that (not
counted). Per UI pass with nothing queued: unchanged (two tests). Image **+600 bytes** (the last C text symbol moved 1,185,513,246 -> 1,185,513,846; main had about 15 KB free in the 2 MiB USB upgrade buffer with usbfs, so about 14.4 KB remain).

**What the check proves** (`emu_live_ctl15.py`; the build's pattern hash after each step must equal the stock image's after the same end
state through stock's own routines `0x40054850` and `0x400350b6`, byte for byte, the pool's allocation map included): one note, ADD
64 and 67 (chord 60, 64, 67), REMOVE 64, REMOVE the first note (67 becomes the main note), REMOVE the last (no trig), ADD on a step with
no trig (trig placed, the note's own). Controls: ADD of a note already in the chord and REMOVE of a note not in it change nothing
(hash equal, after the positive writes showed the writes arrive); REMOVE on a step with no trig changes nothing; ADD to a full chord
(8) answers status 2 and changes nothing; a write before LIVE ON is refused (4); bad ops / notes refused (2). The sequencer is not run
here (the chord is read back from the pool, as stage 2).

### 73 GRID SPEED

`u8 track (0..15)` reads; `u8 track, u8 grid` (0 1/4, 1 1/8, 2 1/16, 3 1/32, jank's `enum jlapp_grid`) sets. Both answer `u8 track, u8 grid
(the division now, 255 = another speed), u8 speed index (0..6), u8 mode (1 per-track speeds, 0 one pattern speed)`; after a set the
answer still shows the old value (the write is queued for the UI pass): the host reads again. Status 2: a track over 15, a grid over 3;
4 / 7 not live (a set only); 5 queue full.

**The data.** The speed the sequencer uses is the pattern's byte `+0x1dd5a` (mode byte `+0x1dd59` 0, "per pattern") or the track's
`+0x48f` (mode 1, "per track"), an index 0..6 into the step length table `3 4 6 8 12 24 48` (`0x401dbe40`, `0x401f6f18`; the
builder's `0x400d8cfc`) **[R]**, in 1/96 notes: index 2 (6) is 1/16, the Digitone's 1x. **1/32 = 0, 1/16 = 2, 1/8 = 4, 1/4 = 5**; the
indices 1 (3/2x), 3 (3/4x) and 6 (1/8x) are none of the four and read grid 255. The set calls stock's own setters in the UI pass:
`0x4004fe7c(track object, index)` (per-track mode) or `0x4003a88a(pattern settings, index)` (per-pattern mode; the settings are the
track object's +64, +44, as stock's getter `0x4004fe14` reaches them) **[R]**; both clamp to 0..6 and send the change notice.
**Decision for the User:** in per-pattern mode (stock's default) the Digitone has ONE speed for the pattern, so a track's GRID press
changes every track; the reply's mode byte says so, and jank may show it. The alternative (switching the pattern to per-track mode
first) changes the pattern's meaning and is not done.

**Read.** Answered in the MIDI task from two bytes; no STEPS or LIVE STATUS change. Cost: a handful of instructions; the set one stock
call in the UI pass. Nothing in the tick.

**Checked** (`emu_live_ctl15.py`, `grid_part`; both modes, each set against stock's own setter on the stock image, the pattern hash
equal): the read of 1x gives grid 2 index 2; each of the four sets moves the one byte its mode names (per-track: track 1's, track 2's
stays, the control; per-pattern: the pattern's byte) and the read gives it back; 3/2x reads 255; bad arguments 2. **The step rate is
measured** (per-pattern mode): the number of tick calls of track 1 in 6000 frames of PLAY at each division doubles from 1/4 to 1/32
(the numbers are printed by the check).

### 4. Undo and redo: not done, the Digitone has none to drive

Stock's undo exists for CLEAR and PASTE only: the strings `UNDO CLEAR`, `UNDO PASTE`, `UNDO PASTE ROW` (`0x40212ccb`, `0x402185d6`) and
`Undo Pattern` (`0x4021512d`), and a second press of the same key combination right after the clear or paste undoes it
(`docs/design/modulation/slides.md`, measured by an earlier session). It is one slot, a toggle on the same gesture, with no redo
list, and an edit of any step clears it. A grid-recording trig or chord edit (what STEP, ADD, REMOVE and MUTE call) never opens a level.
So there is no undo / redo state to read (no "can undo / can redo" LIVE STATUS bytes) and nothing safe to drive that matches jank's
step-edit undo; faking one (a host-side copy of the step) is jank's choice, not the Digitone's. What could be driven is "repeat
the last CLEAR / PASTE" (jank's Record-held "clear the current track, one undo level" would use it): not built, no request was made.
`JLAPP_UNDO` stays 0 for the Digitone.

||||||| 9a4cce8a
## Not here yet

The plan's four stage 4 items and stages 5..9 are built. What they do not report is listed under each (the scale
intervals, the root's octave, a row's transposes and swing, the song name). None of stages 2..9 is checked on the DN2
yet.

## 76 CUE SET, LIVE STATUS protocol 14 (2026-11-30, `csrc/cue/cue.c`; `scripts/emu_cue.py`)

`u8 mode (0 off, 1 DIM, 2 BRIGHT), u16 mask (bit t = track t + 1, any number of bits since 2026-12-22, multi-track cue (until then at most one); 0 = off) [, u8 A, u8 B (0..127)]` ->
data `u8 cue mode, u8 mode, u16 mask, u8 A, u8 B`; no data reads. Status 2: a mode over 2, A or B
over 127, another length. DIM and BRIGHT: cue only (TO MAIN off, its sends 0); since v1.0.1 (2026-12-04, the User:
"audio goes to USB OR main out") DIM routes as BRIGHT, the two modes kept in the bytes for the hosts. While a track is
cued the USB pair carries the headphone mix (main and the track by B); with none cued while jank is the DAC, main x
(127 - B) / 127. The bytes stay where they were: A (129) is VOL, the USB out volume, reported only; B (130) is MIX.
On the panel since v1.0.1 the cue screen's knob A turns MIX and knob B VOL, both 127 by default and remembered in
Wishes' settings sector (`docs/design/sampling/cue-usb.md` section 10). The panel: FUNC clicked, then pressed and held = cue mode ([TRIG] tap DIM, hold BRIGHT, knobs A and B); plain
FUNC held + [TRIG] stays stock's quick mute. **LIVE STATUS protocol 14, 131 bytes**: 0..124 unchanged, 125 cue mode,
126 mode, 127..128 mask, 129 A, 130 B; a cue change also moves the mute / solo counter (byte 121). Design and
measurements: `docs/design/sampling/cue-usb.md`.

## LIVE ON's role bit, protocol 15 (2026-12-02, `csrc/livectl/live.c`; `scripts/emu_usb_notice.py`, `scripts/emu_cue.py`)

LIVE ON `44 [1, what]`: bit 0 the note push (jank with a Launchpad, as before), **bit 1 `LC_DAC` = jank is the audio DAC, no
Launchpad** (`docs/design/sampling/cue-usb.md` section 8); any other bit status 2. Live control is on while `lc_on != 0`, so jank
alone (`what = 2`) gets every request, the lease, the JANK page and the key / link pushes, with no note push. `what = 0` still
turns live control off (an older jank alone). LIVE STATUS is unchanged in length (131 bytes); byte 1 is `lc_on`, so 2 or 3 can
now be read. A host sends bit 1 only to a Digitone whose LIVE STATUS says protocol >= 15.

The USB link's notes (`csrc/usbfs/usbnote.c`, the same date): once a settled change, its text in live control's MESSAGE box
(`msg.c` `lc_msg_local`: the same centred box over the finished frame as 54 MESSAGE and jank's Launchpad feedback, 2 s, a
newer note or MESSAGE replacing it): HOST CONNECTED / LAUNCHPAD / HOST DISCONNECTED (live control's state), USB CUE (was USB AUDIO+MIDI until 2026-12-05) and USB OVERBRIDGE /
USB MIDI / USB AUDIO/MIDI (the automatic full-speed switch and its way back), USB CLOCK IN (MIDI clock arriving over USB); debounced (0.5 s, 2 s
for an end), never while a stock dialog is up. The first version used stock's title-bar pop-up (`popup_show` 0x400562e6): on
the DN2 it showed only as stock's small strip for about 4 s, hidden by menus and our overlays (measured 2026-12-02). Gate step
`usbnote` (the box checked on the glass for every note; one screen of each text, `usbnote_box_*`).

USB CONFIG shows the automatic switch while it is on (the same date, `csrc/devtest/usbcfg.S` `dt_usb_audio_label`): SETTINGS >
SYSTEM > USB CONFIG is stock's list of three rows (OVERBRIDGE, USB MIDI, USB AUDIO/MIDI), each a label and a box, the filled box
the saved setting. While `usbfs_saved != 0` the third row's label reads **`AUDIO+MIDI (JANK)`** instead of `USB AUDIO/MIDI`; the
boxes stay stock's (the saved OVERBRIDGE or USB MIDI stays filled) and nothing is written. The row's room (measured): the label
from x 42, the box from x 112, 3 to 4 px a glyph and 3 a space: "AUDIO+MIDI (JANK)" covers x 42..105 (the longer
"OVERBRIDGE · AUDIO+MIDI (JANK)" does not fit). The labels are asked again at every redraw of the list; a switch made while
the list is open shows by itself (the list is redrawn when the switch's pop-up goes, measured on the emulator). Gate step `usbnote` (its menu part: the three screens `usbnote_menu_off`, `_switched`, `_back`).

**Replaced 2026-12-05 (USB CUE, `docs/design/sampling/cue-usb.md` section 11):** the label edit above is gone; USB CONFIG has
a fourth row, USB CUE, before REMOTE CONTROL, and every row's box shows the ACTIVE row (`csrc/devtest/usbcfg.c` `active_row`):
while the automatic switch is on that is USB CUE, labelled **`USB CUE (AUTO)`**, and the saved row's box is empty until the
host goes; nothing is written. USB CUE = stock's setting 2 + WSET bit 12. Gate step `usbnote`'s menu part reads the labels
and the one ticked box on the glass in each state (`usbnote_menu_*`).

## 100 DEBUG LOG: a host's lines kept on the DN2, read over USB (2026-12-11, `csrc/livectl/dbglog.c`; `scripts/emu_cue.py`)

The User, 2026-12-11: jank's DAC counters recorded on the DN2 itself and read afterwards over USB. jank cannot keep its own
record: unplugged it loses its power, and writing its flash while it plays stalls its audio. No LIVE STATUS protocol change:
a build without it answers 100 with status 2, as any command it does not know.

**Not 77 (2026-12-11):** the first build of it (rc7) used 77, which link.c gives to MOVE (link 9, upstream v0.79's sample move, `csrc/sampler/lib.c`) before live control: a host's lines became "move library entry 1 into folder 0". Its checks had called `lc_rx` directly; `emu_cue.py` now also sends 100 and 77 through `link.c smp_rx`, as a host does. A new command number is checked against link.c's whole dispatch, not against live control's list.

- **100 DEBUG LOG** (REMOTE CONTROL ON, like every live-control command): 1..40 bytes, kept as sent (by convention a
  format byte first). Answer: u32 the entry's number, u32 host lines dropped so far. Status 2: no bytes or more than 40.
  More than 20 lines a second (1,500 FRAMES): not kept, counted in `dl_dropped`, status 0.
- **Ours:** while USB CUE is active (`cue_dac`), once a second (`dl_poll`, from `lc_poll`), source 1, format 1:
  `cue_frames`, `skl_fcount`, `skl_wd_fires`, stock's IN rate word 0x40287a84 (frames per packet, 16.16),
  `usbfs_on << 8 | usbcue4`, stock's USB mode word, six big-endian u32s.
- **The record:** 340 entries of 48 bytes in RAM (`dl_ring`, 16,320 bytes): u8 length, u8 source (0 the host, 1 ours),
  u16 the entry number's low half, u32 FRAMES when kept, then the bytes. `dl_seq` counts entries since power-on; the
  newest 340 are kept (about 2.8 minutes at one host line and one of ours a second). Written with interrupts masked (the
  MIDI task and the UI task both write). Lost at power-off; kept while the DN2 stays on, e.g. while its USB cable moves
  from jank to the Mac.
- **Read back:** `python scripts/dn2_debuglog.py --layout <the running build's waverider_code.json> --out log.txt` (the
  test channel's PEEK only: nothing is written to the DN2).

**Checks (`emu_cue.py`, gate step `cue`):** through link.c, 100 kept and 77 left to MOVE; a line kept as sent with its number in the answer; no bytes and 41 bytes refused,
40 kept; 30 lines at once all answered 0, kept + dropped = 30, at most 20 a second kept; with USB CUE active our line once
a second (1,500..1,700 FRAMES apart), format 1, the USB mode word 5 last.

## 94 TRACK FILL: per-track fill, LIVE STATUS protocol 22 (2026-12-21, `csrc/livectl/tfill.c`, `tfill.S`; `scripts/emu_tfill.py`, gate step `tfill`)

The User, 2026-12-21: a MIDI CC switches FILL for one track only; the app and the Launchpad set the same thing. A track
**fills** while stock's global fill is on (`0x4463fcb9`, [PAGE] held), or stock's own latched fill of that track is on
(`0x4463fca9 + t`; in latched mode [PAGE] sets the pending byte `0x4463fc99 + t`, taken at the track's next loop), or our
byte `tf_on[t]` is set. `tf_on` is ours (`.data` of the C chunk), live only, never saved. No new LIVE STATUS bytes; a build
before protocol 22 answers 94 with status 2.

- **MIDI CC 15** on a track's channel: value > 63 sets `tf_on[track]`, 0..63 clears it; on the AUTO channel it reaches the
  active track (stock's own routing, `0x40120f38`); on the FX channel it is stock's. It is not passed on: stock 1.12 does
  nothing with CC 15 on a track (measured, below).
- **94 TRACK FILL** (REMOTE CONTROL ON; SET / ON / OFF need live control on, status 4 else): `u8 op [, u16 mask]`, bit t of
  the mask = track t + 1, big-endian like 57 MUTE SET's.

| op | request | does |
|---|---|---|
| 0 SET | `u8 0, u16 mask` | `tf_on` = the mask |
| 1 ON | `u8 1, u16 mask` | the mask's tracks set |
| 2 OFF | `u8 2, u16 mask` | the mask's tracks cleared |
| 255 READ | `u8 255` | nothing changed |

  Reply, every op (22 bytes): `u8 op, u16 ours, u16 stock latched, u16 stock pending, u8 stock global (1 while [PAGE] is
  held), u16 filling (what the trig conditions see: ours | latched; 0xFFFF while global), u32 CC 15s taken, u32 STOP clears,
  u32 pattern-switch clears`. Another op, or SET / ON / OFF without the whole mask: status 2.
- **Cleared** where stock clears its latched and pending bytes: STOP (stock's `0x40136d00(0)`, called from both STOP
  paths, `0x400d9908` in `0x400d97ca` and `0x400d8616` in `0x400d854e`) and a pattern switch while playing (the tick's
  `0x40136c9e(0)` at `0x400da800`). The calls at `0x400d9908` and `0x400da800` are hooked; `0x40136d00`, `0x40136c9e`
  themselves and `0x400d8616` are in Overbridge's path (`gate_overbridge.py` refused the first try), so the other STOP is
  seen by `tf_poll` (once a UI pass from `lc_poll`: the sequencer ran at the last pass and does not now). [PAGE]'s release
  (`0x40136d00(1)`, `0x4006c4a0`) clears stock's global and latched bytes and **keeps** ours. A pattern change while
  stopped makes no clear in stock, so ours stays too. Live control going off leaves it.

### Hook sites (OS 1.12) [R], `coldfire.py` `TF_SITES`, their guards `TF_GUARDS`

| site | was | now |
|---|---|---|
| `0x401369ee`, `0x40136a0a` | `tst.b 0x4463fcb9` in the trig condition test `0x401369cc(track, step, cond, fill, prob, flag)` (fill 1 FILL, 0 !FILL), `bne.s` after | `jsr tf_tst`: Z clear when global or `tf_on[%d3]` (the track) |
| `0x40136d84` | `move.b 0x4463fcb9,%d0` in the UI's fill state `0x40136d6a(t)` = (global \| latched) + 2 x pending | `jsr tf_ui`: %d0's low byte = global or `tf_on[t]` |
| `0x40122f66` | `move.b #66,%d0 ; cmp.l %d3,%d0` in the track CC handler `0x40122eec` (%d2 track 0..16, %d3 CC, %d4 value) | `jsr tf_cc`: CC 15 on 0..15 sets / clears and leaves by `0x40123302`; else the pair replayed, its flags returned |
| `0x400d9908` | `jsr 0x40136d00` (STOP `0x400d97ca` clears every fill, argument 0) | `jsr tf_stop`: `tf_on` cleared, then stock's |
| `0x400da800` | `jsr 0x40136c9e` (the tick's pattern switch resets the trig conditions, argument 0) | `jsr tf_switch`: `tf_on` cleared, then stock's |

Cost: 4 instructions more in the condition test, only for a trig with a FILL / !FILL condition (the test runs only then,
fill >= 0); 4 in the UI's state; 2 more for every CC on a track; the clears 7 at STOP or a switch; `tf_poll` a few a UI pass.

### CC 15 on stock 1.12 [M]

The handler's switch takes CC 1, 2, 6, 33, 34, 38, 64, 66, 94, 98, 99, 110, 120, 121, 123 itself; every other CC goes to
`0x4003f0ec(app, cc, value, track, flag)`, which tries the track's sound object and then its track object (vtable + 108).
`emu_tfill.py --stock` calls it with CC 15 for every stock machine type (FM TONE, WAVETONE, FM DRUM, SWARMER, MIDI) on
track 4: no write outside the call's stack, values 127, 0 and 64; a mapped CC is the control that the watch sees writes.
CC 15 through the router for 60 periods leaves the kit and the fill bytes as they were.

### What the gate checks (`tfill`: `emu_tfill.py` on the build, `--stock` on the stock image, same stock-booted ui1200M as livectl)

The condition test for fill -1 / 0 / 1 x global x latched x ours (and ours on another track only); the UI state for
each combination; CC 15 through the router (track 4, the 64 / 63 edges, 0, another track, AUTO, FX), CC 15 never reaching
stock's dispatch, CC 16 reaching it and CC 94 muting as on the stock image; [PAGE] held and let go (stopped, playing), a
pattern switch while playing (A01..A16 made 4 steps long, as stage 8), [STOP], the other STOP `0x400d854e` called while playing, a switch while stopped: our byte cleared exactly when stock called its clear or reset
with 0, and stock's calls the same as on the stock image; 94 TRACK FILL's ops, reply and refusals, once through link.c.

**Not checked on the DN2 yet:** a FILL trig on one track playing while the other tracks' do not, with CC 15 from a
controller; the [PAGE] screen's fill marks with a track switched by CC.

### The fill mode on [PAGE] (2026-12-21, the User; `csrc/livectl/pagefill.c`)

The User's decisions: stock's [PAGE] held still plays the global fill; a **double tap of [PAGE], the second press held,**
enters a per-track fill mode. While [PAGE] stays held in it the 16 [TRIG] LEDs are dim green (palette 22), bright green
(33) where the track fills (`tf_on`); a [TRIG] press toggles that track's `tf_on` and does nothing else (its repeats and
release are dropped too). Letting go of [PAGE] stops every fill of ours (`tf_on` cleared) and ends the mode. The selection
(the `tf_on` mask after the last toggle, `pfl_sel`) is kept: the next double tap starts with it on, filling at once.

Stock 1.12 [R]: the TransportView's key handler takes [PAGE]'s press at `0x4006c440` (YES held and the record object's
+701: the latched fill `0x40136d30`; else, outside GRID RECORDING `0x40055cca` (record object +617 and +624), the global
fill `0x40136cf6`, the press noted at view + 136), its release at `0x4006c484` (`0x40136d00(1)` when it saw the press; in
GRID RECORDING the page turns).

How (rec.c `smp_ui_pop`, `pfl_key`): a [PAGE] press with no other key held (FUNC and YES included), no stock question or
dialog up, outside GRID RECORDING, the RECORDER and FLEX REC closed, is held back. Let go within `PFL_HOLD_TICKS` (18 panel
ticks, 0.15 s; stock's own hold reading, its first repeat, is 24 ticks): a tap, dropped with its release, so no fill
blips. Still held then: the same press item goes on to stock from `pfl_due` (served before the UI queue's receive) and
stock's global fill runs until the release, 0.15 s later than before. Another key pressed while it waits sends it on at
once. A second press within `PFL_DTAP_TICKS` (36 ticks, 0.3 s) of a tap's release, no key or knob between, is the mode's;
stock never sees that press or its release. Any other case is stock's, untouched: GRID RECORDING's page turn, YES + [PAGE]'s
latched fill, FUNC + [PAGE]. `pfl_poll` (rt_poll) ends the mode if [PAGE] is up and its release never came, and asks a LED
compose when the mode or `tf_on` changes; `pfl_led` claims the [TRIG] LEDs first in `bn_led_walk`.

Gate: the `tfill` step's [PAGE] hold waits for the global fill and records the wait (build and stock). The mode itself is
checked on the DN2 (the User, 2026-12-21: speed first, no emulator step for it).

