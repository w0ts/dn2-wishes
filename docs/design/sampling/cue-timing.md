# CUE over USB: timing, main-out delay, clock sync (study, 2026-11-29)

Read-only study: nothing built, run or flashed. Follows `cue-usb-jank.md`. Tags: [D] read in code/docs (stock 1.12
disassembly `scratch/filter-pages/locks/main112.dis`, stock section 3 bytes), [I] inferred, [O] open.

**Decided (the User, 2026-11-29):** 2 channels. The cue lives on the DN2: track selection AND the MAIN/CUE amount.
The DN2 puts its MAIN/CUE mix on its stereo class-compliant USB pair; **jank is a pure pass-through** (USB in ->
its DAC, no knob, nothing sent to the DN2 for the cue). Point 1 of the brief (4 channels) is dropped.

## 1. The 2-channel path: what stock sends, where the cue mix goes

- **Descriptor** (stock section 3, offset 0x2faec3, built at run time: wTotalLength 0 in flash) [D]: USB Audio
  Class **2.0** (IAD protocol 0x20), one internal fixed clock, 2 ch in + 2 ch out, subslot 4 bytes / 32 bits,
  48 kHz (0x0000bb80 in the table after it). Audio IN = EP 0x83, **isochronous asynchronous** (implicit feedback),
  wMaxPacketSize **56** (7 frames x 8 B), bInterval 1 = every 125 us microframe; OUT = EP 0x03 async with feedback
  EP 0x82. MIDI on interfaces 3-4.
- **High speed only** [D: the only UAC2 configuration in the table, mps 56 per microframe; the MIDI-only configuration
  exists twice, bulk 512 and 64, the audio one once] [I: no full-speed audio]. So the ESP32-S3 (full speed) cannot
  host it; the S31 / P4 (high speed) are the route, as already chosen.
- **The fill is the ColdFire's** [D], in the SSI ISR, mode 5 (`0x4058e2a8`, USB class audio), `0x400276b2..0x40027778`:
  per SSI period (32 frames = 0.67 ms) it makes 32 stereo frames into `0x4664c074` (L +0, R +4, stride 8): each
  sample = MAC of two channels from the getter `0x400253d0(ch, frame)` with gains d3/d4 (1.0/0 or 0.5/0.5 for a mono
  fold), channels from `0x80005364/65` (USB OUT: MAIN = 0/1, a track pair, 40/41), then `0x40003d00(buf, 32)` packs
  6-frame packets (`0x40287a8c`) into 16 x 56 B buffers at `0x80009000` and primes EP 3 IN.
- **Every track reaches the ColdFire in mode 5** [D]: the getter reads RX slot `ch` for ch <= 13 and the SPI reply
  records for ch >= 14 (42-halfword stride, so **16-bit** tracks there [D halfwords; I audio depth]). This closes the
  earlier [O]: the cue SUM of any number of tracks is ColdFire-only, no DSP change.
- **The cue mix** [I, one site]: replace the two MAC loops (or hook before `0x40027768`) with
  `L = main_L * (1-k) + sum(cued tracks' L) * k`, same for R; main = RX slots 0/1, which already lack the cued tracks
  once their TO MAIN bit is off. Cost: 32 frames x (2 + 2N) reads a period; read the records directly, not through
  the getter's jsr (stock already makes 128 getter calls a period; the ISR is ~56 % of the CPU,
  `docs/guides/tools/usbprobe.md`) [I]. k = 0 and no cue on -> stock's own loop runs (byte-identical path).
- **Where k lives on the DN2** (UI decided later; options only): (a) a CUE MIX setting on a mod page (the CUE page
  under FUNC + MUTE proposed in `docs/design/sampling/cue-study.md`); (b) a knob on that page, live like a mixer
  knob; (c) a new USB OUT choice `CUE` whose amount is (a)/(b); (d) a held key + DATA knob. k and the cue mask stay
  run-time, not saved (as cue-study's CUE flag) [I].

## 2. Latency and drift, DN2 sound -> jank headphones

| stage | estimate |
|---|---|
| SHARC block -> TDM half -> ColdFire mode-5 fill (32-frame block + the double-buffered half) | ~1.3 ms [I] |
| ColdFire IN queue: 32-frame bursts drained at 6 frames / microframe | 0.1-0.7 ms [I] |
| USB HS iso: an IN transfer is usable when it completes; jank today = 2 ms transfers (`usb_uac_host.c`: 4 in flight = 8 ms *queued*, which adds no latency for IN) [D]; 1 ms (8 microframes) possible [I] | 1-2 ms |
| jank ring + rate servo margin | 1-2 ms [I] |
| I2S DMA write-ahead (e.g. 2-3 x 64 frames) | 2.7-4 ms [I] |
| codec DAC filter group delay | 0.3-0.8 ms [I] |
| **headphones total** | **~6-11 ms** [I] |
| DN2 analog main: DAC ring 2 x 32 frames (cue-study) + AK4621 DAC filter | ~1.5-2 ms [I] |

So the headphones lag the DN2's own main jack by about **5-9 ms** [I]. Note that sound in air takes ~2.9 ms a metre:
a listener 2-3 m from the speakers already hears main 6-9 ms late, so the needed L may be small or zero; it must be
measured where the User stands, not computed.

**Drift.** The DN2's IN endpoint is asynchronous: its 48 kHz is its own crystal, the packet size follows it [D for the
attribute; I that 0x40287a8c / 0x4058eec4 track it]. jank's I2S clock is another crystal: up to ~+-100 ppm apart =
~5 frames/s [I]. Uncorrected, the ring runs dry or full within seconds to minutes. jank must servo on the ring's fill:
resample (its cubic `jp_cr` exists, `core/jank_pcm.h` [D]) or trim the I2S clock (APLL on P4/S31: [O]). Held at a
fixed fill, latency is constant to about +-0.2 ms [I], which is what makes a fixed L valid.

## 3. Main-out delay on the DN2 (the DAC only)

- **Site** [D]: `wr_pvmix` (`csrc/waverider/sharc/pvmix.asm`), entered at sw `0x1c9fd2`, the driver's call of the DAC
  writer `0x1c9d3f`. It already copies the mix to the recorder's MAIN tap (`0x200a9000`) then adds the preview
  in place to the mix `0x268438 / 0x2684b8`. TX slots 0/1 (USB and Overbridge main) are written earlier by the output
  stage `0x1c244d` (cue-study table) [D]. A delay appended at the end of wr_pvmix changes only what the DAC writer
  converts: MAIN OUT and the DN2's own headphone jack (both the same DAC) [D], not USB, not the MAIN tap [I: that
  nothing reads 0x268438 after the DAC call is to confirm in the runner].
- **The delay**: a stereo ring, write the block's 32 frames, read 32 frames L behind, write them back to the mix.
  Circular index registers (I/M/L/B): ~3 instructions a word, ~200 cycles + ~30 setup a block, against `LOAD_AVAIL`
  298,615 (`docs/design/dsp-load/load-budget.md`): **under 0.1 %** [I].
- **Data memory**: Lmax 40 ms = 1,920 frames x 2 ch = 3,840 words = **15 KB**. DDR (0x80600000..0x88000000 holds only
  rings, the pool and tables, `docs/design/dsp-load/dsp-room.md`) [D], or the L2 room 0x200A9200..0x200B0000 (28,160 B,
  `dsp-cost.md`) [D in Nov; whether still free [O]].
- **Upload room: the blocker.** **201 B free** after FILTER 2 (CHANGELOG, 2026-11-27) [D]. The delay is ~25-40
  instructions x 6 B = **150-240 B** [I], plus the ColdFire side (L in one free halfword of the 2,688-byte frame).
  Needs a bit-exact shrink first (`dsp-room.md` methods) or the second load [I].
- **L changes**: the ring is written whenever the feature is on; a new L jumps the read point -> click: fade out,
  move, fade in (~2 x 32 frames) or mute one block [I]. L = 0 or feature off: one test, branch out, the stock path.
- **stockout with L = 0: bit-identical, trivially**: the code branches out before touching the mix, so mix, TX pages,
  records and the DAC page are stock's words. With L > 0 the compared words (mix, TX, records, cue-study) are
  still unchanged; the DAC page differs and is declared "differs only while L != 0", the User's call under the
  stock-code rule (CLAUDE.md) [I].

## 4. MIDI clock and Link with main delayed by L

- **Stock has no clock-out offset** [I: none in the MIDI SYNC settings known; no manual in this repo; none seen in
  code]. Send path [D]: realtime byte `0x4012343e(b)` -> `0x401233de` -> port mask `0x40048254`: bit 0 DIN
  `0x40002746`, bit 1 USB `0x40004688`. Start FA `0x400d7b8a` / `0x400d9f5a`, first F8 at start `0x400d7c14` (gated
  by `0x42432b21`), FC `0x400d9300 / 0x400d97b6 / 0x400d98e0 / 0x400da466`. The steady per-tick F8 sender was not
  found in this pass (probably via a function pointer) [O].
- **Recommended: compensate on jank, no DN2 clock code.** jank already has `offset` -100..+100 ms, 10 us steps,
  stored, "moves the MIDI clock against the Link session" (`jank/docs/firmware.md`, `core/jank_ctl.c`) [D]. With the
  DN2 slaved to jank's MIDI clock, set offset = -(L + the DN2's clock-to-sound time): the sequencer runs L early, its
  delayed main lands on the Link grid, and the USB headphone path (lag ~ L) lands there too [I; sign to confirm].
- **DN2 as master instead**: a timestamped queue in front of the two port senders delaying F8/FA/FC/FB by L [I].
  More stock-path risk (several tasks call the senders), and MIDI notes out would need the same delay. Only if the
  DN2 must be master.
- **What moves** [I]: incoming clock and the sequencer are not delayed (only the DAC is); MIDI notes out to other
  synths sound L early unless their audio comes back through the DN2's input (then it is delayed with main and
  aligned); the DN2's own headphone jack is delayed too; Overbridge mode (other USB mode) carries undelayed main:
  delay off or the DAW compensates; live control and the UI are unaffected.

## 5. Verdict

Feasible, ColdFire for the cue mix (all tracks reach it in mode 5), the SHARC only for the optional main delay (cheap
in time and memory, blocked by 201 B of upload room). Keep L = 0 bit-identical. Sync: slave the DN2 to jank and use
jank's existing clock offset. The S3 cannot host the DN2's audio (high speed only); S31/P4.

**Cheapest first experiment** (settles the host and the real latency at once, no DN2 change): an ESP32-P4 dev board
with an on-board codec (Waveshare/GUITION class; codec presence [O]) running a minimal UAC2 HS host pass-through;
the DN2 plays a rimshot; record DN2 MAIN OUT and the board's headphone out on two channels of one recorder; read
the offset and its spread over 10 minutes. Gives L, whether ESP-IDF HS iso IN works with the DN2, and the drift
servo's stability. Free pre-check: `ioreg` of the DN2 through a USB 1.1 hub on the Mac confirms "no audio at full
speed" ([I] above).
