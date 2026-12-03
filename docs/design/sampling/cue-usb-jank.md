# CUE on the jank's headphones over USB: study (2026-11-28)

The User's idea: jank (ESP32-S3, already the USB host of a Launchpad X and the Digitone II) gets a headphone output
and a MAIN/CUE knob; tracks cued on the DN2 are heard there before they go to the main out. Study only: nothing built,
nothing run, no hardware touched. Tags: [D] read in code/docs, [I] inferred, [O] open.

## 1. DN2 side

- **USB modes.** USB CONFIG has OVERBRIDGE, USB MIDI, USB AUDIO/MIDI (`docs/guides/tools/remote-ui.md`) [D]. In USB
  AUDIO/MIDI the DN2 is a class-compliant audio device; `USB OUT` = `MAIN`, **or one or two tracks as `L:Tn R:Tm`**,
  `EXT`, `OFF`, with `PRE/POST FADER` (ideas-backlog "Cueing") [D].
- **One pair, not two.** `USB OUT` is one choice: MAIN *or* the track pair. So stock cannot send main AND a cue pair at
  once in class-compliant mode [D for the menu; I that the stream is 2 channels]. The descriptor's channel count, rate,
  bit depth and its full-speed alternate settings are **not recorded anywhere in this repo** [O]. Elektron's manuals say
  2 out / 2 in, 48 kHz [I, not read here]. `L:Tn R:Tm` puts one track on each side: whether a track is summed to mono or
  only its L/R side is taken is [O].
- **Overbridge** is Elektron's own (vendor) protocol and needs high speed for its channel count (cue-study §(1): ULPI PHY,
  "high speed, which Overbridge's channel count needs") [D]. An ESP32-S3 host is full speed only [I, S3 data sheet] and
  has no Overbridge driver: **Overbridge is out; class-compliant is the only route** [I].
- **The cue action, ColdFire only** (= cue-study W2, never started) [D]: see "Cue select and the mute" below.
- **Getting main + cue to the jank in one stream** (needed for the knob, see §3 for why one stream matters). Three
  ColdFire-only shapes, cheapest first [I: all assume the ColdFire builds the USB IN packets from the TDM receive window it
  already DMAs (`0x4E6DF100`, cue-study §(3)); not traced]:
  - **(a) The DN2 mixes.** A new `USB OUT` choice `CUE MIX`: stereo = main x (1-k) + cue x k; k comes from the jank's knob
    over live control (one new SysEx command). jank just plays the pair. ~100 multiply-adds a ms on the ColdFire [I].
    Descriptor unchanged. Cost: the knob has one live-control round trip (~1-2 ms) [I].
  - **(b) Split mono:** L = main (mono), R = cue (mono); jank mixes. Simplest code, loses stereo.
  - **(c) 4 channels:** change the class-compliant descriptor to 4 out (main L/R + cue L/R). Most work and touches USB
    enumeration on every host (computers too) [I]; only if (a) is refused.

## Cue select and the mute (the User's flow, 2026-11-28)

Select track(s) to cue -> they leave the main mix (main out jack, DN2 headphones, USB main) and are heard only on the cue
pair at jank; un-cue puts them back. The select needs a DN2 key combination and/or a Launchpad pad layer: left for later.

- **Telling the DN2.** jank already drives the DN2 by our live-control SysEx over USB MIDI (`docs/design/live-control/
  live-control.md`; jank `core/jank_dn2live.[ch]`, `docs/launchpad.md`): PLAY 53, TRACK 49, and stage 6's SCALE / MIXER /
  MUTE SET (55-57) [D]. A **CUE SET** command shaped like MUTE SET 57 (`u16 mask, bit t = track t+1`, checked in the MIDI
  task, queued, applied at the UI task's next pass through stock's own setter, echoed back) fits that pattern [I]. The
  DN2 key path calls the same setter, so both stay in step; the cue mask is read back like the mute mask (MIXER 45) [I].
- **The mute = the per-track `AUDIO ROUTING TO MAIN` bit, not MUTE.** TO MAIN off takes the track off main out, the DN2's
  headphones and USB/Overbridge main (cue-study W2) [D]. Stock MUTE (57, [FUNC]+[TRIG]) silences the track's trigs, so a
  muted track would be silent on the cue too [I: stock mute is the sequencer's]. Where TO MAIN is stored and which setter
  applies it live is [O] (cue-study "Next step").
- **The send FX leak.** `AUDIO ROUTING TO FX` is a separate bit [D]: a cued track with TO MAIN off still feeds the send FX,
  whose returns go to main, so its reverb/delay would still be heard in the room [I]. CUE must clear TO FX too (and restore
  both bits on un-cue), or the User accepts the wet leak. Pre-fader cue = the dry track [I].
- **Does the track still reach the USB pair with TO MAIN off?** Its own stream must not be cut with the main bit [O]; the
  same question as W1's runner step: one SHARC-runner run answers it before any build.
- **How many cued tracks fit.**
  - Stock `USB OUT L:Tn R:Tm`: **two tracks, one per side** [D]; jank can fold them to mono or keep L/R. No main on USB then.
  - **A cue SUM of any number of tracks, ColdFire-only**, works only if each cued track's own stream reaches the ColdFire in
    USB audio mode. In Overbridge mode it does: TDM slots 0..13 carry main, tracks 1..16, FX returns and input to the
    ColdFire (`docs/design/system/overbridge.md`) [D]; whether USB AUDIO mode still sends every track, or only the chosen
    pair, is [O]. If all come: the ColdFire sums the cued tracks (+ main, shape (a)) into the USB pair, ~48 frames x N adds a
    ms [I]. If only the pair comes: a sum needs the SHARC (cue-study's W1 cue sum, ~70 instructions per cued track per
    block), a DSP change under the `stockout` rule (its differing words declared) [D for the rule].
- **Clicks.** Turning TO MAIN off mid-note is a step in the main bus: a click unless the SHARC ramps routing changes [O].
  Stock changes it live from the AUDIO ROUTING menu, so the User can hear it with no change: a held pad, toggle the track's
  TO MAIN key, listen on main out. If it clicks: a short ramp in the SHARC (DSP change), or apply the switch only while the
  track is silent (delays the cue) [I]. The cue side switching on at the same moment is on headphones only (harmless).
  The UI-pass delay of a live-control write (CUE SET applied at the next pass) is [O], likely a few ms to tens of ms.

## 2. jank side

- **jank already hosts USB audio** [D]: `firmware/main/usb_uac_host.c` + `core/jank_uacdesc.c` stream the first UAC 1.0/2.0
  device (44.1/48 kHz, 16/24 bit, up to 8 channels, isochronous IN, packets up to `JU_MPS_MAX` 600 B, 2 ms per transfer)
  into the beat tracker, through a hub too (`docs/usb.md` "Host mode"). Isochronous IN on the S3 host in ESP-IDF works for it
  [D, in use; on which devices it was measured is not noted here].
- **But it skips the Digitone on purpose** [D, `usb_uac_host.c` add_device, `docs/launchpad.md` ~l.455]: the S3 controller
  has **8 host channels** (`OTG_NUM_HOST_CHAN 8`); hub (interrupt) + Launchpad (control, OUT, IN) + Digitone (control, OUT,
  IN) = 8. The DN2's audio IN needs a 9th. **This is the real blocker**, not bandwidth.
  Ways out [I, none tried]:
  - Live control to the DN2 over **DIN MIDI** (jank has a UART MIDI out, `docs/midi.md`) instead of USB MIDI: frees the DN2's
    OUT + IN pipes (-2), audio takes 1 -> 7 of 8. Needs a DIN MIDI IN back for the note push, and DN2 live-control SysEx over
    DIN is unverified [O].
  - Close the DN2's USB MIDI OUT pipe and send to it ... no: both MIDI pipes are used (PLAY out, note push in) [D].
  - A chip with more host channels: ESP32-P4 (high-speed OTG; channel count [O]) would also lift the full-speed limit.
- **Full speed.** The DN2 enumerates at full speed behind jank's hub (measured 2026-11-24: bulk `mps:512` on a full-speed link,
  clamped to 64 by `core/jank_fsclamp.h`) [D]. Bandwidth: 2 ch x 24 bit x 48 kHz = 288 B/ms (2.3 Mbit/s); 4 ch = 576 B/ms; both
  fit full-speed isochronous (1023 B/frame) and `JU_MPS_MAX` 600 [I, arithmetic]. **Whether the DN2 offers any audio alternate
  setting at full speed, and its packet size, is the biggest unknown** [O]: its bulk descriptors are already wrong for full speed.
- **Audio out: new hardware.** No jank board has a DAC or headphone amp (none in `hardware/` READMEs, `docs/boards.md`) [D,
  grep]; the S3 has no DAC [I]. Add an I2S codec with a headphone driver (e.g. ES8388 / WM8960, or PCM5102A + a headphone amp)
  [I]. The knob: a pot on a free ADC pin, read ~100 Hz, smoothed [I].
- **Clocks.** The DN2's USB stream and jank's I2S clock are independent: rate-match by a small resample (jank already has a
  cubic resampler, `jp_cr`, `core/jank_pcm.h`) driven by the ring's fill level, or drop/insert with a crossfade [I]. Whether the
  DN2's endpoint is synchronous/adaptive/asynchronous (feedback) is [O].
- **CPU/RAM**: 48 frames a ms through a ring and I2S DMA is small next to what jank runs [I, not measured]. Host mode loses the
  network adapter / drive / control line (`docs/usb.md`) [D]; Wi-Fi `diag` stays.

## 3. Latency

Rough budget, DN2 sound to headphone (all [I], none measured):

| stage | estimate |
|---|---|
| DN2 DSP block + USB IN buffering | 1-3 ms [O] |
| USB transfers in flight on jank (2 ms each, 2-3 queued) | 2-6 ms |
| jank ring / rate-match margin | 3-5 ms |
| I2S DMA (2 x 128 frames at 48 kHz) + codec | ~5 ms |
| **total** | **~10-20 ms** |

What can and cannot be compensated:
- **Main to the room cannot be delayed**: it leaves the DN2's analog out; jank never sees it [D, brief]. The headphones are
  ~10-20 ms behind the room, about the delay of standing 3-7 m from the speakers [I]. Every DJ setup has some of this.
- **Main vs cue inside the headphones**: if both come in the **same USB stream** (§1 a/b/c) they are sample-aligned at the
  source, the DN2 runs one sequencer, so nothing to compensate [I]. This is why one stream beats "cue over USB + main from the
  DN2's analog out into a jank ADC": that mix would be ~10-15 ms apart and jank would have to delay its analog main by the
  measured USB latency (possible, it is jank's own mix; it needs the latency measured once per setup) [I].
- **"Account for it later"**: only the jank-internal offset can be measured and delayed (a click on both paths, cross-correlate);
  the room offset stays.

## 4. Verdict

**Feasible in principle, not with today's jank as is.** Blockers in order:
1. **Host pipes**: 8 channels are all used by hub + Launchpad + DN2 MIDI; the DN2's audio needs one more [D]. Needs live
   control over DIN MIDI, or no Launchpad at the same time, or another chip.
2. **Does the DN2 stream audio at full speed at all** (an alternate setting that fits 1023 B / frame) [O]. If not, an S3 cannot
   do it, whatever else changes.
3. **New board**: I2S codec + headphone amp + pot [D: none today].
4. **DN2 firmware**: CUE SET (TO MAIN + TO FX off, a mask) and a main+cue stream (§1 a, recommended): ColdFire only if
   USB AUDIO mode still hands the ColdFire every track [O]; else the cue sum needs the SHARC [I].
5. **Clicks** on the TO MAIN switch [O]: the User can hear it on stock today (toggle TO MAIN on a held note).

**Cheapest first experiment (settles 2, no firmware change on either side):** the User plugs the DN2 (USB AUDIO/MIDI) into a
Mac through a **full-speed-only (USB 1.1) hub**, then Claude reads its configuration descriptor (`ioreg -l` / a pyusb dump) and
records 10 s from it. Result: does an audio alternate setting exist at full speed, its channels / rate / bits / packet size /
sync type, and does it play cleanly. A DN2 that enumerates audio at full speed -> go on to the pipe question (try with the
DN2 alone on jank, the Launchpad unplugged, after lifting the Digitone skip in `usb_uac_host.c`). One that does not -> the S3
route is closed; only a high-speed host (P4) or a computer/phone (cue-study "Does W2 already cover it?") remains.

## Sources

- `docs/design/sampling/cue-study.md` (W1, W2, host follow-up), `docs/plans/ideas-backlog.md` "Cueing" (~l.3153)
- jank: `docs/usb.md` (Host mode), `docs/launchpad.md` (~l.452-470: pipes, full-speed clamp), `firmware/main/usb_uac_host.c`,
  `core/jank_uacdesc.h` (`JU_MPS_MAX`), `firmware/main/usb_hostlib.c` (8 channels), `core/jank_pcm.h` (`jp_cr`)

## Follow-up (the User, 2026-11-28): "drop the network USB in this mode"

jank docs/usb.md [D]: the network adapter (CDC-NCM) is a DEVICE-mode function; HOST mode already has no network adapter,
drive or USB control line. It takes none of the 8 host channels, so dropping it frees nothing for the DN2 audio. The
host channels go to the hub, the Launchpad and the DN2 MIDI (usb_hostlib.c) [D].

## ESP32-P4 vs S3 (2026-11-28, read in jank-scratch/esp-idf)

- P4 has TWO USB OTG controllers (soc_caps SOC_USB_OTG_PERIPH_NUM 2) [D]: a USB 2.0 HIGH-SPEED one with an internal
  UTMI+ PHY and 16 host channels (usb_dwc_cfg.h OTG20_NUM_HOST_CHAN 16), plus a full-speed one with 8 (OTG11) [D].
  So both S3 limits go: 16 channels on the HS port alone, and high speed for the DN2 audio [D for the chip].
- P4 has NO radio: its soc_caps has no SOC_WIFI_SUPPORTED / SOC_BT_SUPPORTED [D]. jank uses Wi-Fi (firmware/main/radio.c)
  [D]; a P4 jank needs a companion radio chip (Espressif pairs it with an ESP32-C6 over SDIO, esp_hosted) [I].
- Open [O]: whether the DN2 at high speed offers class-compliant audio beside Overbridge (likely, same as on a Mac);
  ESP-IDF host support for high-speed isochronous IN; the cost of porting jank (board, pins, radio split).

## The User, 2026-11-28: "I dont need more than 2 audio channels"

So one stereo pair from the DN2: the DN2 makes the MAIN/CUE mix itself (option a), jank sends the knob value and plays the
pair. 2 ch x 24 bit x 48 kHz = 288 B/ms fits full speed [I, arithmetic]. The number of audio channels does not change
the S3 host-pipe count: the stream still needs one more isochronous IN pipe (the 9th) [D, usb_hostlib.c].

## The User, 2026-11-29: chip choice

Wi-Fi is needed (Ableton Link); no Linux. So: ESP32-P4 with an ESP32-C6 for the radio (boards: GUITION JC-ESP32P4-M3-DEV,
Waveshare ESP32-P4-WIFI6). Open: Link over the C6 radio (esp_hosted) and its jitter; the DN2 offering class-compliant
audio at high speed; ESP-IDF host isochronous IN at high speed; the board s USB ports.

## ESP32-S31 (2026-11-29, read in upstream esp-idf master)

soc_caps: SOC_WIFI_SUPPORTED 1, SOC_USB_OTG_PERIPH_NUM 1, SOC_USB_UTMI_PHY_NUM 1 [D]: ONE USB OTG, high speed with a
built-in UTMI PHY, and Wi-Fi 6 on the same chip. Host channels: the register struct has 16 slots ("depends on
OTG_NUM_HOST_CHAN"); the configured number not found [O]. One port only (no host + computer at once). Board:
Wireless-Tag WT9932S31-TINY (needs ESP-IDF 6.1, preview). The likely best fit: S3-sized, HS host, Wi-Fi for Link.

## Full-speed check (2026-11-29, read only)

- Live (Overbridge mode): DEVICE_QUALIFIER request STALLs; OTHER_SPEED_CONFIGURATION times out [D]. The DN2 declares no other-speed operation.
- Stock 1.12 descriptor table, section 3 0x402fbdbc..0x402fc130 (worktrees/cue-usb-study/usbdesc_static.py) [D]: 4 device descriptors; no device qualifier anywhere in section 3. USB AUDIO/MIDI (pid 0b34, 0x402fbfb1): UAC2, one config, AS 2 ch x 32 bit, iso OUT 0x03 and IN 0x83 maxpacket 56, interval 1 (sized for 125 us microframes: 6 frames x 8 B + 1 spare), feedback 0x82.
- At full speed the same descriptor would mean 56 B per 1 ms frame = 7 sample frames per ms instead of 48: no usable audio at full speed [I from the sizes]. So the S3 cannot take the DN2 cue stream with stock USB code. Options: a DN2 patch adding a full-speed variant (maxpacket >= 392, the packet fill at 48 frames per ms) [O: size, where the fill picks its count], or the S31/P4 (high speed).

## Correction (2026-11-29, fs-patch.md)

The section file starts at 0x40000400: usbdesc_static.py addresses are 0x400 too low (table at 0x402fc1bc..0x402fc530). pid 0b34 is OVERBRIDGE; class-compliant AUDIO/MIDI is pid 1034, its UAC2 config at 0x402fc3c3 (the 56-byte iso endpoints above belong to it). The full-speed conclusion stands: USB mode table 0x40287af0 gives AUDIO/MIDI (mode 5) and Overbridge (mode 6) high speed only; MIDI-only and the service port have full-speed twins. Patch study: fs-patch.md.

## Decision (the User, 2026-11-29)

Wait for a dual-port ESP32-S31 board (high-speed USB OTG on a real socket + a flashing port, e.g. Wireless-Tag WT9932S31-TINY: J1 USB1 High-Speed OTG, J2 USB Serial/JTAG). Box = the User's USB-PD hub + S31 + I2S headphone DAC (3 lines), cue selection and MAIN/CUE + volume on the DN2, main-out delay on the DN2, jank offset for clock. The DN2 full-speed USB patch (fs-patch.md) is parked for later. Before buying: the S31's enabled host channel count.
