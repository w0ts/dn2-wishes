# Option C: class-compliant multichannel USB audio from the DN2 (static reading, 2026-12-17)

Question: can dn2-wishes make the DN2 offer UAC2 (asynchronous, DN2 clock master) carrying what Overbridge carries
(42 channels DN2 -> host, 8 host -> DN2, 48 kHz), so a future app needs no Overbridge Engine?
Marks: **[M]** measured (by a dn2-wishes doc/session; this note ran nothing on the unit), **[R]** read from code, docs or
descriptor bytes, **[I]** inferred, **[O]** open. Paths are under `~/GitHub/dn2-wishes` unless noted. Read-only study:
no DN2, MIDI port or Overbridge Engine touched; scratch (`scratch/optc-agent/`) removed at the end.

## Verdict: FEASIBLE WITH LIMITS (not proven on hardware)

- The descriptors, endpoints and USB budget are not the obstacle. Everything needed already exists in stock's USB mode 5
  (UAC2, iso, asynchronous, explicit feedback) and Wishes already patches its descriptors and packet sizes (2 channels
  at full speed, 4 channels at high speed).
- Real limits: (a) 42 x 32-bit does not fit one 1,024-byte microframe at 7 frames (needs high-bandwidth iso, Mult 2,
  never tried on this controller) while 42 x 24-bit does; (b) ColdFire CPU, about +9..11 % like Overbridge's streaming,
  on a Wishes build that is already 80..85 % busy; (c) SRAM for the rings; (d) nothing was run: no 42-channel iso
  stream has ever left this DN2 other than Overbridge's interrupt stream.
- Correction of the brief: Overbridge is NOT 42 x 32-bit. It is 140 bytes a frame (see 1), 6.72 MB/s = 53.8 Mbit/s,
  and its packet is 1,012 bytes: it already fits one transaction.

## 1. What Overbridge puts on the wire (mode 6) [R]

- Config of mode 6 (table entry `0x40287af0 + 40 x 6`, config `0x402fc2aa`, 0x107 bytes, device `0x402fc3b1`, PID `0x0b34`):
  all vendor class (ff/00/00), no UAC. Audio: interface 1 (IN) EP `0x83` and interface 2 (OUT) EP `0x03`, alt 3 = the
  full set. **EP 0x83 type interrupt, wMaxPacketSize 0x03f4 = 1,012, bInterval 1; EP 0x03 interrupt, 256.** Alts 1 and 2 are
  smaller (IN 32 and 88 bytes, OUT 32 and 88). Control: EP 0x02 bulk 512 / EP 0x82 interrupt 64; MIDI bulk 512 [R, bytes
  parsed from `scratch/filter-pages/locks/main112.bin`]. Mode 6 sets ENDPTCTRL3 to `0x00cc00cc` (interrupt type) [R, `0x40003672`].
- 1,012 = 32 header + 7 x 140 [I, fits Overwitch's block: 4 B header, 28 B private, then frames; and `devices.json`
  "Digitone II": 42 out tracks = 14 x 4 B + 28 x 3 B = 140 B a frame, 8 in tracks x 4 B = 32 B a frame] [R].
  OUT 256 = 32 + 7 x 32.
- Rate: 48,000 frames/s = 6 frames per 125 us microframe on average, 7 at most. DN2 -> host 6.72 MB/s of audio plus a
  32-byte header per microframe (8.1 MB/s with the full 1,012 bytes every microframe). So it is High Speed (480 Mbit/s)
  by necessity, as the brief deduced [I]; stock's own comment says the same ("Overbridge needs high speed for its
  channel count", `docs/design/sampling/cue-usb-jank.md`) [R].
- The 140-byte frame is not rebuilt for USB: stock's builder `0x40003118` copies RX slots 0..13 (56 B) and one 84-byte
  record per frame, straight into the packet (`docs/research/sharc/link-research.md`) [R].

## 2. The USB controller [R unless marked]

- MCF5441x (MCF54415, ColdFire V4, 250 MHz, no FPU) internal **USB OTG, ChipIdea/EHCI-style device mode**, registers at
  `0xFC0B0000`; USBMODE written once (`0x1E` = device), PORTSC PTS = ULPI, an external ULPI PHY, high speed
  (`docs/design/sampling/cue-study.md` section (1); `docs/research/hardware/hardware.md`). Queue heads (dQH) at
  `0x80000000`, dTDs at `0x80000200` (32 shared) + 8 real-time at `0x8000db40`, all in on-chip SRAM
  (`docs/research/coldfire/usb-stall.md`).
- **Endpoints: 4 (EP0 + EP1..EP3, each IN and OUT).** The only endpoint control registers stock touches are ENDPTCTRL0..3
  at `+0x1c0..+0x1cc` (`usb-stall.md`, `cue-study.md`) [R]; that the silicon has no more is [I] (reference manual not read
  here; the repo cites MCF54418RM).
- Types in use: stock already runs **isochronous** on EP3 IN/OUT (mode 5), bulk and interrupt. So iso is supported [R].
  Stock's dQH caps for the iso endpoints are `0x40380000` = Mult 1, max packet 56; the feedback endpoint EP2 IN `0x40040000`
  (mps 4) [R, `usb-fs-audio.md` sites O1, B2].
- **High-bandwidth iso (Mult 2/3): never used in stock or in Wishes** [R]. The dQH has a Mult field (bits 31:30) and the dTD
  a MultO field, standard for this controller family, but whether this silicon honours them is [O]; Wishes left it open
  even for full speed (`usb-fs-audio.md` section 12, "Mult 1 kept: [O]").
- Max packet / FIFO: the controller DMAs straight from SRAM through dTDs, no per-endpoint FIFO to size [I]; the largest
  packet used today is 1,012 (mode 6, interrupt). 1,024 is the HS single-transaction limit [I].
- RAM for the rings: mode 5 leaves `0x80009700..0x8000cb40` (13,376 B) unused and mode 6 keeps 16 x 1,012 B at
  `0x80008c00..0x8000cb40` (free when the mode is not 6); a ring of 8 x 1,176 B = 9.4 KB fits [R for the map, I for the fit].
  Wishes' SRAM pool is tight (`docs/design/system/sram-pool.md`) [R].

## 3. How stock sets up the modes [R]

| mode | config | audio endpoints | channels |
|---|---|---|---|
| 5 USB AUDIO/MIDI | `0x402fc3c3`, 0x148 B, UAC2 (IAD, class EF/02/01, clock source, 2 terminals, feature unit), setup `0x400040a6`, HS flag 1 | EP3 OUT iso async, mps 56, bInterval 1; EP2 IN iso feedback (4 B); EP3 IN iso async (implicit), mps 56 | **2 out + 2 in, 32-bit, 48 kHz fixed** (56 B = 7 frames x 8 B) |
| 6 Overbridge | `0x402fc2aa`, setup `0x40003608` | see 1 | 42 / 8 |
| 1,2 MIDI | `0x402fc233` / `0x402fc1ce` | none | |

- Table entry fields: setup, teardown, device, config, length, 0, 0, strings, 9, HS flag (`usb-fs-audio.md` section 3).
  Config bytes are in the loaded image (RAM): Wishes already rewrites 3 bytes of it at run time for the 4-channel case
  and swaps the entry pointer by speed, without touching flash (`docs/design/sampling/cue-usb.md` section 12) [R].
- The 2 audio channels of mode 5 are chosen from the 42: the channel getter `0x400253d0(ch, frame)` reads RX slot `ch` for
  ch <= 13 and the SPI record for ch >= 14, two channels per setting (`link-research.md`) [R]. So the DSP-to-ColdFire data
  of all 42 channels is present in mode 5 as well, only not packed.
- Asynchronous clocking is there: mode 5 meters the DN2's rate against the host's SOF (FRINDEX, 8 per ms at HS) and posts a
  16.16 explicit-feedback word for the OUT stream; the IN stream is async with implicit feedback [R, `usb-fs-audio.md`
  sections 3, 5; the feedback value at full speed measured as FRINDEX 8 per ms [M, study section 5]].
- Existing precedent: **USB CUE gives a high-speed host 4 channels (IN packets of 112 B = 7 x 16 B) by editing three
  descriptor bytes and the packet code** (`cue-usb.md` section 12). Emulator-proved (`scripts/emu_usb_cue4.py`, gate step
  `usbcue4`) [M, emulator]; the on-DN2 result is not stated in what I read [O].

## 4. Where the 42 channels come from [R]

- SHARC (ADSP-21569) renders; to the ColdFire it sends **TDM RX slots 0..13** (main L/R, tracks 1-6 L/R) over SSI and the
  **28 "record" channels** (tracks 7-16, 3 FX returns, input) packed 24-bit in the SPI reply: 32 records x 84 B per 32-frame
  block, ~4 MB/s on SPI (`link-research.md`, channel map section). Audio interrupt `0x40025e36` every 32 frames
  (0.667 ms).
- Mode 6 path: `0x40003118` builds the packets (56 B slots + 84 B record per frame), `0x40004734` is the USB writer.
  Host to DN2: `0x40003376` writes the USB frames into **TX slots 0..7** (8 channels) [R]; the 8 inputs are Main, Delay,
  Reverb, Chorus stereo returns [R, `devices.json`].
- Cost [R, `docs/design/system/overbridge.md`, measured with `dn2test profile`]: ColdFire 97 % busy streaming vs 80 %
  idle in Wishes; the streaming pieces sum to ~8.8 % after the `obfast` work (RX reads 3.0, records copy 1.1, loop 0.8,
  bookkeeping 1.2, USB dTD add 1.7, input +1.0). Wishes baseline 79..85 % (`docs/research/coldfire/cpu-look-2026-11-28.md`),
  stock ~50 % [I, estimate].

## 5. Sizing the UAC2 option [I from the numbers above]

| format | bytes/frame | 6 frames | 7 frames | one transaction (<= 1,024)? |
|---|---|---|---|---|
| 42 ch x 32-bit | 168 | 1,008 | 1,176 | 6 yes, 7 NO (needs Mult 2) |
| 42 ch x 24-bit (3-byte slots) | 126 | 756 | 882 | yes, wMaxPacketSize ~890 |
| 40 ch x 32-bit (drop 2 returns) | 160 | 960 | 1,120 | 7 no |
| Overbridge today (14 x 32 + 28 x 24) | 140 | 840 (+32) | 980 (+32 = 1,012) | yes |

- UAC2 needs one subslot size per format, so no mixed 32/24 like Overbridge. 24-bit loses the low byte of the 14
  TDM channels, which Overbridge delivers as 32-bit; whether those low bytes carry real signal is [O] (the records are 24-bit by
  construction; TDM slots are 32-bit words from a float-to-fixed step).
- Max packet must cover the async drift: async IN sends 6 frames most microframes and 7 now and then, so the descriptor
  must say the 7-frame size. 24-bit solves it inside one transaction; 32-bit needs high-bandwidth.
- OUT 8 ch x 32-bit: 6 frames 192 B, 7 frames 224 B, fits stock's 256-byte class of packet; explicit feedback exists [R].
- Endpoints: EP3 IN (audio), EP3 OUT (audio), EP2 IN (feedback), EP1 (MIDI bulk): the same four mode 5 uses. No new endpoint
  needed. Config grows (42-channel cluster, channel-name strings optional): a few hundred bytes more [I].
- HS bus use: ~0.9 KB + 0.25 KB per microframe of ~6 KB periodic budget (80 % of 7.5 KB) [I]: fine.
- Timing/jitter: DN2 clock master, async IN needs no feedback; OUT keeps stock's meter and feedback [R]. Stock's meter
  refresh is every 1,024 packets (128 ms at HS) [R]. What Overbridge's 16-bit sample counter and 28 private header bytes
  carry (MIDI sync, latency compensation, transport?) is unknown [O]; UAC2 gives only a constant, unmeasured latency,
  and no audio/MIDI timestamp link beyond the host OS's (CoreAudio/CoreMIDI) own [I].

## 6. Risks

1. **CPU [I]**: a 42-channel UAC2 builder is Overbridge's builder with different framing (headerless, 6/7 frames per
   microframe from 32-frame blocks), so about +9..11 % ColdFire; plus 8000 IN + 8000 OUT + feedback dTDs a second
   (stock's mode 5 does the same at 2 ch). With Wishes at 85 % this is tight; on stock (~50 %) comfortable.
2. **High-bandwidth iso (32-bit option) [O]**: untried on this controller; the 24-bit option avoids it.
3. **SRAM [I]**: rings of ~9 KB in a pool Wishes already squeezes; mode 6's own 16 KB is reusable only when mode 6 is off.
4. **Hosts [O]**: 42 channels in one UAC2 stream: Linux/macOS expected fine, Windows' in-box UAC2 driver and per-OS
   channel limits not checked; a future app via CoreAudio should work [I].
5. **Brick risk [R]**: the change is hooks into stock's USB bottom half and the mode-5 packet code plus a descriptor in RAM,
   as Wishes did for `usbfs` and `usbcue4`; no flash descriptor or Overbridge code is touched (`scripts/gate_overbridge.py`
   proves Overbridge's instructions are bit-identical; steps `usbfs`, `usbcue4`, `linkfast`, `overbridge`). Brick-risk
   steps apply as for any ColdFire patch (CLAUDE.md rule 2); a Multitone guest only needs the quick checks. A wrong
   iso config can hang enumeration or the USB interrupt (stock's parser already waits inside the interrupt,
   `usb-stall.md`) [R], so it needs a hardware pass with the STOP-at-power-on recovery in reach.
6. **Stock-only unknowns**: whether the controller sends a 1,012..1,176-byte iso packet every microframe without
   starving the SSI/eDMA bus (Overbridge does it with interrupt packets, so likely, [I]).

## 7. What stays unknown (needs a measurement or the unit)

- Mult 2 iso on this silicon; the real endpoint count (reference manual); whether the on-DN2 4-channel `usbcue4` test passed.
- The meaning of Overbridge's 28 private header bytes and counter; MIDI/audio alignment there.
- Real low-byte content of the 14 TDM channels (24 vs 32 bits).
- CPU with the new builder under 16 notes; host-OS acceptance of 42 channels.

## 8. Cheapest next steps (no firmware needed first)

1. Read the MCF54418 reference manual chapter for the endpoint count and dQH Mult.
2. Query how Overbridge packs the private 28 bytes (Overwitch capture of mode 6, `design/capture-howto.md`).
3. If go: stage the 24-bit 42 x 8 variant on top of `usbcue4`'s code path (4 channels already works the same way); first
   target 8 channels, then 16, then 42, measuring CPU each time.

Sources: `docs/design/system/usb-fs-audio.md`, `docs/design/sampling/cue-usb.md` (section 12), `cue-study.md`, `cue-usb-jank.md`,
`docs/research/coldfire/usb-stall.md`, `docs/research/sharc/link-research.md`, `docs/design/system/overbridge.md`,
`scratch/filter-pages/locks/main112.bin` (descriptor parse), `~/GitHub/dn2-app/scratch/overwitch/{src/engine.h,src/engine.c,res/devices.json}`.
