# The Wishes plugin ("DN2" until 2026-12-19), stage 2 (2026-12-17): crates/dn2plug

One plugin, "DN2" by w0ts, as VST3, CLAP and AUv2. It plays the DN2's 21 stereo buses (T1..T16, IN, DELAY,
REVERB, CHORUS, MAIN) from dn2d's shared ring onto 21 stereo outputs (all 42 channels) through a routing matrix. The DN2
can follow the host's tempo, start and stop (stage 3, `vst-sync.md`; measured on the DN2, on by default). Incoming notes are accepted, so hosts file it as an instrument,
and ignored.

## Build, sign, install

    crates/dn2plug/package.sh --install

- Its own Cargo workspace (`crates/dn2plug/Cargo.toml`): its test settings and release profile differ from the app's.
  `cargo xtask bundle dn2plug --release` makes `target/bundled/DN2.{vst3,clap}`.
- nice-plug 0.4.2 + nice-plug-egui 0.6.0 (2026-12-18, before: nih-plug). Their egui must be dn2ui's: 0.37, and the
  app's eframe stays at 0.37 with it.
- AU: `au/CMakeLists.txt`, free-audio/clap-wrapper (pinned commit) around the signed CLAP, which is embedded as
  `Wishes.component/Contents/PlugIns/Wishes.clap`. `sandboxSafe` is set to false (the plugin starts a helper and uses a
  socket and shared memory outside any container).
- Signing: Developer ID Application (packaging/common.sh finds it), `--options runtime --timestamp`, inside out (helper, embedded CLAP,
  bundle). No entitlements: shared memory, a Unix socket and starting a helper need none outside the App Sandbox,
  and dn2d's USB access needs none either outside the sandbox.
- Not notarized: `spctl -a -t install` says "rejected, Unnotarized Developer ID". A local build carries no quarantine
  flag, so hosts on this Mac load it. To share it (a download gets quarantined), notarize it first
  (`notarytool submit` of a zip/pkg, then `stapler staple`).

## Identity

| | |
|---|---|
| name / vendor | DN2 / w0ts |
| VST3 class id | `w0tsDN2plugVST3!` (16 bytes) |
| CLAP id | `com.github.w0ts.dn2` |
| AU | type `aumu`, subtype `Dn2p`, manufacturer `W0ts` ("w0ts: DN2") |
| bundle ids | `com.github.w0ts.dn2.vst3`, `.clap`, `com.github.w0ts.dn2.component`; helper `com.github.w0ts.dn2d` |

## Where dn2d lives

Each bundle carries a signed dn2d in `Contents/Helpers/dn2d` (Apple's place for helper tools; the AU's is inside its
embedded CLAP). The plugin finds its own bundle with `dladdr` (in a host, `current_exe()` is the host) and starts
that helper when no dn2d answers, as the app does (`dn2plug::locate`). `$DN2D_EXE` overrides it; set to a path that is
not a file, nothing is started. `$DN2D_DIR` moves dn2d's directory, as for every client. If the app's dn2d already
runs, the plugin simply connects to it (one dn2d per user, by its lock).

## Outputs and routing

- **21 stereo outputs** (2026-12-21; 16 before): all the DN2's 42 channels, as Elektron's plugin offers them (REAPER:
  "Digitone II (8->42ch)"). The User: "we need the routing because ableton only support 16, not to limit to 16".
  Ableton documents 16 stereo outputs as what Live takes from one plugin (help article "Using multi-out plug-ins"):
  Live uses Out 1..16 and the matrix puts any bus there. Out 1 is the main output (it plays on the plugin's own track);
  the others are auxiliary outputs, picked up by other tracks' "Audio From". One layout: a VST3 host cannot change the
  number of buses. To check: what Live 12 lists with 21 buses (expected: Out 1..16).
- **The matrix**: one parameter per source, `Off` or `Out 1..21`, not automatable, saved with the host's project as
  plain values (ids `out_1` = T1 .. `out_21` = MAIN; a set saved with 16 outputs loads unchanged). Sources on the same
  output are summed.
- **Default**: every bus on its own output in the DN2's order: MAIN on Out 1, T1..T16 on Out 2..17, DELAY, REVERB,
  CHORUS on Out 18..20, IN on Out 21. Out 1..16 are what they were with 16 outputs. Inserting the plugin plays
  the whole DN2 at once (its main mix with FX), and the tracks are ready on the other outputs. To multitrack without
  hearing the tracks twice, set MAIN to Off (or to an output nothing listens to).

## Audio path

The host's callback reads dn2d's ring itself (no thread in between), through 21 of the app monitor's stereo
resamplers (`obaudio::resample::Resampler`, Catmull-Rom) fed the same ratio, steered by the monitor's
`FillController`; the ring's fill target is the monitor's `sizing::ring_target`: one USB transfer (168 frames) + one
host block + the safety allowance + 64 frames. It primes (silent) until the ring holds the target, then starts exactly
on it; an empty ring mid-block is an underrun (rest of the block silent, prime again); a fill above 6 targets (the host
stopped calling) is skipped down to the target (`RingReader::skip`, added to dn2d). No allocation, lock or syscall in
`process()` (checked by a test under assert_no_alloc); dn2d's reader is handed over and back through lock-free queues,
so its mapping is made and unmapped on the link thread.

**Safety buffer** (a parameter, 2..100 ms, default 32 ms = the app monitor's default, which absorbs the 33 ms worst
delivery gap measured on 2026-12-17 in the app's path; dn2d's own gaps are not measured yet). Changing it changes the
reported latency.

## Latency reported

`latency = (target + 2) x host_rate / 48000` samples: the ring's fill target plus the resampler's 2-frame look-ahead,
measured from the newest frame in the ring when the host's callback starts. At 48 kHz with 512-frame blocks and the
default 32 ms: 2,282 samples (47.5 ms); 44.1 kHz / 512: 2,138 samples (48.5 ms).

Not included: the DN2's own output delay and the USB delivery up to the transfer's completion stamp, and how the
host's callback time relates to its timeline. With "Tight starts" on (off by default, the User 2026-12-20), 1,728 frames
(36 ms) are added while the DN2 follows the host, so a start lands on the host's first beat (`vst-sync.md`). Off, nothing is
added: the DN2 runs on the tempo and beat it is told, a start comes in on the next bar, and a loop's jump is pushed as a
segment of its own up to 200 ms before it happens (`Clock::loop_ahead`, from the host's loop range; a loop that starts on a
bar line only), so it stays on time.

## One instance

Only one instance owns the routing (the User's decision). The owner holds an exclusive `flock` on
`dn2plug.lock` in dn2d's directory; BSD flock locks belong to the open file, so a second instance in the same host is
refused as well as one in another host. A refused instance shows "Another Wishes plugin is active" and outputs
silence; it retries every 100 ms and takes over when the owner is removed or deactivated. The lock dies with the
process: nothing stale after a crash.

## The host asks to save after a change on the DN2

A change on the DN2 (a knob, a mute; the window open or not) reaches the plugin's link as a dn2d event and marks the
song changed (`Song::changed`). The audio thread then tells the host, at most once a second (`DIRTY_EVERY`), through
nice-plug's DN2 patch `ProcessContext::mark_state_dirty`: CLAP `state.mark_dirty`; VST3
`IComponentHandler2::setDirty`, and when the host refuses it (REAPER answers kResultFalse) the wrapper flips the
hidden, soundless parameter `changed` through the host (beginEdit, performEdit, endEdit), which REAPER does hear.
nice-plug-core is vendored for this (`third_party/nice-plug-core`). Measured on WOTS: knob turns reach a client that
only subscribes, through Elektron's Engine, with no window (`body_listen`, 83 changes in 40 s). REAPER 7.86 (VST3, the
fallback) asks to save after a DN2 knob turn with the window never opened (the User, 2026-12-21). To check: Live 12.

## Window (stage 4, 2026-12-18): the app's own

The plugin's window IS the app: `dn2ui::app::App` with `Host::Plugin` (`crates/dn2ui/src/host.rs` is the seam).
`crates/dn2app` is only the app's window and command line around the same library.

- In the plugin: no monitor of its own, no automatic USB mode, the app's settings are read and never written. PLUGIN
  in the title bar opens the dn2d state, the safety buffer, the routing matrix and the song's project; a question of
  the recall shows as a line under the title bar.
- M / S / MASTER / the selected track / FOLLOW live in the plugin (`kept.rs`), work without a window and are saved in
  the song. A muted track is silent on its own output; MAIN is rebuilt from the stems then, else it is the DN2's own
  Main. MASTER is MAIN's level only.
- The toolkit does not tell when the host closes the window: `Window::sweep` drops the screens 1 s after the last frame.
- `third_party/nice-plug` = 0.4.2 + "DN2 patch" in `wrapper/clap/wrapper.rs`: a CLAP host hears of a new latency only while it
  starts the plugin (clap-validator, 2026-12-18).
- Keys: `third_party/egui-baseview` = 0.9.0 + the places marked "DN2 patch": the physical key of the number row
  (1-8 and Q-I the tracks, 9 / 0 / - INPUT, send FX, MASTER, P the presets), and only those keys are kept from the
  host (`TRACK_KEYS` in `window.rs`); a
  text field takes all keys.
- The same copy has a third patch, `redraw_now`: a repaint asked for while a frame was drawn got lost, and the window in Live stayed
  one state behind until the mouse moved (2026-12-18; fixed and seen in Live 12).
- The window's size is not saved with the song.

## Tests (offline, no USB)

`cargo test` in crates/dn2plug: the engine (priming, routing sums, underrun, backlog, 300 ppm drift at 44.1 kHz,
latency figures), routing (channel map against obusb's names, defaults, value text), the lock, the helper path, and
the window drawn offscreen on a recorded kit (`tests/window.rs`, pictures in `target/window/`), end to end against an in-process dn2d with the fake DN2 (playing through the routing, a second instance silent until
the first goes, no dn2d = silent without blocking, no allocation in the process path). auval passes against a
`dn2d --fake` (the environment points the plugin at it).
