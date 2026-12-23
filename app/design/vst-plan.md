# DN2 plugin (VST3 / AU) — plan for review

## What it does
- Brings the DN2 into the DAW as a plugin: its audio as up to 16 stereo outputs, with the DN2 following the host's tempo and transport.
- **Routing matrix:** each DN2 source can be assigned to one of the 16 outputs. The sources are T1..T16, IN, DELAY, REVERB, CHORUS and MAIN. Several sources can share an output, which sums them.
- **Clock:** the host's tempo and play position drive the DN2. Not MIDI clock: the DN2's own host-sync messages, which travel inside the USB audio blocks and are exact to the frame (`vst-sync.md`).
- **Editor:** the app's own window, the same egui code, opens as the plugin's editor.

## Architecture
- **A small background process, dn2d, owns the DN2:** the app's direct-USB engine without a window.
  - It is needed because only one program can claim the DN2's USB interfaces.
  - The app and every plugin instance connect to it, so the app and the plugin can run at the same time.
- **Audio goes from dn2d to the plugin through shared memory:** one lock-free ring per channel.
  - The plugin resamples to the host's rate and steers out the drift, as the app's monitor already does.
- **The plugin reports its latency to the host** (the USB delivery plus the ring), so Live's delay compensation lines the DN2 up with the other tracks.
- **Clock timing:** the plugin reports 36 ms more latency, so the DN2 is told of every start, stop and tempo change in time; dn2d takes the USB round trip off, so the DN2's audio lands on the host's grid.
- **Framework:** nice-plug (since 2026-12-18; nih-plug's maintained successor, no patched vst3-sys) builds VST3 and CLAP. clap-wrapper adds AU for Logic. nih-plug's VST3 support uses GPL-3 bindings, so the plugin binary would be GPL-3.

## Stages
1. dn2d, plus the app moved onto it. Check: the app works as today, through dn2d.
2. A plugin skeleton: 16 stereo outputs, the routing matrix, latency reporting. Check: DN2 audio in Live, sample-aligned with a click track.
3. Clock: host transport drives the DN2. Check: a recorded DN2 hi-hat against Live's grid, measured offset under 1 ms and no drift over 10 minutes.
4. The editor window inside the plugin, and saving with the Live set: the routing and which DN2 it uses.
5. AU build and a test in Logic; Bitwig and Reaper through CLAP or VST3.

## Decided by the User (2026-12-17)
- Formats: VST3 + AU.
- One plugin instance with every output: 21 stereo buses (T1..T16, IN, DELAY, REVERB, CHORUS, MAIN).
  - 16 is Live's limit, not the plugin's. The routing matrix lets the user fold the buses into fewer outputs for hosts like Live.
- Sync: ultra tight with the host.
  - The plugin's clock drives the DN2, with start and stop. There is no song position in the DN2's messages: a pattern always starts from its beginning, on a bar line.
  - Delay compensation: the plugin reports its latency to the host, and its clock is sent early by the measured DN2 delay.
  - Stage 3's measure is a recorded DN2 hit against the host grid: offset and jitter under 1 ms, no drift.
- Audio from the DAW into the DN2: maybe later, not in the first version.
