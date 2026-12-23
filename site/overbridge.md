# Overbridge: the Wishes app and plugin

The Digitone II on your computer: every page of every track, the mixer, the effects and the Wishes pages, as an app and as a
plugin in your DAW. It talks to the DN2 straight over USB, Overbridge's own way: Elektron's Overbridge software is not needed.

<p class="msg warn"><b>Comes with Wishes 2.0</b> The app and the plugin are built with each Wishes release from 2.0 on. The Wishes pages (FILTER 2, ENV2 / LFO 4, INSERT, the FX swaps, the matrix) need Wishes 2.0 on the DN2; the stock pages work with stock 1.12 too.</p>

## Download

<p class="msg">The app and the plugin are not out yet: the downloads (macOS, Apple silicon, signed; Windows x64) come
with the Wishes 2.0 release, on <a href="https://github.com/w0ts/dn2-wishes/releases">the releases page</a>. The source
is already in this repository (<code>app/</code>).</p>

## The app

<img src="img/wishes-app-track.webp" alt="The Wishes app: sixteen track strips in two rows with meters and SEQ, M and S buttons, the IN, DELAY, REVERB, CHORUS and MASTER strips, and below them track 4's WAVETONE page with its oscillators, noise, filters and their curves" width="1280" height="860" loading="lazy">

- **Every machine has its own page**, Elektron's and ours (lamps included): knobs, envelopes drawn as you turn them, the machine list with every synth at once.
- **The Wishes pages:** FILTER 2 and FILTER 1's machine, ENV2 or LFO 4 (an LFO beside LFO1-3 when ENV2 is off), the INSERT, the FX 1/3 swaps, the send FX types.
- **Modulation by drag and drop:** drag an LFO or envelope OUT onto a knob to route it; right-click a knob for its routes (depth, mute, remove). The DN2 applies each change with its own limits and says why when it refuses one.
- **Undo and redo** of everything you change in the app, a machine change too: Cmd+Z and Shift+Cmd+Z (Ctrl+Z, Ctrl+Y on Windows), or the arrows in the title bar.
- **Keys:** 1 to 8 select tracks 1 to 8, Q to I tracks 9 to 16; 9 opens INPUT, 0 the send FX, - MASTER; P the preset window. The app's track and the DN2's active track follow each other.
- **Computer keyboard:** Z to M and S, D, G, H, J play the DN2's active track like its [TRIG] keys (space plays C, comma and period change the octave).
- **Snapshots** of the whole project, and the DN2's presets loaded into a track: every bank at once, each preset with its machine's icon.
- **COMPACT** shrinks the strips to the track names when you need the room.

## The mixer

<img src="img/wishes-app-mixer.webp" alt="The Wishes app's MASTER view: a mixer with level, pan and send knobs for each of the sixteen tracks, the input and the three FX returns, and the master compressor with its curve" width="1280" height="866" loading="lazy">

- Sixteen track strips, the audio input, the three FX returns and MASTER, each with its meter.
- **SEQ** mutes the track on the DN2's sequencer; **M** and **S** mute and solo it in the computer's mix only.
- The master compressor beside the mixer.

## The plugin

- **One plugin, every output:** the DN2's 21 stereo buses (the sixteen tracks, the input, the three returns and the main mix); a routing page puts them on the plugin's 16 stereo outputs, the most Live takes from one plugin.
- **In time with the DAW:** the DN2 follows the plugin's clock and play position, the delay of the USB audio compensated.
- **Total Recall:** the DN2's project is saved in your song, and comes back when you open the song again.
- Your DAW's own undo stays the DAW's: in the plugin, use the arrows in its title bar.

## Source

The app and the plugin are part of this repository (`app/`, Rust), under the same licence. Credits: [THIRD-PARTY.md](THIRD-PARTY.md).
