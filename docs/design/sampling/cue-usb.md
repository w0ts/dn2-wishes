# CUE to USB: design (stage 1, 2026-11-30)

The User's feature, verbatim: "implement the real thing on DN2: funct: tap and tap+hold and track buttons go purple dim/full
to say which tracks go to usb out only (muting the sends at the same time)".

Decided: (1) USB AUDIO/MIDI (mode 5) carries a **stereo CUE MIX = the sum of the picked tracks, dry (no send FX)**; the
picked tracks leave the main out, the DN2's headphones and the sends; (2) FUNC + [TRIG n] tap toggles a cue (dim purple),
FUNC + [TRIG n] held latches it (full purple); (3) live control **CUE SET {u16 mask}** (as MUTE SET 57), the mask readable in
LIVE STATUS, for jank's Launchpad cue pads (`claude/lpcue`).

Design only: no source edit, no build, no DN2. Tags: **[D]** read in code (stock 1.12 SHARC from `scratch/bench/dsp112/dn2.sqlite`,
ColdFire from `scratch/filter-pages/locks/main112.dis`, our `csrc/`), **[M]** measured earlier (cited), **[I]** inferred, **[O]** open.
Earlier studies: `docs/design/sampling/cue-study.md`, `cue-usb-jank.md`, `cue-timing.md`; `docs/design/system/usb-fs-audio.md`
(branch `claude/usbfs`).

## 0. The design in one paragraph

**No SHARC code changes.** Stock's DSP already has a per-track "leave the main bus" mask and per-slot send levels, both fed
from the SPI frame the ColdFire builds every 0.67 ms. The ColdFire ORs the cue mask into the frame's TO-MAIN word and writes 0
into the cued tracks' send words **in the frame only** (never in the kit or the settings, so nothing is saved and un-cue
restores at once). The track's own stereo block, which Overbridge and USB AUDIO already carry, still holds the track
(the mask only gates the main-bus sum). The ColdFire's mode-5 USB fill (stock's loop, already ours as `skl_usbout`) sums
the cued tracks' channels into the USB pair instead of the USB OUT choice. Result: DSP image unchanged, `stockout`
untouched by construction, DSP upload room untouched (0 of the ~3.7 KB).

## 1. DSP: where stock sums each track, and the change

### 1.1 The stock block, in order [D unless marked]

The engine sw `0x1c2712` per 32-frame block (`docs/research/sharc/link-research.md` §5, `src/dnfw/inserts/bus.py`):

| step | sw | what |
|---|---|---|
| voices | `0x1c8ef1` | each voice slot's stereo block `0x257ee8 + 0x100 s` (post level/pan [I]) |
| sends | `0x1c1738` | taps **from the slot blocks** into the 3 send buses `0x25af68 / 0x25b268 / 0x25b568`, each slot's send amounts from tables `0x25798c / 0x2579d8 / 0x257a24` (+4 s), loaded from the frame by the engine's per-track loop (`0x1c2937`, `I4 = 0x257a24` at `0x1c28db`). **No per-track TO FX mask is read in the sends** (the routine's only mask reads are the trig flags `0x2578c8/9`): stock's TO FX off is therefore made on the ColdFire side, as a 0 send level in the frame [I, to confirm in stage 2] |
| track blocks | `0x1c1f1e` | slot blocks x 14.125 summed into the track blocks A `0x258f68 + 0x100 t` (loop ends `0x1c1fec`); our bus inserts run here (`wr_inbus`, JUMP at `0x1c1fef`) |
| **main bus** | `0x1c2038` | for t = 0..15: **if bit t of `DM(0x257aa8)` is set: skip** (`0x1c203b btst R4,R2`, jump `0x1c206a`); else if bit t of `DM(0x257984)` is clear: add A[t] into the main bus `0x25bb68` (L) / `0x25bbe8` (R) (`0x1c23be..0x1c23e1`), else into bus `0x25b968` (a bus beside main, likely the compressor-bypass sum [I]). Then the FX returns (bits 16, 17 of `0x257aa8`, bits 0..2 of `0x257988`), then the master chain (`CALL 0xb8541d` at `0x1c215c`; its sidechain source from `DM(0x257980)`: main, a track block or a return, `0x1c23e7..0x1c244b` [I for "sidechain"]) |
| outputs | `0x1c244d` | TX slots 0..13 (main L/R, tracks 1-6 L/R) and the 28 record channels (tracks 7-16, returns, input), A or B per frame `+0xa7a`; the DAC (MAIN OUT **and** headphones, one codec, cue-study) gets the master mix `0x268438` |

**Where `0x257aa8` comes from** [D, the whole chain]: ColdFire settings struct `+264` -> long `0x80005374` (`0x40025ae4`, the routing-settings
copy that also sets `0x80005361..6b`, the USB OUT pair `0x80005364/65` and the A/B flag `0x8000536a`) -> frame halfwords `+0x2c/+0x2e`
(`0x4002748a`, `0x400274c6`, every frame) -> DSP `R12 = DM(0x25c4b8)` (frame `+0x2c`, `0x1c2d99`) -> `R1 = lo16 | hi16 << 16` (`0x1c2e47`) ->
`DM(0x257aa8)` (`0x1c3024`). Bits 0..15 tracks, 16..17 returns. **That is stock's AUDIO ROUTING TO MAIN, inverted (bit set = off)** [I strong:
it is tested before anything else and takes the track out of the main bus, the compressor-bypass bus and the sidechain alike; the
manual's TO MAIN is per track + per return]. Stage 2 confirms it with one emulator read (TO MAIN off on track 1 in stock's menu ->
bit 0 of `0x80005374`).

So, with a track's bit set: main bus, master chain, DAC (main out + headphones), TX slots 0/1 (USB/Overbridge main) lose it; **its
A block (TX slots 2..13, the records) still carries it**: the main-bus loop only reads A [D]. Stock's own TO MAIN off is exactly
"the track leaves main but Overbridge still has it" (user report W3, cue-study).

### 1.2 What stock sends on mode 5's two USB channels [D]

`0x400276b2..0x40027778` (ours: `skl_usbout`, `csrc/stocklink/hooks.S`, declared site `0x400276B2`, bit-identical to stock,
`linkfast`): per SSI period, 32 stereo frames = `MAC(chA) , MAC(chB)` into `0x4664c074` (L +0, R +4, stride 8), channels from
`0x80005364/65` (USB OUT: MAIN = 0/1, track n = 2n, 2n+1, input 40/41), gains d3/d4 (1.0/0, or 0.5/0.5 mono fold), then
`0x40003d00` packs the USB IN packets. Channel source (getter `0x400253d0`): ch 0..13 = the TDM RX slots (`0x4e6e7100 + h<<11`, uncached),
ch 14..41 = the SPI reply records `0x800053c0 + 84 n` (24-bit pairs; our scope already reads them, `csrc/scope/scope.c RECORDS`).
**Every track reaches the ColdFire in mode 5** (cue-timing.md, [D]).

### 1.3 The smallest change

| need | how | where | DSP bytes |
|---|---|---|---|
| out of main, phones, USB/OB main | frame `+0x2c/+0x2e` = `0x80005374 OR cue` (the return bits untouched) | ColdFire, at frame build | 0 |
| out of the sends | the cued tracks' 3 send words in the frame = 0, for every voice slot playing a cued track (slot -> track `0x80005308`) | ColdFire, at frame build (as `fxs_frame` already zeroes cells per track, `csrc/fxswap`) | 0 |
| dry stereo sum on the USB pair | `skl_usbout`: mask != 0 -> per frame `L = sum ch(2+2t)`, `R = sum ch(3+2t)` over cued t, same EMAC and store format | ColdFire, the mode-5 fill | 0 |

- **Dry**: A = the slot blocks after the voice chain and our track inserts, before and outside the send buses [D]; it holds no
  return. "Dry" = no send FX; the track's own chain (overdrive, inserts) stays, as on its Overbridge channel.
- **Level / pan**: A is post level and pan [I]; B (frame `+0xa7a` = 0, stock's PRE FADER for USB [I]) is the raw track, dual mono.
  The cue follows that stock setting with no extra code (question Q4).
- **Tails**: the send FX keep ringing out what they already hold (a 0 send stops feeding them, it does not cut the return). Stock's
  sends ramp their gains per block (`0x1c1800` loop, `F2 = fadd(F4,F2)` steps) [I]: likely no click on the send side.
- **Click on the main side**: the main-bus loop adds or skips a whole block: a step if the track sounds (as stock's TO MAIN menu
  does today) [D for the loop, O for audibility]. A ramp would need DSP code (section 1.5).
- **The frame hook**: the cheapest place is our existing frame pass (the one `fxs_frame` / `f2_frame` run in) after stock's frame
  fill, or inside `skl_fill` (the staging copy, `DN2_STOCK_LINK_FAST`); no new stock site [I, stage 2 picks].
- **Overbridge (mode 6)**: the same frame override works; the DAW hears the track on its own channel (cue = W2 of cue-study). No sum.

### 1.4 Cost and `stockout`

- **DSP**: 0 cycles, 0 upload bytes. The DSP image is byte-identical to main's, so `stockout` (and every SHARC runner step) is
  untouched; the frames carry only values stock's ColdFire sends itself (TO MAIN bits, send levels 0). Nothing to declare under the
  stock-code rule. Proof of "mask 0 = today": `linkfast` (the frames and the mode-5 USB words bit-identical with the mask 0) and a
  new emulator step (section 4).
- **The mask to the DSP**: not needed (the existing frame words carry it). A free frame word would only be needed by the DSP
  fallback below.

### 1.5 DSP fallback (only if stage 2 finds the frame route closed, e.g. TO MAIN is not that word)

- A cue word in a free frame halfword (claimed against `dnfw.waverider.frame`), read in `wr_inbus` (already at `0x1c1fef`, right
  before the main-bus loop loads `0x257aa8`): `DM(0x257aa8) |= cue` (~4 instructions, ~24 B, ~6 cycles a block); the sends: the
  slot's three send gains x 0 when its track is cued (~15 instructions, ~90 B, ~50 cycles). **~120 B of the ~3.7 KB, < 0.1 % of a
  block**; OR with 0 = stock's words, so `stockout` stays bit-identical with the mask 0, and with the mask set it declares: main mix,
  master chain, DAC, TX 0/1 and the send buses/returns differ while a cue bit is set (the User's yes needed).
- An optional de-click ramp on the main side (fade the cued track out over one block): ~30 instructions, ~180 B, ~200 cycles a
  block per changing track; same declaration. Only if the User hears a click (Q6).
- A DSP-side cue sum into TDM slots 14/15 is **not** proposed: our link uses them (63 of 63 idle-packet units, `scratch/mixer-overview.md`).

## 2. ColdFire

### 2.1 Stock's FUNC + [TRIG n] (the conflict)

- **Stock 1.12: FUNC + [TRIG n] = the track's mute toggle (quick mute)** [M, `docs/design/live-control/live-control.md` 57 MUTE SET:
  `0x4004989a(app+48, track, 1)` -> `0x40049746`, settings mask `+36` `0x42432a85`, ISR copy `0x80005218`]. In grid recording FUNC +
  trig places a trigless lock trig [I, backlog l.3391]. (FUNC + the [TRIG] *page* key is QUANTIZE: another key, no conflict.)
- So the gesture **takes over quick mute**. Whether stock acts on the press or the release, and what the trig LEDs show while FUNC
  is held (the mute colours), are [O]: stage 2 measures both in the 1.12 emulator (`ui1200M`).
- **The hook**: our panel-queue pop `smp_ui_pop` (`csrc/sampler/rec.c`, the chain `as_pop`, `ldp_pop`, `fxs_pop`, `mxp_pop`, `flt_pop`)
  gets one more member `cue_pop(it, code, down, smp_func_held)`: with the cue armed (Q1) and FUNC held, a [TRIG n] press is eaten
  (`IT_DROP`, its release and repeats too); release before 0.4 s = tap, still down at 0.4 s = hold (the hold acts at 0.4 s,
  without waiting for the release). Not in grid recording (stock's lock trigs stay), not while any of our popups owns the keys.
  FUNC alone, FUNC + any other key: stock's.

### 2.2 The two states and the LEDs

- State per track: 0 none, 1 tap-cued (dim), 2 latched (full). The **cue mask** = tracks in state 1 or 2 (Q2 asks whether dim and
  full differ in routing). Tap: 0 -> 1, 1 -> 0, 2 -> 0. Hold: 0/1 -> 2, 2 -> 2.
- LEDs: trig keys are logical ids 26..41; palette has no purple, **magenta 82..97** (R = B) is the nearest [D, `docs/research/coldfire/leds.md`];
  proposed **dim = 86, full = 97**, mode 2 steady (PARA's VOICE uses 91 on another key). Claimed in the compose walk we already own
  (`bn_led_walk` at `LED_SITE 0x4002c880`, first write wins): while FUNC is held, a cued track's key is claimed in its magenta,
  the others left to stock (Q5: also when FUNC is not held?). A poll (`rt_poll`) marks the LEDs dirty when the mask or FUNC changes.

### 2.3 Live control: CUE SET and LIVE STATUS

- **70 CUE SET** (next free id after 67..69): `u16 mask` (bit t = track t+1) -> data `u16 the mask now`. Status 2: fewer than 2 bytes;
  4 before LIVE ON. Bits set by CUE SET get state 2 (latched), cleared bits state 0; a read form (no data) returns the mask.
  Applied at once in the MIDI task (it is our own u16, no stock setter, one aligned store), so it reaches the next frame (<= 0.7 ms);
  no queue needed (unlike MUTE SET's stock setter).
- **LIVE STATUS protocol 12, 128 bytes**: bytes 0..123 unchanged; **124..125 u16 cue mask**, **126..127 u16 latched mask**. A cue change
  also bumps byte 121 (the mute/solo counter), so jank's existing change detection fetches it without a new rule (Q-free choice;
  stated in the doc).
- jank (`claude/lpcue`): pads send 70; it reads 124..127 when the answer is 128 bytes. A jank session's work, not this one's.

### 2.4 ColdFire cost per frame (264 MHz core, a frame 0.664 ms = ~175,000 cycles; Wishes is ~85 % busy with 16 notes, `cpu-look-2026-11-28.md`)

| part | mask 0 | 1 cued track | 16 cued |
|---|---|---|---|
| frame override (OR + send words of the cued tracks' slots) | 1 test | ~60 instr | ~600 instr |
| USB sum (`skl_usbout`): tracks 1-6 from uncached TDM RX (~20 cycles a read), 7-16 from SRAM records (24-bit unpack ~8 cycles), one MAC each, replacing stock's own pair | 0 (stock's path) | ~1,300 cycles (~0.7 % of the CPU) | ~15,000 cycles (**~8.5 % of the CPU**, minus the ~2,000 of the pair it replaces) |
| key + LED poll (UI pass, not per frame) | ~20 instr | ~40 | ~200 |

All [I] estimates; stage 3 measures them (instruction counts in the emulator, then PROFILE on the DN2). 16 cued tracks at ~85 % + 7 %
is the risk: if measured too high, read tracks 1-6 from the records too (if the DSP fills their records in mode 5 [O]) or sum only
in pairs of frames.

## 3. Open questions for the User (each with a recommendation)

1. **FUNC + [TRIG] is stock's quick mute.** (a) **Recommended:** the cue owns FUNC + [TRIG] only while USB audio streams in mode 5
   (or a CUE ON switch on our USB page); otherwise stock's quick mute as today. (b) The cue always owns it; mutes only from the
   Launchpad / MUTE SET. (c) Another combo (e.g. FUNC + [TRIG] held = cue, tap = stock's mute).
2. **Dim (tap) vs full (hold): what differs?** (a) **Recommended:** both route the same (out of main and sends, on USB); dim = cued,
   full = latched against a "clear all cues" (FUNC + NO, say) and against project changes. (b) Dim = pre-listen: on USB **and still on
   main**; full = cue only (out of main and sends). (c) Dim = momentary (released when FUNC is let go), full = latched.
3. **With no cue (mask 0), what does the USB pair carry?** **Recommended:** stock's USB OUT choice (MAIN etc.), unchanged; with a cue,
   the cue sum replaces it whatever USB OUT says (OFF included).
4. **Cue level/pan:** **Recommended:** follow stock's USB PRE/POST setting (POST = track level and pan, stereo; PRE = raw, dual mono).
   Alternative: always POST.
5. **LEDs:** **Recommended:** magenta 86 / 97 on the cued tracks' keys while FUNC is held only (the keys show steps otherwise).
   Alternative: also always, over the step lights.
6. **Click when a sounding track is cued:** **Recommended:** ship without a ramp, the User listens (stock's TO MAIN menu clicks the
   same way today, a test on stock needs no build); add the DSP ramp (1.5, ~180 B, declared) only if it is heard.
7. **Persistence:** **Recommended:** run-time only, never saved; kept across pattern and project changes; cleared at power-on.
8. **Safety when nothing listens:** **Recommended:** the cue applies only while the USB IN stream runs (host streaming in mode 5, or
   mode 6); otherwise the tracks are back on main and the cued keys blink (no silent tracks with no way to hear them). Which stock flag
   says "host streaming" is [O] for stage 2.
9. **Overbridge (mode 6):** **Recommended:** the same gesture takes the tracks out of main and sends; the DAW monitors their own
   Overbridge channels. Alternative: cue off in mode 6.
10. **Muted + cued track:** stock mute drops its trigs, so it is silent on the cue too. **Recommended:** keep (mute wins).

## 4. Build plan (stages, checks, wall clock)

Relevant steps only; no full gate per stage; ONE brick-risk run for the test build at the end (with whatever else is batched).

| stage | work | checks | wall clock |
|---|---|---|---|
| 2. measure (emulator, no build) | TO MAIN off in stock's menu -> `0x80005374` bit; runner: frame `+0x2c` bit t -> main bus without track t, A[t] unchanged; send words' frame offsets (turn a send, diff the frame, as live control stage 4); stock FUNC + [TRIG] press/release timing and FUNC-held LEDs; "host streaming" flag; records in mode 5 for tracks 1-6 | the measurements written into this doc; **stop for the User's answers to Q1-Q10** | ~2.5 h |
| 3. ColdFire build (`csrc/cue/`, branch `claude/cue`) | mask + states, `cue_pop`, LED claim + poll, frame override, `skl_usbout` sum (asm), CUE SET 70, LIVE STATUS 12 | new `scripts/emu_cue.py` (gesture tap/hold, eaten keys, LEDs, frame words with mask 0 bit-identical to main's and with mask set the bits + zero sends only, the USB words = the sum of the cued channels), `linkfast`, `overbridge` (declared sites), `unit`, `emu_live_ctl13` + a CUE SET scenario, `--only preflight,code-fresh,rebuild,symbols,coldfire`; DSP steps reused (image unchanged) | ~5 h |
| 4. test build | merge to main (relevant tests passed), brick-risk steps on the build (batched with other features going to the DN2), or as a Multitone guest the quick checks (~5 min) | `ship_gate.py` brick-risk profile / guest quick checks | ~1.5 h (guest: ~0.3 h) |
| 5. on the DN2 | Claude installs it; the User listens with a Mac at high speed (USB AUDIO/MIDI): cue 1, 2, 16 tracks; main/phones lose them; sends silent; tails; click; PROFILE with 16 cued | the numbered tests in FIRMWARE.md / CHANGELOG | ~1 h |
| **total (DN2 side)** | | | **~10 h** (~8.8 h as a guest) |

Not in this plan: jank's pads and reading (`claude/lpcue`, the jank session), the full-speed USB patch (`claude/usbfs`, needed only for
an ESP32-S3 host; the S31/P4 or a Mac hear mode 5 at high speed).

## 5. Stage 2 measured, stage 3 built (2026-11-30, after the User's answers)

The User: FUNC tapped then [TRIG] = DIM (USB + main + sends), FUNC held + [TRIG] = BRIGHT (USB only, sends off), one
track at a time, stays cued when the USB host goes away (changed 2026-12-06: it is cleared as soon as USB CUE is not active, section 7).

Measured on stock 1.12 (stage2.py, the coupled emulator, ui1200M) [M]:
- TO MAIN: settings long +264 (0x42432b69) -> 0x80005374 by 0x40025a58 (called only on a settings change: 0 calls in
  300 idle periods) -> frame +0x2c (bits 0..15) / +0x2e (bits 16..: returns). Confirmed.
- Sends: stock's setter ids 68 DEL / 69 REV / 67 CHR write the sound's cells 86 / 87 / 88; the per-voice target and
  modulated rows follow (every voice slot on that sound).
- FUNC + [TRIG 3]: the mute toggles on the TRIG press (within 3 periods); while FUNC is held every trig LED is (2, 26),
  a muted track's (2, 1). FUNC tapped alone changes nothing (mute, LEDs). [TRIG] alone moves the active track's LED.
- The voice slots point at track 1's sound while stopped: the send cut is per voice slot (VOICE_SOUND), as fxs_frame.

Built (branch claude/cue, a783a466 + a3daac39 test + 394adb04 livectl checks bumped to protocol 12): csrc/cue/cue.c.
The USB pair needs no sum (one track): stock's own "L:Tn R:Tn" bytes 0x80005362..65 set every frame, stock's decoder
0x40025982 called again at the end. No DSP change, no new stock site. emu_cue.py: 36/36 PASS; cue_frame 25
instructions a frame with no cue (no write), ~176 with BRIGHT; cue_key <= 66 an item.

## 6. Gesture corrected (the User on the DN2, 2026-11-30)

"you did not understand the press fct, release and press again. it is mixed up with the mute function". Now:
FUNC held + [TRIG] = stock's quick mute, untouched; FUNC tapped then [TRIG] (within a second) = DIM; FUNC tapped, then
pressed and held again (within a second) + [TRIG] = BRIGHT. The system meter does not read FUNC any more (since
2026-11-28 it is [TEMPO] tapped twice; `mtr_key` only clears `mtr_func_ended` on FUNC items), so the tap-and-hold
belongs to the cue alone. A second hold let go with no [TRIG] does nothing; a knob turn or another key during it makes
FUNC a modifier for that key (stock's).

## 7. Cue mode (the User, 2026-11-30, replaces sections 5-6's gesture)

- FUNC clicked (pressed and let go within 0.5 s), then pressed again within a second and HELD: cue mode while FUNC is
  down. Plain FUNC held + [TRIG] stays stock's quick mute.
- In cue mode: [TRIG n] tapped = DIM (cue and main), held 0.4 s = BRIGHT (cue only, sends 0); the same again = off; one
  track at a time (the User: "one single/solo cued track (to be cpu aware)"). The 16 [TRIG] LEDs (2026-12-01, the User: "all the keys purple, very
  dimmed, and only the active/cued one very bright purple"): all magenta, the cued one (DIM or BRIGHT) 97, the other 15
  (all 16 with no cue) 83 (4/0/4 of 63 in every LED INTENSITY set; 82 is 1/0/1); outside cue mode the [TRIG] LEDs are stock's (2026-12-01, the User on the DN2: the
  purple only while cue mode is held; the cue stays set and heard). Knob A = cue volume 0..127 (default 100), reported only (jank's analog DAC); knob B =
  balance 0..127 (default 64). Both run-time only.
- The USB pair while a track is cued = the headphone mix, made in stock's mode-5 fill (`skl_usbout`, its two EMAC
  products a sample, as stock's mono fold): L = main L x (127 - B) / 127 + track L x B / 127, R the same; d3 = -1.0
  exactly at B 0 (main as stock sends it), d4 = -1.0 at B 127 (the track as stock's L:Tn R:Tn). Measured in the
  emulator (mode 5, a pattern in the receive halves): B 0 main bit for bit, B 127 the track bit for bit, B 64 the blend.
  Cost: two more channel reads a sample than stock's stereo path, the same two products: ~0.5 % of the CPU [I], only
  while a track is cued. No DSP change; `stockout` untouched.
- LIVE STATUS protocol 14, 131 bytes (CUE SET renumbered 76, 2026-12-01: 72..75 went to PRESET and the Launchpad's commands): 125 cue mode (1 while FUNC is held in it), 126 mode (0, 1 DIM, 2 BRIGHT),
  127..128 mask, 129 A, 130 B. CUE SET 76: `u8 mode, u16 mask [, u8 A, u8 B]` -> those six bytes; no data reads.

## 8. Only with jank as the DAC (the User, 2026-12-01; replaced by section 11, 2026-12-05)

"can the cue mode only enable when jank is connected and in audio/dac mode?", then: "audio/dac mode" = jank used as the
audio DAC, NO Launchpad. The click and a half enters cue mode only while all four hold (`cue.c jank_dac`):

| condition | the DN2's word |
|---|---|
| USB AUDIO/MIDI on the full-speed configuration (the host is full speed only: jank's ESP32-S3) | `usbfs_on` (csrc/usbfs) |
| the audio IN stream runs | `usbfs_rec.in_pkts` (+0x64, one a ms) moved within the last second |
| live control's host | REMOTE CONTROL ON (`set_remote`) and a live request within the 10 s lease (`lc_at`) |
| no Launchpad | `lc_on` 0: jank's LIVE ON asks for the note push only with a Launchpad (jank `firmware/main/usb_lp.c` `live_pump`: `jdl_want_push(&s_jdl, s_lpx_up)`; alone it sends LIVE ON 0) |

Otherwise FUNC and every key are stock's (FUNC held + [TRIG] = quick mute). When the condition stops holding (jank
unplugged, a Launchpad plugged, the stream stopped, the lease over), at the next UI pass cue mode is left as if FUNC
were let go ([TRIG] LEDs stock's; FUNC's release no tap; a [TRIG] still down keeps its release dropped, decides
nothing), and **any cue is cleared**, the keys' and CUE SET's alike (a track back on main and its sends): outside USB CUE
nothing could undo it (the key gesture is refused there). 2026-12-06, measured on the DN2: a cue left on T1
(`cue_state` track 0, `cue_route` 0x100, `cue_sets` 1, `cue_refused` 5) while the USB mode was switched away from USB
CUE took T1 off the main bus (its own stereo block still had signal), so T1 was silent while T2/T3 played. Until then a
cue made by CUE SET (76, e.g. jank's Launchpad cue pads) stayed "as the host's". Now it lasts only while USB CUE is
active: `cue_poll` (the UI task, every pass) clears it when `cue_host()` is false. While USB CUE is active a CUE SET
works as before. The clear is one 16-bit store of `cue_state`; the audio ISR reads it once per frame
(`cue_route_now`) and fades the switch out as for any cue change, so it cannot see a half-written state.

**The role is declared (2026-12-02, protocol 15).** LIVE ON `44 {1, u8 what}`: bit 0 the note push (jank with a
Launchpad), **bit 1 (`LC_DAC`) "jank is the audio DAC, no Launchpad"**; other bits status 2. Live control is on while
`lc_on != 0`: every request, the lease, the JANK page ("connected"), the key and link pushes; the note push only with bit
0. LIVE STATUS byte 1 is `lc_on` (2 or 3 now possible). `cue.c jank_dac` takes the declared role (bit 1 without bit 0);
an older jank alone sends LIVE ON 0 (live control off, every request but 44 status 4) and is still taken as jank alone,
as before. jank's side (not made here; spec for the jank session): `core/jank_dn2live.c send_on`, the byte
`on[1] = d->no_push ? 2 : 1` once the Digitone's LIVE STATUS said protocol >= 15 (`d->st.proto`), `0 : 1` before that
(an older DN2 answers bit 1 with status 2, which jank reads as "no live control"); `d->st.push` (byte 1) is then a role
mask, not 0/1. Checked: `emu_cue` (LIVE ON 2 enters cue mode, 3 refused) and `emu_usb_notice` (LIVE ON 2: on, MIXER
answered, no note push; 4 refused; 0 off).

## 9. "BRIGHT leaves the track on the main" (the User on the DN2, 2026-12-04): measured

On the DN2 (Wishes v1.0.0, the FM-1 as the DAC host: LIVE ON {1, 2}, reading IN 0x83) the User held [TRIG] 0.4 s in cue
mode; the key went bright purple and the track still played. The User's ruling: the cue overrules stock's AUDIO ROUTING
TO MAIN, whatever that setting is.

**Stage 2's DSP check had never been run.** Section 4 planned "runner: frame +0x2c bit t -> main bus without track t";
section 5 measured only the ColdFire's words (the settings -> 0x80005374 -> frame +0x2c), and `emu_cue` checks only those
words. Both are now measured, on v1.0.0 (sha256 5ac87d69...) [M]:

- **Runner, `cuemain`** (`scripts/sharc_cuemain_step.py`, part `sharc:cuemain`): a sine in the voice slots, frames poked
  as the cue writes them, stock image and build side by side. DM(0x257aa8) at the main-bus loop = the frame's word every
  block; solo: the main bus 0.84 peak with no cue, 0.0 with BRIGHT and 0.0 with stock's TO MAIN off; mix with BRIGHT:
  the bus = the other tracks' blocks summed, T left out, exactly; T's block and its TDM pair as with no cue; the build's
  bus, mix words, blocks and TDM 0..13 = stock's bit for bit in every scenario (the cue changes no DSP code). 23 PASS.
- **Coupled, `cuebus`** (`scripts/emu_coupled_cue.py`): a stock note on track 2 (ui800M), cue_set BRIGHT, the
  ColdFire's own frames into the DSP. Every period +0x2c = 0x2, the voice's three send words 0, DM(0x257aa8) = 0x2; the
  loop's adds (both buses, read before and after it, sw 0x1c2038 -> 0x1c2076) = the other tracks' blocks with residual
  0.0, where adding T would leave T's whole size (1.0 x T); T's block sounds (0.012). Cue off: the loop adds T again
  (residual 0.0), its sends back. Stock's TO MAIN off for T through 0x40025a58 (its menu's copy): the DSP leaves T out
  the same way, and a BRIGHT on and off over it keeps 0x80005374 = the setting (bit T set).
  With one of ours on the track (`--ours 52`, DRONE) the loop leaves it out the same way (residual 0.0).
- No rewrite race: cue_frame and the frame fill both run in the audio interrupt, cue_frame first (`smp_mod_apply`), and
  0x40025a58 runs only on a settings change; the coupled frames carried the bit every period.

So in both emulators BRIGHT takes the track off the main bus (and so off the master chain, MAIN OUT, the DN2's
headphones and TDM 0/1), with stock machines and over stock's own setting. **What the DN2 showed is not reproduced.**
Not measured, for the device test:

1. **The FM-1's headphones carry the cued track by design.** The FM-1 plays only the IN pair (optimist
   `docs/LAUNCHPAD-DN2-DESIGN.md`, stage 2), and the IN pair while a track is cued is the headphone mix: main x (127 - B) /
   127 + track x B / 127, B 64 by default. The track is in it at about half level, DIM or BRIGHT; only the DN2's own
   outputs lose it. Heard on the FM-1, BRIGHT and "still on the main" sound alike; MAIN OUT is the place to listen.
2. **The hold may have been read as DIM.** HOLD_FR is 600 frames = 0.4 s exactly, measured from the press's pop to the
   first repeat or the release; DIM and BRIGHT light the same LED (97). LIVE STATUS byte 126 (1 DIM, 2 BRIGHT) says which.
3. **What the emulators do not hold:** the coupled harness does not compute the master mix (0x268438 reads 0.693, TDM
   0/1 full scale, with no note at all), so the stages after the main bus are checked only through the bus.

## 10. v1.0.1: USB OR main out, the cue screen (the User, 2026-12-04)

The User's rule: **"audio goes to USB OR main out"**. A cued track plays on USB and not on main out; every other track
plays on main out and not on USB, blended by the cue / main fader. Then: "when we double tap funct: the screen should
swich to a screen with two knobs. Knob A: main/cue mix for the usb out (default 127 and remember the setting globally)
Knob B: usb volume out (default 127 and rememebr the sertting globally)"; on the questions: "dont reinvent the wheel".

**Routing** (`csrc/cue/cue.c cue_frame`):

- **Every cue leaves main out.** DIM (a tap) now routes exactly as BRIGHT (a hold): TO MAIN's bit in 0x80005374 and the
  frame, the track's three send cells 0. The User did not say whether the two should still differ; both states stay
  (LIVE STATUS 126, CUE SET 76 modes 1 / 2, the same LED 97) so the FM-1's and jank's parsers stay right, and they
  route the same.
- **The fader applies with no cue too**, while cue mode's conditions hold (`jank_dac`, section 8): USB = main x
  M(MIX) (section 13; until 1.1.0 (127 - MIX) / 127). `cue_poll` (the UI task) stores `cue_dac`; the audio ISR reads it, never `jank_dac` itself. In
  `skl_usbout`'s cue path y is main again with d4 = 0: the same two channel reads and two products a sample as stock's
  stereo USB OUT MAIN. Outside those conditions the USB pair is stock's, as before.
- **MIX starts at 127 (the cue alone).** With nothing cued and MIX at 127 the USB pair is **silent** until MIX moves
  toward main: the FM-1's / jank's headphones hear nothing at the first power-on until the knob is turned. That is the
  rule as given (the User's ruling, kept).

**The cue screen** (`csrc/cue/page.c`, drawn by `page.c wr_screen` before every other page of ours): today's cue mode,
unchanged (FUNC clicked, then pressed and held, only with jank / the FM-1 as the DAC; the purple [TRIG] LEDs as
before). While FUNC is held in it the glass shows: a title bar as stock's ("CUE", the cued track T1..T16 or "--" at its
right end), and two knobs in stock's own cell widgets and places (`widgets.h`, as the send pages' second page):

| knob | label | value | role |
|---|---|---|---|
| A | MIX | `cue_bal` 0..127 | the main / cue mix of the USB out: 0 main alone, 127 the cue alone (until v1.0.0: knob B) |
| B | VOL | `cue_vol` 0..127 | the USB out volume, reported to the host in LIVE STATUS (until v1.0.0: knob A) |

Every knob is the cue screen's while it is up (C..H dropped: the page under it is not turned blind); stock's page
comes back when FUNC is let go. Nothing of ours is drawn alone over it (the `lcm` rule, as the JANK page), and
stock's pop-up strip and the send pages' 1/2 tag are not drawn over it.

**Remembered globally** (`csrc/jump/jump.c`): the instrument's setting, not a project's, in Wishes' settings sector WSET
(0x5FFD00): word 4 = `'CU' << 16 | VOL << 8 | MIX`, word 5 its complement. Words 0..3 are as before, so an earlier build
reads this WSET as its own (and writes words 4.. as 0: MIX and VOL back to 127, nothing else lost); DN2S (upstream's)
gets words 4.. = 0 as before. `cue.c` puts the two values once, when cue mode is left with one of them turned
(`set_cue_put`); `jmp_poll` (the UI task) writes WSET and DN2S at its next pass, as for every other setting; never the
audio ISR, never per detent. A put before the +Drive is read waits for the read, then is written with the sectors'
other settings as read. CUE SET's values (the host's) are not written.

**[TRK] held** (stock's track select on the [TRIG] keys: the selected track red, the others white). The User (the
same day, after trying the first v1.0.1 test build): "we dont change anything for non cued tracks. cued track are
dimmed puprle when not selected, bright purple when selected", "only while the pruple cue mode is available". So
only while cue mode is available (`cue_dac`) and a track is cued, `cue_led` (the same claim in `rec.c bn_led_walk`, the
first write wins) lights the cued track's key 97 when it is the selected track (`UI_TRACK`), 83 when not; every other
key, and everything with nothing cued or without jank, is stock's. `cue_poll` asks a compose when [TRK]'s state or the
selection changes while it claims.

**The switch's crossfade** (the User, the same day, from the FM-1's side: "when switching track cue there are little
glitches. we should do a short xfade on the dn2 (usb and main out)"; the FM-1 measured its stream clean, 0 drops, 48
frames a packet). The main bus takes a track whole or leaves it: TO MAIN is a bit tested in stock's main-bus loop
(section 1.1), with no gain, and a ramp there would be stock DSP code (section 1.5, the stockout rules). So the switch
is made in silence, on the ColdFire alone (`cue.c cue_route_now`, `cue_fade`): the tracks a switch moves (the one
leaving the cue, the one entering it) fade out over 8 frames, the routing words (TO MAIN's bit, the send cells, the USB
pair's channels) change at 0, then the tracks fade in over 8 frames. 8 frames of 1/1500 s each way: 5.3 ms out, 5.3 ms
in, 10.7 ms in all. The fade scales what the frame carries (as MUTE SRC does, `rectrig.c ms_frame`, which now calls
`cue_fade` last): the moved tracks' voices' LEVEL (frame byte 116 + 2v) and three sends; the cued track's USB share
(d4) with it. A new cue during a fade goes on from where the fade is. A DIM / BRIGHT change on the same track moves
nothing and fades nothing. Without jank as the DAC (a host's CUE SET alone) the USB pair goes back to stock's USB OUT at
the switch, as before (not that path's use).

**CUE SET 76 / LIVE STATUS:** byte layout unchanged: 129 = VOL (`cue_vol`), 130 = MIX (`cue_bal`); CUE SET's optional
bytes are `vol, mix` in that order. Only which knob turns which changed.

**Checks:** `cue` (`scripts/emu_cue.py`): DIM's TO MAIN bit and sends 0; the no-cue fader with and without jank; the USB
pair per case; the cue screen on the glass (PNGs); MIX / VOL on A / B; the settings sector (served +Drive): written
once on leaving, nothing while FUNC is held, read back at power-on; [TRK] held with and without a cue, selected or not, jank gone. `cuebus` (`scripts/emu_coupled_cue.py`): a DIM run
with BRIGHT's five links. `sharc:cuemain`: the frame words are the same for both modes. The crossfade: `cue`'s xfade (the
USB pair read every frame across cue on, off, on, moved: no step above 1/8 of the track's level, TO MAIN's bit changed at
the frame the track's USB share is 0) and `cuebus`'s link 11 (the note held: the DSP's TO MAIN bit flips only while T's
block is silent, the USB gain and the frame's LEVEL step at most 1/8 a block; `--break hard`, the words switched in one
frame as before, is its negative control).

## 11. USB CUE: an explicit mode (the User, 2026-12-05; replaces section 8's condition)

The User's choices (relayed 2026-12-05): USB CONFIG gets a fourth row, **USB CUE**; cue mode is entered **whenever USB
CUE is active** (no "host reads the audio" condition, and no Launchpad condition either: a host that declares a
Launchpad, LIVE ON 1 or 3, enters cue mode too, `cue_host()` checks `usbcue_on()` alone, `emu_cue` checks LIVE ON 1 and
3; corrected 2026-12-14, this line said "Launchpad hosts still excluded"); a full-speed host (jank, the
FM-1) switches to USB CUE automatically, from a saved OVERBRIDGE, USB MIDI **or USB AUDIO/MIDI**, labelled **USB CUE
(AUTO)**, and back to the saved row on unplug; **VOL (knob B) is always applied on the DN2**, every host. Checkpoint A
(this section) keeps 2 channels; 4 channels to a computer at high speed (1-2 main, 3-4 the cue mix) is checkpoint B.

**Storage, safe for stock 1.12 and older builds.** USB CUE is mode 5 (USB AUDIO/MIDI) underneath. Stock's saved byte
(0x405ce898, getter 0x400bb798 and setter 0x400bb7ba clamp it to 0..2; the power-on pick 0x400cf216 reads it raw and
five places test "== 2") stays **2**; USB CUE is **WSET bit 12** (`jump.c` `SET_WISHES_W` 0x1FFE, `usbfs.c` `SET_USBCUE`),
honoured only with that 2 (`usbcue_chosen`). Stock 1.12, or a build before this one, reads plain USB AUDIO/MIDI.

**The menu** (`csrc/devtest/usbcfg.c`): rebuild's three stock rows get our box draws (`dt_usb_draw_ob / _midi / _am`,
three `move.l #draw,%d0` edits in rebuild), then `dt_usb_item` adds USB CUE and REMOTE CONTROL. Every row's box shows
the **active** row: the automatic switch on, or USB CUE chosen, ticks USB CUE (its label "USB CUE (AUTO)" while the
switch is on, `usbcfg.S dt_usb_cue_label`); otherwise stock's setting's row. USB AUDIO/MIDI's label is stock's again
(the 2026-12-02 "AUDIO+MIDI (JANK)" label edit is gone). USB CUE's YES (or a turn right) = `usbcue_choose`: stock's
setter(2), bit 12, stock's mode switch to 5.

**Hook S** (stock's setter's entry, `usbfs.S usbfs_hand_hook`; its only callers are the three rows' YES / turn, guarded
by `coldfire.py` `USB_HAND_GUARDS`): a row chosen by hand forgets the automatic switch (`usbfs_saved` 0) and clears bit
12, then the setter goes on. Before it, a hand choice while switched did not stick (the unplug went back to the old
saved row while the menu showed the new one). Kept as before: a hand choice of OVERBRIDGE or USB MIDI while a full-speed
host stays plugged can switch again at the host's next SETUP.

**The automatic switch** (`usbfs.c usbfs_speed`): as before from a saved 6 or 2; now also from a saved 5 unless USB CUE
is already chosen: `usbfs_saved` = 5, the mode word stays 5 (no re-enumeration); unplug or a high-speed host clears it.
The note (`usbnote.c`) says "USB CUE" (was "USB AUDIO+MIDI"); back: "USB OVERBRIDGE" / "USB MIDI" / "USB AUDIO/MIDI".

**Cue mode's condition** (`cue.c cue_host`, replaces `jank_dac`): `usbcue_on()` (mode 5 and either the switch or USB CUE
chosen). **A Launchpad declared no longer refuses it** (the User, 2026-12-05: the FM-1 with a Launchpad on its hub
declares one, LIVE ON bit 0, and cue mode had worked there before protocol 15); a key cue and a CUE SET cue (the
Launchpad's cue pads) set the same cue, the last one wins. The IN-stream and the
REMOTE CONTROL / lease conditions are gone: USB CUE chosen with no host at all enters cue mode. `cue_dac` now means
"USB CUE active" (the fader with no cue, the [TRK] LEDs).

**VOL applied on the DN2** (`cue.c cue_frame`, `vol_of`): both gains are x VOL / 127 (32-bit, no 64-bit helper;
VOL 127 leaves them exact, so MIX 0 / VOL 127 is still stock's USB OUT MAIN bit for bit). LIVE STATUS byte 129 still
reports VOL. **The jank and Optimist (FM-1) sides must stop applying VOL** to their DAC volume, else it is applied twice
(not edited here: their repositories are other sessions').

**Checks** (relevant steps; no full gate): `usbnote` (`emu_usb_notice.py`: the five rows' labels and the one ticked box
read on the glass in each state, USB CUE (AUTO) from 6 and from 5, the menu writes nothing, hook S, `usbcue_choose`;
the notes "USB CUE" and back "USB AUDIO/MIDI"); `cue` (`emu_cue.py`: refused in USB MIDI, plain USB AUDIO/MIDI, bit 12
with the setting not 2, and with a Launchpad; entered in USB CUE chosen with no host and in USB CUE (AUTO); VOL 64 halves
the pair, VOL 0 silences it); `test/test_devtest_usbcfg.py`. The YES freeze in the emulator, measured
(2026-12-05, a control run): stock's OWN row (USB AUDIO/MIDI's YES from USB MIDI, no code of ours in the path but the
setter's hook S) stops the same way: the setter wrote 2, stock's switch 0x40006c16 was called once, the mode word stayed 2,
no row was drawn again, and 500 ms of emulated time took 994 s, the PC almost always at 0x400043a0, stock's teardown
waiting for ENDPTFLUSH (0xfc0b01b4) bit 17 to clear, which the emulator (no USB controller, the register plain memory)
never does. So the freeze is the emulator's, not USB CUE's; the menu checks set the words and call `usbcue_choose` with
the mode already 5 instead.

## 12. USB CUE's 4 channels to a computer (the User, 2026-12-05; checkpoint B)

The User's choice: in USB CUE a **high-speed** host (a computer) gets **4 channels**: 1-2 the main mix (what stock's USB
AUDIO/MIDI sends), 3-4 the cue mix (MIX and VOL, section 11). jank and the FM-1 are full-speed hosts: they keep the 2
channels (the cue mix) at full speed, unchanged. Plain USB AUDIO/MIDI and OVERBRIDGE stay stock's, byte for byte.

**The descriptor** (`usbfs.c` `PATCH`, its third column): stock's configuration (0x402fc3c3, in RAM) with three bytes
changed while USB CUE is on a high-speed host and put back otherwise: terminal 5's bNrChannels (+0x44) 4, AS_GENERAL's
bNrChannels (+0xd1) 4, iso IN 0x83's wMaxPacketSize (+0xe1) 112 (7 frames of 16 bytes: 6 a ms at 48 kHz, one more for
the clock's drift). `usbfs_speed` picks it at each SETUP (`usbcue4` = high speed and USB CUE chosen: our entry, whose
setup `usbfs_setup` writes EP3 IN's capability 0x40700000 after stock's).

**Re-enumeration.** A host reads the channel count once, at enumeration. So a row changed by hand while a high-speed
host is connected makes it enumerate again: USB CUE's YES from USB AUDIO/MIDI (`usbcue_choose`, the mode word already 5)
and USB AUDIO/MIDI's YES from USB CUE's 4 channels (hook S, `usbfs_hand(2)` with `usbcue4`) call stock's teardown
0x40006bac and its deferred attach 0x40006bc6 (what stock's own mode switch does). OVERBRIDGE and USB MIDI change the
mode word, so stock's switch does it. A full-speed host is never re-enumerated by this (2 channels both ways). An unplug
ends the 4 channels (`usbfs_unplug`).

**The audio path** (no change unless `usbcue4`):
- `skl_usbout` (`hooks.S`, the audio interrupt's USB pair) also writes `usbcue_out4` (32 frames of 4 longs): main L R
  as read (channels 0, 1), then the 2-channel pair it already makes (the cue mix); its tail gives stock's IN fill
  0x40003d00 that buffer, 64 units, instead of stock's 32-frame one.
- The fill's IN path counts **8-byte units**, 2 a frame (F1 `usbfs_in_reset` 12 units a packet; F3 `usbfs_in_rate` the
  frames from stock's accumulator stored x 2, so a packet never splits a frame; F6 `usbfs_cb_mask` the SOF phase x 2).
- The ring: 16 slots of 112 bytes at 0x80009700 (the full-speed area, unused at high speed; F2 `usbfs_in_slot`). The
  stream's start (`usbfs_in_start`) primes 11 silent packets of 96 bytes, as stock primes 11 of 48.
- The silent frame (C2 0x400279ba, `usbfs_silent`: the interrupt's path while 0x4058f54c is set) clears and gives the
  4-channel buffer, else stock's.

**Room.** B takes 303 bytes of the packed image. To make room, the full-speed audio path's counters and the record's
counts went (`usbfs_note`, its wrapper and calls, site R at 0x40003f8a; the record keeps the last SETUP's PORTSC,
choice and entry, its fields at their offsets): 202 bytes.

**Checks.** `usbcue4` (`scripts/emu_usb_cue4.py`, new): USB AUDIO/MIDI after USB CUE byte for byte stock's (the
configuration, every IN / OUT / feedback dTD, the memory; stock's own image the control); USB CUE: the three bytes, EP3
IN's capability, the prime, 96-byte packets of whole 4-channel frames in order (80 / 112 at a clock 0.01 % slow / fast),
the SOF phase in units, the silent frame; the re-enumeration (teardown and attach counted). `cue` (`emu_cue.py`, usb4):
every frame main L R then the cue pair, with a track cued and without; the fill given the 4-channel buffer. `coldfire`,
`overbridge`, `linkfast` (`usbwin`: C2's stub against stock with the flag off), `usbfs`.

**On the DN2 (not measurable in the emulator).** A computer recording 4 channels in USB CUE: 1-2 the main mix, 3-4 the
headphone mix, no clicks over minutes; the switch USB AUDIO/MIDI <-> USB CUE with the computer plugged (it then sees 2 or
4 channels); jank and the FM-1 still 2 channels.


## 12. jank's DAC follows VOL (the User, 2026-12-11; protocol 17)

jank's first DAC unit (TLV320DAC3100) played the DN2 very quietly: its fixed start level (about -32 dB analog) times the
DN2's digital VOL. The User: "we have on the cue screen on the dn2 a cue volume, why not send that to set the dac
volume ??" So a host may now declare that **its DAC follows VOL**:

- **LIVE ON bit 3, `LC_DACVOL` (0x08), protocol 17** (`csrc/livectl/live.h`, `live.c`). It combines with bits 0..2. An
  older Wishes (protocol 16) refuses an unknown bit with status 2 and leaves live control as it was: jank sends bit 3
  only when LIVE STATUS byte 0 is 17 or more, and resends without it on status 2.
- **While `lc_on` holds bit 3**, `cue_frame` builds both USB gains from MIX alone, as at VOL 127: the host sets its
  DAC's analog volume from LIVE STATUS byte 129 (jank: 0 mute, 127 its ceiling). VOL is still turned by knob B, stored in
  WSET, reported in byte 129, and settable through CUE SET. MIX stays digital on the DN2.
- **When the bit goes** (LIVE ON without it, LIVE OFF, the 10 s lease lapsing, USB down: `lc_on` 0), the next frame
  applies VOL on the DN2 again, so a host that vanishes never leaves the DN2's USB pair at full volume into another DAC.
- **Hosts without the bit** (the FM-1, jank before protocol 17) keep section 11's rule: VOL applied on the DN2, their DAC
  at its fixed level.

**Checks:** `emu_cue.py` (`cue`): LIVE ON {1, 0x0A} gives DIM B 0 VOL 64 = main exactly and no cue B 64 VOL 0 = main (full
at noon, section 13; VOL left out), with the VOL still reported; an unknown bit (0x10) is refused with status 2 and live control
unchanged; LIVE ON {1, 0x02} again gives DIM B 0 VOL 64 = main x 64 / 127. The live-control steps expect protocol 17.

## 13. MIX: both at full at noon (1.1.0)

The User, 2026-12-11: "cue mix : at noon both should be at 100% volume". DJ mixers' CUE / MASTER headphone knob works
this way (Pioneer's, as its users describe it: centre = both at 100 %, each end = one side alone); a crossfader's
constant-power law (-3 dB each at the centre) and the linear one Wishes had until 1.1.0 (-6 dB each) are the other two
laws in use.

- **The law**, A = MIX 0..127: main M(A) = 1 for A <= 64, else (127 - A) / 63; the cue C(A) = 1 for A >= 63, else
  A / 63. A 0 is main alone, A 127 the cue alone (both exact, as before); A 63 and 64 both at full. In Q31 a 63rd is
  34087042 (2^31 / 63, rounded down), 1.0 is 0x80000000 exactly; VOL (or the host's DAC, section 12) scales both.
- **The sum can pass full scale** (main and the cue each up to full). `skl_usbout` (stocklink hooks.S 3.) sets the
  EMAC's saturation (MACSR OMC) for the cue's mix only, so a loud sum clips at the top or the bottom instead of wrapping
  to the other sign; it puts stock's mode bits back after the mix (the flags as the MACs left them, d0 / d1 as stock's).
  Stock's own USB OUT path (no cue mode) is untouched.

**Checks:** `emu_cue.py` (`cue`): DIM B 64 = main + the track, B 32 = main + the track x 32 / 63, B 96 = main x 31 / 63
+ the track; no cue B 64 = main, B 96 = main x 31 / 63; main and the track each at 3/4 of full scale at B 64 clip
(L >= 0x7FFFFF00, R <= -0x7FFFFF00), not wrapped.

## 14. Overbridge: the cue output on the INPUT pair (2.0)

The User, 2026-12-20, for the Fades DJ app's DN2 deck: "bind cue output an overbridge output"; Fades (or an external
mixer) mixes, the DN2 does not.

- **When:** cue mode and the cue work while the USB mode word is 6 (Overbridge), as in USB CUE. They stay for as long
  as the mode is 6 (the Fades session); the mode left clears the cue, as USB CUE left does.
- **The cue itself** is the same as in USB CUE: the track off main (TO MAIN bit) and its three sends at 0. Its own
  Overbridge channel (T n) kept it until 2026-12-21 (section 16: now silent while cued); the DSP's records and slots are
  not touched.
- **Only when the host asks** (the User, 2026-12-20: the Wishes app and plugin use 40 / 41 as the DN2's input): LIVE ON's
  bit 5 (`LC_OBCUE` 0x20, protocol 21), held like `LC_DACVOL` (the lease). While a host holds it, 40 / 41 are the cue
  output: the cued track raw, or zeros with no cue. Without it (clear, the lease lapsed, LIVE OFF, the host gone),
  40 / 41 are stock's input bytes, bit for bit, a cue or not. LIVE STATUS byte 0 says 21, byte 1 echoes the bits held.
- **The cue output:** while a track is cued and the bit is held, the packet builder (`csrc/obfast` `obf_cue`, at `obf_build_pair`'s end)
  copies the cued track's pair raw (no gain) over Overbridge's INPUT pair, channels 40 / 41 (bytes 134..139 of each
  140-byte sample). T1..T6: the low 3 bytes of the receive-slot words 2 + 2t / 3 + 2t (offsets 9 + 8t, 13 + 8t);
  T7..T16: the record pair at 56 + 6 (t - 6). `obf_cue` takes the track from `cue_route` (the routing the frame words
  carry, so the output switches at the crossfade's silent point with TO MAIN); 0: nothing copied. The builder runs in
  mode 6 only; `cue_frame` is unchanged (the same code in both modes).
- **With no track cued** and the bit held, 40 / 41 carry zeros. Without the bit (a DAW, the Wishes app) the Overbridge
  stream is bit for bit stock's.
- **MIX / VOL** (knobs A / B) turn and stay reported in LIVE STATUS (129, 130) as in USB CUE; nothing here applies them.
  LIVE STATUS 125..130 and CUE SET 76 are unchanged. There is no USB pair in mode 6 (`skl_usbout` runs in mode 5 only;
  `cue_usb` is still made, read by nothing).
- **Cost:** ColdFire only, while the bit is held: 6 byte copies a sample. Measured in `obcue` (the emulator, instructions
  a builder call, 32 samples, the bit held in 3 trials of 4): 1,249, against 1,054 without the cue output and stock's
  2,386; the builder stays about half of stock's. Not measured on the DN2. No DSP change: `stockout` has nothing to
  declare. Needs `DN2_OB_FAST` (on by default).

**Checks:** `check_stocklink.py obcue` (in the gate's `linkfast`): the builder with the bit held or not (other LIVE ON bits
at random) and a track routed or not: without the bit stock's bytes; with it the model's copy (or zeros) over 40 / 41 in
every sample, every other byte stock's, overlaps included; five faults found.
`emu_cue.py` (`cue`, part `ob`): mode 6 enters cue mode, the cue off main and the sends, the route right for
T3, T6, T7, T16, the knobs reported, uncue and the mode left restore, LIVE ON {1, 0x20} taken (protocol 21) and LIVE
OFF clearing it. `sharc_cuemain` holds the track's own block and
pair with the TO MAIN bit (the DSP cannot tell mode 5 from mode 6).

## 15. Overbridge: OUT = HP MIX, the cue on MAIN OUT and the headphones (2.0, the User 2026-12-21)

The User: "when cue mode is one with overbridge, main/headphone output become the cue output". The cue screen was
redesigned at the same time (the User: "the mix button should be a left right slider, with main on left and cue on
right"):

- **The screen** (`csrc/cue/page.c`): the title bar (CUE, the cued track T1..T16 or `--` at the right); MIX as a
  horizontal slider (knob A), MAIN on the left, CUE on the right, a tick at noon, each side's level in % under its end;
  VOL (knob B) and the new **OUT** switch (knob C: MAIN / HP MIX) on the bottom row, each with its knob's letter.
- **OUT** is remembered with MIX and VOL in WSET word 4: bit 15 (VOL's byte, bit 7). A build from before 2.0 reads
  such a word as none: its MIX and VOL go to their defaults.
- **What it does:** only while the USB mode is Overbridge (6) and cue mode applies there (`cue_avail`), with
  OUT = HP MIX, MAIN OUT and the headphones (one codec pair: one DAC page) play the headphone mix, main x M(MIX) + the
  cued track x C(MIX), both x VOL / 127, the law of the USB pair (section 13). No cue: main x M x VOL / 127.
  Overbridge's main (TX 0, 1), every track's channel and the records keep the true main mix, so Fades (or any host)
  still records and plays the real main. The cued track is the output stage's block A (post fader); stock's USB
  PRE / POST setting is not followed (the User, 2026-12-21).
- **How:** the ColdFire (`cue.c cue_out_poll`) queues `CMD_CUEOUT` (11) through the DSP's command block when what it
  says changes and every half second while on: src = `0xC0E00000 | on << 8 | track`, chan = M, thres = C (Q30),
  dest = ~src. The DSP (`dnfw.sampler.program.cue_out`, inside `wr_pvmix`, after the preview and MON, before the DAC
  guard) blends MIX_BUF in place, the gains moving at most 0.25 a block, interpolated over its 32 frames (about
  2.7 ms end to end); a moved cue's old track fades to 0 before the new one comes in. Its words: 9 at 0x2E0F40
  (F1's free tail, `sampler.machines.CUEOUT_DM`), zeros at every DSP load = idle.
- **OUT = MAIN** (or any other mode): the words go idle once the gains are home; nothing of it runs and the
  analog outputs are stock's, bit for bit (`stockout`'s declaration; proved by the SHARC step `cueout`, which also
  proves TX 0, 1 untouched and the blend against an independent float32 model).
- **Checked:** `emu_cue` (the screen's parts, knob C, CMD_CUEOUT only in Overbridge, its half-second repeat, WSET
  bit 15 saved and read back), SHARC `cueout`. Not yet heard on the DN2.

## 16. Two toggles: MAIN and USB (2.0, the User 2026-12-21)

The User: "on the cue page, i would like to have one toggle for main output (replace main output on dn2 with cue) and
one toggle for enabling the usb audio (ch 3/4) or overbridge (input channels) cue output". They replace section 15's
OUT selector. Both OFF at the first power-on.

- **The screen** (`csrc/cue/page.c`; the User's layout: "cue screen A for mix, E for mix. G usb/overbrige out, H:
  main/headphone out = cue/normal"): the MIX slider (knob A or E) above; the bottom row in the places of knobs E..H:
  E MIX's value, F VOL (stock's dial; knob F, and B as before), G **USB** (a stock toggle), H the outputs (a stock
  toggle labelled with its value, **CUE** or **NORMAL**). Right turns ON / CUE, left OFF / NORMAL. C and D do nothing.
- **Saved** in WSET word 4: MAIN at bit 15 (the old OUT bit: OUT = HP MIX reads as MAIN ON), USB at bit 7 (MIX's byte,
  bit 7). `SET_CUE_MASK` is now the tag alone (0xFFFF0000). A build before this reads a word with bit 7 set as none.
- **H = CUE**, called MAIN ON in the code (`cue_out`): section 15's cue output on MAIN OUT and the headphones, now in USB CUE as well as in
  Overbridge (whenever cue mode applies, `cue_avail`). NORMAL: the DSP's words idle, stock's outputs bit for bit (no
  DSP change: `stockout`, `cueout` as before).
- **USB ON** (`cue_usbon`):
  - USB CUE with a high-speed host (4 channels, section 12): channels 3 / 4 carry the headphone mix, as before. USB OFF:
    3 / 4 are zeros (`cue_frame` sets `cue_usb`'s two gains to 0 while `usbcue4`); 1 / 2 are the main mix either way.
  - USB CUE with a full-speed host (jank, the FM-1: 2 channels): the headphone mix whatever USB says (that pair is the
    headphones).
  - Overbridge: 40 / 41 carry the cued track raw (section 14) while USB is ON **or** a host holds LC_OBCUE (the
    coordinator's ruling, 2026-12-21: the Wishes app and Fades keep working with USB OFF). `obf_cue` tests both.
- **Checked:** `emu_cue` (the screen's cells, knobs E..H, CMD_CUEOUT in USB CUE, both toggles saved and read back, usb4
  with USB ON and OFF), `linkfast` (`obcue`: `cue_usbon` at random as a second way to ask).
- **The cued track off Overbridge** (2026-12-21, the User on the DN2: "a cued track should not send its output over
  usb/overbridge", "i would say voice cuts"): in Overbridge, while a track is cued (`cue_route`), `obf_cue` zeroes its
  own channel's 6 bytes in every sample (T1..T6 the receive-slot words' low 3 bytes, T7..T16 the record pair), after the
  copy onto 40 / 41, whatever USB says. So the cued track goes out only in the cue: 40 / 41 (USB ON or a host asking),
  and the analog outputs with H = CUE. It was already off the main mix everywhere (TO MAIN) and its sends at 0. USB
  CUE (mode 5) has no per-track channels: nothing changes there. ColdFire only: no DSP change, `stockout` unchanged.
  Checked by `linkfast` (`obcue`: the model zeroes the channel, asked or not; a new negative control `chan`).

## 17. Only with a host streaming; MIX on A alone, VOL on F alone (2.0, the User 2026-12-22)

The User: "can the cue mode be enabled only when someone is connected in overbridge mode (being in overbridge mode is
not enough). cue Screen: B should not move vol. remove the knob displayed on E. only keep the crossfader on A." Asked
about USB audio, they chose: a host streaming in USB CUE counts too.

- **A host streaming** (`cue.c cue_host`, `cue_stream`): cue mode is available only while the USB mode is USB CUE
  (`usbcue_on`, as before) or Overbridge (mode 6) **and** a host has that mode's audio stream open. The signal is
  stock's own stream words, started and stopped by its SET_INTERFACE handler `0x40006514` (alternate setting 1 / 0) and
  stopped by its teardowns (unplug, bus reset, a mode switch; `0x400035ee`, `0x40004054`), the words `usbtmp.c` reads
  for USB MODE's reasons 9 / 10 (`docs/design/system/usb-temp-mode.md` section 5):
  - Overbridge: `0x4030628c` (IN on) or `0x40306264` (the OUT stream's dTD head): the Overbridge engine or a
    plug-in, the Wishes app, Fades;
  - USB CUE: `0x4058eedc` (IN on; our full-speed start `usbfs_in_prime` sets it too) or `0x4058eeb0` (the OUT dTD
    head): a computer recording the 4 channels or playing to the DN2, and the 2-channel full-speed hosts (jank, the
    FM-1) when their stream is open. Every host with the audio stream open counts; one with only MIDI does not.
  A stream stopped for less than a second (`HOST_GRACE`, 1,500 frames: a host restarting its stream, a sample-rate
  change re-selecting the alternate setting) still counts. Longer, or the mode left: at the next UI pass cue mode is
  left, any cue (the keys' and CUE SET's) cleared, and `cue_avail` 0 sends the cue output's OFF (MAIN OUT and the
  headphones stock's), as the mode-left drop always did (section 11). Without a host the click and a half is stock's FUNC.
  The words were read in stock's code and are what USB MODE already relies on; `scripts/usb_stream_probe.py` reads
  them on the DN2 (not yet run on the DN2 when this was written).
- **The screen** (`page.c`): E's cell is empty (MIX's value gone); MIX is A's slider alone, VOL F's dial, G USB, H
  CUE / NORMAL as section 16.
- **MIX's value in %** (the same day, the User: "keep the a button for mix, but just put the percentage of cue (not
  0-127) there"): under A's slider, centred, `CUE n%`, the fader's position as the cue's share: (A x 200 + 127) / 254,
  so 0 -> 0 %, 63 and 64 -> 50 %, 127 -> 100 %. It replaces the two gains under the slider's ends (M(A), C(A), both
  100 % at noon). Display only: MIX is stored and applied as before.
- **The knobs** (`cue_key`): A turns MIX, F turns VOL, G and H the toggles; B, C, D and E do nothing (still the cue
  screen's: the page under it is not turned blind).
- **Checked:** `emu_cue` (`host`: no stream refused, then entered with it; the stream stopped while cue mode is held:
  still on at 0.2 s, left with the cue cleared after the second; a stream in a mode that is not a cue mode refused (the
  control); the same in Overbridge; knobs B and E change nothing), `cuebus` (its USB CUE setup opens the stream).
  No DSP change.

## 18. Multi-track cue (2.0, the User 2026-12-22)

The User: "implement it but we will need to find some cpu savings". Until then one track at a time (section 7, the
User: "one single/solo cued track (to be cpu aware)").

- **The state** (`cue.c`): `cue_state` is the mask of the cued tracks (bit t = track t + 1), `cue_md` their mode (DIM /
  BRIGHT, one for all: the last gesture's). Until now `cue_state` was mode << 8 | track. The cue is never saved, so no
  old value is read back anywhere; on the wire (CUE SET 76, LIVE STATUS 127..128) it was a u16 mask already: a host's
  one-bit mask means what it meant, and CUE SET now also takes several bits (it refused them before, status 2).
- **The keys**: in cue mode a [TRIG] on a track not cued adds it (tap DIM, hold BRIGHT); on a cued track the cue's own
  gesture takes it out (a tap in DIM, a hold in BRIGHT), the other switches the mode. Leaving cue mode keeps the cue;
  the host going clears every cued track (section 17). LEDs: every cued track's key bright purple (97), the others very
  dim (83); [TRK] held: each cued key bright when selected, dim when not. The screen's title shows the 16 tracks in fours:
  a box for each cued track, a dot for the others.
- **Off main and the sends**: `0x80005374` = settings | the mask (one OR); each voice slot whose sound is a cued track's
  gets its three sends at 0 (its track from its sound address with two multiplies, one bit test: the same 16 slots
  whatever the count).
- **The sum: in the DSP, not on the ColdFire.** Summing up to 16 pairs in the USB fill and the Overbridge builder would
  have cost the ColdFire about 8.5 % of the CPU with 16 cued (section 2.4's estimate). Instead the bus pass
  (`dnfw.inserts.bus cue`, right before stock's main-bus sum) adds the block of every cued track that is off main this
  block (the mask the ColdFire sends as `CMD_CUEMASK` 12, AND stock's TO MAIN word) into the lowest one's block (the
  carrier) at unity, and zeroes theirs. The output stage then sends the cue's sum on the carrier's channel and zeros on
  the others'. Everything that took one track's pair takes the carrier's, unchanged: the USB pair (`cue_usb`), Overbridge
  40 / 41 (`obf_cue`, `cue_route` = the carrier) and MAIN OUT's HP MIX (`CMD_CUEOUT`'s track = the carrier); every
  cued track's own Overbridge channel is silent (the carrier's by `obf_cue`, the others' blocks are zeros).
- **The switch**: only the moved tracks fade (old mask XOR new); the cue's USB gain fades only when the carrier changes.
- **Limits**: the DSP works on the output stage's A blocks (stock's USB POST). With PRE the output stage sends B, the raw
  tracks it makes after this pass: the cue is then the carrier alone and the other cued tracks keep their channels.
  The mask reaches the DSP through the command queue (sent on a change, again every half second while cued): a DSP
  load zeroes it for up to half a second (the cue is then the carrier alone). A cued track that is the master
  compressor's sidechain source feeds it the sum (carrier) or silence.
- **Cost**: DSP 7 instructions a block idle (a load, an AND), 95 with one cued, 1,166 with 4, 5,450 with 16 (the model's
  count, `test/test_inserts_cue.py`; about 2 % of a block). Its code made the bus pass's L2 span 0x200 longer (its
  state moved up into the pass's own free room). ColdFire: see the build's report (`emu_cpu_ab --cue`).
- **Checked:** `test/test_inserts_cue.py` (the model: 0, 1, 2, 16 cued, the latch's checks, the AND with TO MAIN),
  `emu_cue` (`multi`: 2 cued by keys, 16 by the setter, the sends with a control slot, the LEDs, the USB pair's
  carrier; Overbridge: three cued, the carrier's pair; CUE SET with several bits), `cuebus` links 12 (the real DSP:
  0, 1, 2, 16 cued, the carrier = the sum, the others 0, the rest untouched), `stockout` (no cue: bit-identical).
