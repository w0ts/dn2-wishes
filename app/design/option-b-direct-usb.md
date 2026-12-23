# Option B: our app speaks Overbridge over USB to the DN2 (study, 2026-12-17)

The User's end goal (DESIGN.md): no Elektron software, no firmware change. Read-only study: nothing on the Mac was
changed, the DN2's USB device was never opened, no MIDI or Engine port was touched. **[M]** measured here (ioreg,
systemextensionsctl, plist), **[R]** read from code / descriptor bytes / disassembly, **[I]** inferred, **[O]** open.
Firmware addresses are stock OS 1.12 (`dn2-wishes/scratch/filter-pages/locks/main112.dis`, image base 0x40000400).

## Verdict: B is feasible on this Mac, with one User step

- Everything B needs is on the wire and mostly known: audio (Overwitch's OB2 path) and the parameter channel (the
  Engine's 46010 bodies are the USB messages of interface 3, byte for byte, below).
- **Blocker on this Mac today: Elektron's DriverKit extension owns interfaces 1, 2 and 3 exclusively** [M]. Quitting
  the Engine is not expected to free them (the owner is the dext service, not the Engine) [I, settle with E0]. B needs
  the dext **disabled** (System Settings > General > Login Items & Extensions > Driver Extensions, toggle off, then
  replug the DN2) or uninstalled. Disabling is a state macOS supports for driver extensions (Razer's two are shown
  `[activated disabled]` here [M]) and is undone by the same toggle [I].
- The DN2's class-compliant MIDI (interface 5) stays with CoreMIDI in Overbridge mode; B never touches it [M owner, R].

## Measured on the DN2, 2026-12-17 (E1 + S2 done)

- **The switch [M]:** System Settings > General > Login Items & Extensions > Driver Extensions lists Elektron's
  driver under its host app **"Overbridge Engine"**. Off + replug of the DN2's own cable: `systemextensionsctl`
  shows `[activated disabled]`, interfaces 1-3 have no owner, interface 5 (MIDI) stays with MIDIServer. No reboot.
  (A first try switched something else off: the driver stayed `enabled` and a claim got "could not be opened for
  exclusive access". A replug alone does not free the interfaces.)
- **E1 echo [M]** (`obusb-echo`, nusb 0.1.14, unsigned debug binary, no entitlement): claim interface 3 OK; first IN
  on EP 0x82 = 0 B (not 128); OUT `ff 01 02 03` on EP 0x02 -> IN `00 fe fd fc` 1 ms later.
- **S2 kit read [M]** (`obusb-kit`): the Engine's 36-byte `e1 .. 20 0e` request, sent bare on EP 0x02 (no hello,
  no heartbeat first), is answered 17-25 ms later on EP 0x82 by ONE transfer holding one whole `e1` message:
  `e1 02 00 00 | 00 | seq | 00 00 00 01 | 00 00 00 00 | 21 0e 00 00 80 00 | total | piece len | sum | 00 00 | LZ4`
  (838-850 B LZ4 = one piece). Differences from port 46010: **the direction byte is `00`, not `02`**, and bytes
  6-9 are `00 00 00 01` (not the request's `ff ff ff ff`). The kit decodes with our code unchanged.
- So the parameter/kit side of B needs no Engine and no hello. Not yet tried over USB: `10 05` writes, the
  `30 05` stream of knob changes (no `e0` arrived in 8 s with nobody turning knobs), audio (interfaces 1/2).

## Measured later on 2026-12-17 (Elektron's driver now OFF for good, the User)

- Kit read 17-27 ms; active-track `30 1b` and knob `30 05` messages stream over USB (118 knob messages while the
  User turned T1's LFO1 knobs, ids 0x004f..0x0057, fine low bytes); 42-ch audio plays (lost 108-192 blocks per
  10-25 s run, max gap 33 ms: being fixed).
- **First `10 05` write over USB [M]** (`--usb-probe-write 3 0x00db 5`, DN2 on Wishes 2.0 TEST ldboot 07dc5508):
  T3 FM Tone DTUN slot 30 (rec+104) 0x0000 -> 0x0500, restore 0x0000, T3's whole record then equal to the saved
  kit. Side effect on Wishes firmware: the edit made Wishes attach its record link to T3 (rec+36..84 =
  `bbaee49e51cf5ea0`, len 16) and set the LFO1-3 DEP cells 0x7ffe -> 0x4000; both reverted with the restore. In
  the same read, T8's link lane + DEP cells (outside the written track) also changed: cause not verified.
  The probe's "exactly one cell" rule must allow the Wishes link lane and the DEP cells on Wishes firmware.
- The DRUM id 0x0102 has no cell on an FM Tone track: the probe refused to write (guard worked).
- **Audio dropouts fixed [M]** (`dn2-monitor --usb-soak`): cause = too few IN transfers queued (2 in flight lost
  228 blocks / 20 s, 4 lost 0) + no real-time thread. Now 12 IN / 4 OUT in flight, Mach time-constraint threads
  (pipe + nusb event), resubmit before decode. Soaks: 120 s jitter 32 ms, 120 s jitter 10 ms (debug), 60 s release
  with the new 10 ms default: all 0 lost, 0 jumps, 0 underruns, worst gap 3.9-4.4 ms, rate 48000.0 Hz, release
  work 288 us per transfer (budget 500). Latency: in 3.5 + ring 26.4 ms + the output device (WH-1000XM4 Bluetooth
  214.8 ms by itself; a wired output is a few ms). The earlier "5.6 % extra blocks" was the report's formula.

## 1. Overwitch (github.com/dagargo/overwitch, HEAD 2412fe6, 12 Dec 2026)

**Licence [R]:** the project is GPL-3.0 (`COPYING`), but `src/engine.c` and `src/engine.h` (the USB protocol, from
Stefan Rehm's original code) carry an **MIT** header. `dll.c`, `resampler.c` and every other file are GPL-3.0;
`res/devices.json` has no header, so GPL-3.0 by the repo [I]. For our app (licence not decided):
- engine.c/engine.h: may be ported (keep the MIT notice) [R].
- dll.c / resampler.c / devices.json: learn only, re-implement; copying code would make a distributed app GPL-3.0.
  Facts (endpoints, sizes, header values, channel order) are not code; our channel table comes from the firmware
  (option-c: 14 x 4 B + 28 x 3 B). Our `obaudio` already has its own resampler and fill controller.
- It runs on Linux (JACK / PipeWire); no macOS port in the tree [R].

**How it does OB2 audio for the Digitone II** (devices.json: pid 2868 = 0x0b34, "version 2.1" = 24-bit interrupt) [R]:
- Config 1. Detach kernel drivers of interfaces 4 (audio control) and 5 (MIDI), `set_configuration(1)`, claim
  interface 1, alt 3; claim interface 2, alt 3; `clear_halt(0x83)`, `clear_halt(0x03)`; re-attach 4 and 5.
- Vendor requests (EP0, device recipient): IN `bRequest 1` = the Overbridge name (32 B, "Digitone II NAME"),
  IN `bRequest 2` (read, purpose unknown), then a 100 ms pause ("can make devices crash" otherwise); OUT `bRequest 1`
  writes a new name. **No start/stop request**: the stream runs once alt 3 is set and the host polls.
- EP 0x83 interrupt IN and EP 0x03 interrupt OUT, one libusb transfer each in flight, resubmitted from its callback,
  timeout 10 ms. A transfer = N blocks (6..24, default 24 = 168 frames = 3.5 ms; README: under 10 can hang a device).
- Block = `u16 BE header | u16 BE frame counter | 28 private bytes | 7 frames`. IN header 0x0700, frame = 42 tracks
  (14 x 4 B, 28 x 3 B, BE; of a 4-byte sample only the last 3 bytes are read) = 140 B, block 1,012 B = wMaxPacketSize.
  OUT header 0x07ff, counter += 7 a block, frame = 8 x 4 B, block 256 B. Private bytes: written zero, never read.
- So the DN2 sends 48,000 / 7 = 6,857 full packets a second, not 6 frames a microframe (correction to option-c) [I].
- Clock: the DN2 is master. A DLL (zita / Fons Adriaensen, 0.1 Hz bandwidth) timestamps each completed IN transfer
  and the host's audio cycle; libsamplerate converts both ways at the DLL's ratio [R].
- **No parameter / kit channel.** Interface 3 (EP 0x02 / 0x82) is never claimed; nothing of `e0`/`e1` exists [R].

## 2. The DN2's side (static, stock 1.12)

**Mode-6 configuration** `0x402fc2aa` (parsed from the image) [R]:

| interface | alt | class | endpoints |
|---|---|---|---|
| 0 | 0 | ff/00/00 (IAD first 0, count 4, vendor) | none |
| 1 | 0 / 1 / 2 / 3 | ff | EP 0x83 interrupt IN, mps 0 / 32 / 88 / **1012**, bInterval 1 |
| 2 | 0 / 1 / 2 / 3 | ff | EP 0x03 interrupt OUT, mps 0 / 32 / 88 / **256**, bInterval 1 |
| 3 | 0 | ff | **EP 0x02 bulk OUT 512; EP 0x82 interrupt IN 64, bInterval 1** |
| 4 | 0 | 01/01 audio control (IAD 4..5) | none |
| 5 | 0 | 01/03 MIDI streaming | EP 0x01 bulk OUT 512, EP 0x81 bulk IN 512 |

**Interface 3 is Overbridge's message channel** [R]. Mode-6 setup `0x40003608` tail-jumps to `0x40004dac`:
dQH EP2 OUT caps 512 (64 at full speed), EP2 IN caps 64, ENDPTCTRL2 = `0x00cc00c8` (IN interrupt, OUT bulk).
- **OUT (host -> DN2):** two 1,024-byte dTDs kept posted (`0x40004aaa`). The completion `0x40004c4a` copies the
  bytes and **dispatches on the first byte**: `e0` -> queue A, `e1` or `ff` -> queue B, `e2..ef` -> queue C, other ->
  dropped. One transfer = one buffer of at most 1,024 B, ended by a short packet [I: so a 512-byte write needs a ZLP].
- **The parser** `0x40132dd8` reads a **28-byte header**: [0] = channel (`e0`/`e1`), [1] = `02`, u32 at 18 (bit 31
  cleared) = total, u16 at 22 = this piece's length, data at 28; it loops, so **several messages may share one
  transfer**; total != piece length -> reassembly (`0x40132c58`).
- That header is exactly protocol.md's body: 14-byte async header (`e0 02 00 00 | dir | seq | ff ff ff ff |
  00 00 00 00`, or `e1 ... | u32 request seq | u32 offset`) + the 14-byte message / piece header (`10 05 ... 00 06 00
  06 | checksum`, or `21 TT 00 II 80 00 | u16 total | u16 piece length | ...`). Offsets 18 and 22 land on those
  fields in both [R + M cross-check]. So **the Engine's 46010 frame = `79 a3 71 36` + u32 length + the USB payload**;
  the Engine adds only TCP framing [I, strong]. Byte [1] = 02 matches Overwitch's "async header 2" for OB1 [R].
- **`ff` = echo:** queue B answers a message starting `ff` with every byte inverted (`0x401338a6`) [R]. A free,
  read-only link test.
- **IN (DN2 -> host):** `0x4000501e` sends only after the host has read a first 128-byte transfer that the DN2 posts
  on EP 0x82 at configuration (`0x40004a4e`, completion sets the "host reads" flag); messages go through a 1,024-B
  stream buffer flushed at 1,020 B (`0x4013317a`), one transfer each, a ZLP after a multiple of 64 [R]. A watchdog
  (`0x40004b74`): an IN transfer pending over 400 microframes (50 ms) -> EP2 IN flushed, the 128-B transfer re-posted,
  sends dropped until the host reads again [R]. **The host must keep a read pending on 0x82 at all times.**
- **Queue C (`e2..ef`)** is unexplored: likely the 46011 RPC channel (`OBAWG...`) [I, O].

## 3. macOS

- The dext `se.elektron.overbridge.driverkit.driver` 2.26.10 (`/Library/SystemExtensions/B258.../...dext`, also in
  `Overbridge Engine.app`) has 15 personalities on `IOUSBHostInterface`; Digitone II: idVendor 6453, idProduct
  2868, bConfigurationValue 1, **bInterfaceNumber 1** [M]. Entitlement: driverkit USB transport for VID 6453 [M].
- ioreg, DN2 attached in Overbridge mode [M]: interfaces 1, 2, 3 `UsbExclusiveOwner = se_elektron_overbridge_...`
  (its user clients: Audio, Async, UsbMessage, DeviceProperties); interface 4 -> AppleUSBAudioControlNub; interface
  5 and the device itself -> `MIDIServer`. The DN2 re-enumerated twice during the study (sessionID changed; not us).
- **While the dext owns 1-3, a user-space app cannot claim them** (exclusive open) [I]. libusb's only way past it,
  `detach_kernel_driver`, captures and re-enumerates the whole device and needs root or `com.apple.vm.device-access`
  (libusb `darwin_usb.c`) [R]: not an option (it would also take MIDI away from CoreMIDI) [I].
- **With the dext disabled:** 1-3 have no owner; a non-sandboxed, ad-hoc-signed app claims them through IOKit with
  no entitlement (`com.apple.security.device.usb` only if sandboxed; `vm.device-access` not needed) [I, settle in E1].
  The device stays open by MIDIServer, so **never call `set_configuration`** (config 1 is already active): libusb
  opens it anyway (`USBDeviceOpenSeize` -> exclusive access -> "continuing", `darwin_usb.c`) [R]. MIDI unaffected [I].
- Elektron's CoreAudio device and app stop working while the dext is off; the toggle brings them back [I].
- Only our app hears the DN2 in B; DAWs would need our own AudioServerPlugIn later (DESIGN.md).

## 4. Plan in our workspace

**New crate `crates/obusb`** (USB only, no UI): find VID 0x1935 / PID 0x0b34 (hotplug), check owners, claim 1-3,
alt 3 on 1 and 2, clear halts; `MsgPipe` (EP 0x02 writes: one transfer per message, ZLP rule; EP 0x82: 2 reads always
pending, split by the 28-byte header); `AudioPipe` (EP 0x83 / 0x03 interrupt, 8-24 blocks per transfer, 2-3 in
flight, block codec 32 + 7 x 140 / 32 + 7 x 32); vendor requests (name). Library choice [O]: `rusb` (libusb, LGPL-2.1:
link dynamically or accept LGPL relinking terms) is proven to open a device MIDIServer holds; `nusb` (MIT/Apache,
pure Rust) is cleaner if it does the same (check in E1).

**Reuse:** `obclient`'s body codec (async header, `20 TT` requests, piece reassembly, LZ4 objects, `10 05`/`30 05`,
checksums, kit decode) is transport-free; split `overbridge.rs` into TCP framing (A) and a new `UsbTransport` (B), both
implementing `Transport`. `obaudio`: add a source trait (CoreAudio device for A, USB ring for B) in front of the
existing rtrb ring, `Resampler` and `FillController` (fill-based ratio replaces Overwitch's DLL). `dn2app`: pick the
transport by who owns interface 1 (dext -> A via the Engine, free -> B).

| step | what | ends with |
|---|---|---|
| E0 | the User quits the Engine 1 min; Claude reads ioreg owners (no device open) | does quitting free 1-3? |
| S1 | `obusb probe`: descriptor + owners from IOKit, no open | runs today, prints the table above |
| E1 | dext off + replug; probe claims **interface 3 only**: read the 128-B hello, send `ff 01 02 03` | `00 fe fd fc` back |
| S2 | `UsbTransport::read_kit` (`e1 20 0e`) | `dn2app --headless` prints the kit, same as A |
| S3 | subscribe: knob turns on the DN2 -> `30 05` events (no writes) | live TRK page values |
| S4 | claim 1+2, alt 3, 1 s of IN, silence OUT | header 0x0700, counter +7, WAV of main L/R |
| S5 | USB ring -> obaudio -> default output; 2-of-42 picker | the DN2 heard, follows output switches |
| S6 | OUT: 8 inputs (tone into Main input); `10 05` writes on the User's go | DESIGN rules kept |
| S7 | auto: hotplug, release on quit, fall back to A; later the wishes SysEx mode switch | one app, both modes |

**Risks.** (1) User-space timing: a late resubmit loses packets; the DN2 keeps 16 x 1,012 B (2.3 ms, option-c) [I]:
keep 2-3 transfers in flight on a real-time thread. (2) The DN2 can hang with small transfers (Overwitch README):
never under 10 blocks at first; a hang = power cycle, no flash risk (B writes no firmware) [I]. (3) A handshake the
Engine sends that we do not (first e0/e1, the 3 s heartbeat, vendor requests): unknown [O]; E1/S2 show it. (4) CPU:
~290 transfers/s each way, 2 M samples/s to convert: small on the Mac [I]; the DN2's own load is the same as with the
Engine (+9..11 %, option-c) [R]. (5) Latency: 8 blocks = 1.2 ms a transfer + resampler fill, below the Engine's [I].

**First experiment (E0 then E1), what it needs from the User:** E0: quit Overbridge Engine for one minute (Claude only
reads ioreg). E1: toggle Elektron's driver extension off in System Settings, replug the DN2 (still in OVERBRIDGE mode),
let Claude run the interface-3 probe (~10 s; no audio, no alt-setting change, no writes but the echo), then toggle it
back on. Nothing is written to the DN2's memory or flash.

## Still unknown

What the 28 private bytes of an audio block carry; vendor request 2; whether the DN2 needs a hello or heartbeat before
answering `e1`; queue C / 46011; the 128-byte hello's content; whether the System Settings toggle frees the interfaces
without a reboot; nusb vs libusb with MIDIServer holding the device; interrupt-transfer queueing at 8 kHz on macOS.
Cheapest settler for the protocol questions: a USBPcap capture of the Engine on the Windows PC (as Overwitch did for OB3).

## Built 2026-12-17 (S2, S3, S4, S5 code; unit-tested, NOT yet run on the DN2)

- `obusb::UsbTransport` (obclient's `Transport`): claims interface 3, a reader thread keeps 3 reads of 1,024 B
  pending on EP 0x82 (each completion is resubmitted before its data is looked at), `split::Splitter` cuts transfers
  into messages (`28 + u16 BE at [22..24]`; several per transfer, one across transfers, junk skipped and counted).
  Answers are accepted with dir `00` or `02` (also through the Engine since Wishes 1.1.1, protocol.md). Writes = the
  Engine's bodies, bare, one bulk transfer each (< 512 B: no ZLP question). The shared helpers moved to
  `obclient::body` (request, dispatch, kit answer).
- `obusb::AudioPipe`: claim 1 alt 3, claim 2 alt 3, clear halt 0x83 / 0x03, vendor IN requests 1 (name) and 2, 100 ms,
  then 2 IN + 2 OUT transfers of 24 blocks in flight (OUT = silence, header 0x07ff, counter +7), one thread polls
  both. `obusb::audio`: the block codec ported from Overwitch's MIT `engine.c` (notice kept in the file). Counters:
  blocks, lost blocks / jumps from the frame counter, bad headers, short transfers, late transfers (gap > 2 periods).
- `obaudio::source::{AudioSource, CoreAudioSource, UsbSource}` in front of the ring, resampler and fill controller.
- `obusb::owners`: ioreg's `UsbExclusiveOwner` for interfaces 1-3 -> the link (B when all free, else A); dn2app's
  window, its monitor and every headless command use it and print which.

**Audio facts used (from Overwitch HEAD 2412fe6, read 2026-12-17) [R]:**
- Block (`engine.h` `struct ow_engine_usb_blk_v2`): `u16 header | u16 frames | u8 private[28] | data`, all BE.
  IN header 0x0700 (engine.h protocol notes), OUT header 0x07ff (`engine.c` `ow_engine_init_mem_v2`: `blk->header =
  htobe16 (0x07ff)`), OUT counter `+= frames_per_block` per block (`ow_engine_write_usb_output_blocks_v2`).
- 7 frames a block (`overwitch.h` `OB2_FRAMES_PER_BLOCK 7`); IN block = 32 + 7 x 140 = 1,012 B, OUT = 32 + 7 x 32 =
  256 B; Overwitch checks both against the endpoints' wMaxPacketSize at alt 3 (`usb_init_v2`).
- The DN2's entry in `res/devices.json` (pid 2868, "version 2.1"): 42 outputs (Main L/R, T1..T16 L/R, Delay, Reverb,
  Chorus, Input L/R; the first 14 are 4 bytes, the other 28 are 3 bytes) and 8 inputs of 4 bytes (Main, Delay,
  Reverb, Chorus L/R).
- Samples, version 2.1 (`ow_engine_read_usb_input_blocks_v2`): `memcpy` of `size` bytes into an int32, `>>= 8` when
  `size == 4`, `be32toh`, `/ INT32_MAX`. So a 4-byte sample = bytes 1..3 as a 24-bit BE value (byte 0 ignored); a
  3-byte sample = 24-bit BE. OUT (`..._write_usb_output_blocks_v2`): `(int32)(f * INT32_MAX) >> 8`, `htobe32`: a
  sign-extended 24-bit value in 4 bytes. Ours: `s24(last 3 bytes) / 2^23` (the same to < 2^-23).
- Transfers: one interrupt transfer per direction in flight, `blocks_per_transfer` blocks each (OW2_MIN 6, MAX 24,
  DEFAULT 24, `overwitch.h`), timeout 10 ms (`OW_DEFAULT_XFR_TIMEOUT`), resubmitted from its callback even after an
  error (`cb_xfr_audio_in_v2`). IN is submitted first, then OUT (`prepare_v2`). Overwitch **always runs OUT**; with
  no host audio it does not even rewrite the OUT blocks (all counters 0, silence) (`read_h2o_audio` returns 0). The
  IN frame counter is never read by Overwitch (debug print only). Whether IN flows with interface 2 left at alt 0:
  not known (step 4d below settles it).
- Sequence (`usb_init_v2`, then `ow_engine_load_overbridge_name`, then `prepare_v2`): detach kernel drivers of 4 and
  5, `set_configuration(1)` (both skipped here: macOS, MIDIServer), claim 1 + alt 3, claim 2 + alt 3, clear halt 0x83
  and 0x03, re-attach 4/5; vendor IN 1 (32 B name) and 2, `usleep(100000)` ("required to not send the next packet
  immediately, which can make devices crash"); then the transfers. No start/stop request.

## Next live session (option B, one batch of about 5 minutes)

Who: **the User** switches the driver extension and plugs; **Claude** runs the commands (nothing opens a window, no
firmware write, no SAVE). Before the window: `cd ~/GitHub/dn2-app && nice -n 19 cargo build -j 4` (done 2026-12-17,
debug binaries `target/debug/dn2app`, `target/debug/dn2-monitor`). Every command ends by itself (hard limits) and
releases its interfaces on exit.

**The User, before:** DN2 in OVERBRIDGE mode, a pattern playing (for the audio peak), the Mac's output where the User
listens. System Settings > General > Login Items & Extensions > Driver Extensions > "Overbridge Engine" **off**, then
replug the DN2's USB cable. **After the batch:** the switch back **on**, replug.

| # | command (from ~/GitHub/dn2-app) | time | expected (PASS) | if it fails |
|---|---|---|---|---|
| 1 | `target/debug/dn2app --usb-owners` | 1 s | interfaces 1-3 `no owner`, 5 `MIDIServer`; `PASS interfaces 1-3 free` | `FAIL ... held by se_elektron...`: the switch is still on or no replug; stop |
| 2 | `target/debug/dn2app --usb-dump-kit` | 1-2 s (limit 20) | `link: B`, `claimed interface 3`, `kit read in ~20 ms`, `PASS usb kit read: "KIT 1", 16 tracks`, the 16 tracks; `usb messages: ... 0 bytes skipped` | a timeout = the reader or the splitter; the `usb messages` line says whether bytes came |
| 3 | `target/debug/dn2app --usb-listen 15`, **the User turns T3 knob B and changes the active track** during it | 15 s (limit 35) | lines `T3 <param> id 0x0102 = ...`, `active track Tn`; `PASS usb listen: N knob change(s)` | `FAIL no knob change`: was a knob turned? `skipped` > 0 = the e0 framing over USB differs (e.g. a heartbeat of another length) |
| 4 | `target/debug/dn2-monitor --usb --seconds 10 --channels 1,2` | 10 s | `usb: interface 1 claimed ... vendor request 1 (name): "Digitone II NAME"`, per second `usb: ... lost 0, jumps 0` and `levels: in peak ...`; the DN2 heard on the Mac's output; at the end `PASS blocks received`, `PASS lost blocks 0`, ..., `PASS usb audio`; `released interfaces 1 and 2` | 0 blocks: try 4b, then 4c |
| 4b | `target/debug/dn2-monitor --usb --seconds 5 --usb-no-vendor` | 5 s | as 4 | (only if 4 got 0 blocks) are the vendor requests the trouble? |
| 4c | `target/debug/dn2-monitor --usb --seconds 5 --usb-inflight 3` | 5 s | as 4 | (only if 4 lost blocks) more transfers in flight |
| 4d | `target/debug/dn2-monitor --usb --seconds 5 --usb-no-out` | 5 s | either `PASS usb audio` (IN needs no OUT) or 0 blocks (it does) | a DN2 that stops answering: power cycle (no flash risk); run last for that reason |
| 5 | **only on the User's go (first live write over USB):** `target/debug/dn2app --usb-probe-write 3 0x0102 5` | ~5 s (limit 60) | backup saved, `T3 id 0x0102: expected rec+...`, restore, `PASS usb probe-write` | the probe's own STOP lines say what to restore (`capture/probe-backup/`) |

Total command time about 45 s (4b/4c only when needed); with the switch and replugs about 5 minutes. What the batch
settles: the `30 05` stream over USB and its direction byte (3), the audio sequence, block layout and loss on macOS
user space (4), whether vendor requests and OUT are needed (4b, 4d), the `10 05` write over USB (5).
