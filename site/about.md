# DN2 WISHES

**Wishes** is a firmware mod for the Digitone II: new machines, filters, effects and tools on top of Elektron's OS 1.12.

Its machines, filters, inserts and effects are **genies**: small DSP programs. Genies come packed in **lamps**: files
you install from the Wishes manager's Lamps tab, stored on the +Drive. The DSP holds only the genies your tracks use,
so far more machines fit than the DSP alone could hold.

- Plugins: machines, filters and effects are genies, packed in lamps and loaded into DSP RAM only when a track uses them.
- Modulation matrix. {shot:img/shot-routes.png}
- FILTER 2: a second filter after the track's filter, on every machine. {shot:img/shot-filter2.png}
- Insert effects. {shot:img/shot-insert.png}
- Send FX: FDN8 and LONG reverbs, XDLY delay, JUNO chorus.
- FX 1/3 swaps: BR, OVER and SRR each swapped for one of our effects (hold A, B or C). {shot:img/shot-swap.png}
- 2nd envelope.
- [Cue](cue.html): hear a track on headphones before the room hears it (jank or the FM-1 as the USB host). {shot:img/cue-screen.png}
- [Ableton Link](controller.html): the DN2's tempo in sync with Ableton Live and other Link apps, through jank or an FM-1 running Optimist.
- [Launchpad X](controller.html): play and control the DN2 from a Launchpad X, with jank or an FM-1 running Optimist as the USB host.
- [Wishes app and plugin](overbridge.html): the DN2 on your computer over Overbridge, Total Recall in your DAW. {shot:img/wishes-app-track.webp}
- [Fades](https://w0ts.github.io/Fades/overbridge.html): plays the DN2 over Overbridge, with the Wishes app's parts inside. {shot:img/fades-deck.png}
- Mixer meters. {shot:img/shot-mixer.png}
- Oscilloscope (hold [TRIG]). {shot:img/shot-scope.png}
- Overviews of all 16 tracks (hold SYN, FLTR, AMP, FX, MOD or VOICE).
- Fill per track: FILL on one track only (double tap and hold PAGE + TRIG, or MIDI CC 15).
- [Over 190 tagged presets](presets.html) for every added machine.
- Paraphonic mode on ANALOG and JUNO (VOICE page, knob B): a chord through one filter. {shot:img/shot-para.png}

## Machines

Ours are machine types 51 to 57 in MACHINE SEL, and RIFT's ten machines (below) on 36 to 44 and 47; the others come from dn2mk2, grouped by the machine they were ported from.

### Ours

A track switched to DRONE, SOPHIE, TB-303, PLAITS or DRUM starts on VOICES 1; raise it for chords. JUNO and ANALOG keep the track's VOICES.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-juno-dark.png"><img src="docs/img/icons/machine-juno.png" width="54" height="42" alt="JUNO"></picture></td><td><b>JUNO</b></td><td>The Juno-106 voice: DCO with saw, pulse and sub, noise, ladder filter, high-pass. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-analog-dark.png"><img src="docs/img/icons/machine-analog.png" width="54" height="42" alt="ANALOG"></picture></td><td><b>ANALOG</b></td><td>Two oscillators, a swarm, hard sync, noise and drive, through the track's filter (the five analog filter models are FILTER SEL types, below). From Optimist (after Leo Kuroshita's eng_analog).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-drone-dark.png"><img src="docs/img/icons/machine-drone.png" width="54" height="42" alt="DRONE"></picture></td><td><b>DRONE</b></td><td>Four coupled sine generators for drones and ambient, with binaural beats. From Optimist, after Caravel's DRONE.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-sophie-dark.png"><img src="docs/img/icons/machine-sophie.png" width="54" height="42" alt="SOPHIE"></picture></td><td><b>SOPHIE</b></td><td>Percussive metal, pipes and kicks. From Schwung Sophie.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-tb-303-dark.png"><img src="docs/img/icons/machine-tb-303.png" width="54" height="42" alt="TB-303"></picture></td><td><b>TB-303</b></td><td>An acid bass voice (Open303, as Schwung 303 plays it).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-plaits-dark.png"><img src="docs/img/icons/machine-plaits.png" width="54" height="42" alt="PLAITS"></picture></td><td><b>PLAITS</b></td><td>Mutable Instruments Plaits' engines, chosen by MODL: WS, VA, FM, ADD, SWRM, NOIS, PART, STRG, MDAL, BD, SD, HH.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-drum-dark.png"><img src="docs/img/icons/machine-drum.png" width="54" height="42" alt="DRUM"></picture></td><td><b>DRUM</b></td><td>A synth drum machine; TYPE (page 1, knob H) chooses the drum: KICK, SNAR, CLHH, OPHH, TOM, CLAP, RIDE, CRSH.</td></tr>
</table>

### RIFT

From De-Pattern's [DN2-Rift](https://github.com/De-Pattern/DN2-Rift) (AGPL-3.0), ported to Wishes.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-fascia-dark.png"><img src="docs/img/icons/machine-fascia.png" width="54" height="42" alt="FASCIA"></picture></td><td><b>FASCIA</b></td><td>Struck and excited bodies: two exciters (TYPA, TYPB) into two resonators (BODA, BODB), with spectral and onset controls; 24 controls on four pages.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-organ-dark.png"><img src="docs/img/icons/machine-organ.png" width="54" height="42" alt="ORGAN"></picture></td><td><b>ORGAN</b></td><td>A pipe organ, after Ravel (the FM-1 firmware); 16 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-silt-dark.png"><img src="docs/img/icons/machine-silt.png" width="54" height="42" alt="SILT"></picture></td><td><b>SILT</b></td><td>RIFT's material-synthesis machine; 32 controls on four pages.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-ligature-dark.png"><img src="docs/img/icons/machine-ligature.png" width="54" height="42" alt="LIGATURE"></picture></td><td><b>LIGATURE</b></td><td>One voice built from twelve small blocks, each doing one thing to its inputs A and B, wired by a patch (after WEFT on the Digitone, from RIFT); 32 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-junction-dark.png"><img src="docs/img/icons/machine-junction.png" width="54" height="42" alt="JUNCTION"></picture></td><td><b>JUNCTION</b></td><td>A network of nodes that hold charge, joined by reactive branches and threshold junctions; a trig injects charge, and there is no oscillator and no envelope; 32 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-contour-dark.png"><img src="docs/img/icons/machine-contour.png" width="54" height="42" alt="CONTOUR"></picture></td><td><b>CONTOUR</b></td><td>Wave-terrain synthesis: a point orbits over a surface and its height is the sound; 16 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-spall-dark.png"><img src="docs/img/icons/machine-spall.png" width="54" height="42" alt="SPALL"></picture></td><td><b>SPALL</b></td><td>Sound built from tiny events (clicks, dust, short tonal grains) on a random clock, coloured by six oscillators and two resonators; 16 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-contact-dark.png"><img src="docs/img/icons/machine-contact.png" width="54" height="42" alt="CONTACT"></picture></td><td><b>CONTACT</b></td><td>An FX machine: the track plays another sound, chosen by SRC (the input or another track), through the track's own filter, amp, pan and sends; 16 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-chorus-dark.png"><img src="docs/img/icons/machine-chorus.png" width="54" height="42" alt="CHORUS"></picture></td><td><b>CHORUS</b></td><td>An FX machine as CONTACT, through the Monomachine's chorus; 16 controls.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-strata-dark.png"><img src="docs/img/icons/machine-strata.png" width="54" height="42" alt="STRATA"></picture></td><td><b>STRATA</b></td><td>A cluster of twelve partials that act on each other, with eight materials to scan through; 24 controls on three pages.</td></tr>
</table>

### From digikit

Machines written for ElekLabs' [digikit](https://github.com/ElekLabs/digikit) (AGPL-3.0), turned into genies when
Wishes is built, their DSP code unchanged; grouped as OTHER.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dk-pd-dark.png"><img src="docs/img/icons/machine-dk-pd.png" width="54" height="42" alt="PD"></picture></td><td><b>PD</b></td><td>Phase Dist, by fadedlimes: one slider warps the phase a sine is read through, from saw to pulse to a resonant formant.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dk-analog-dark.png"><img src="docs/img/icons/machine-dk-analog.png" width="54" height="42" alt="ANALOG"></picture></td><td><b>ANALOG</b></td><td>Analog, by fadedlimes: two detuned saws, a wave morph, a sub and a wave folder, through the track's filter.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dk-bd-dark.png"><img src="docs/img/icons/machine-dk-bd.png" width="54" height="42" alt="BD"></picture></td><td><b>BD</b></td><td>Bass Drum, by fadedlimes: an FM kick whose decaying index turns a clang into a sine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dk-pluck-dark.png"><img src="docs/img/icons/machine-dk-pluck.png" width="54" height="42" alt="PLUCK"></picture></td><td><b>PLUCK</b></td><td>PLUCK, by digikit: a plucked string with decay, pick position, brightness and colour.</td></tr>
</table>

### From terrain-dn2

A machine of [terrain-dn2](https://github.com/ycmdynp9vw-coder/terrain-dn2) (AGPL-3.0), itself derived from digikit,
turned into a genie the same way, its DSP code unchanged; grouped as OTHER. Its own graphic pages are not taken: its 40
knobs sit on five plain pages.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-terrain-dark.png"><img src="docs/img/icons/machine-terrain.png" width="54" height="42" alt="TERRN"></picture></td><td><b>TERRN</b></td><td>TERRAIN, by em: a point travels over a 2-D surface and its height is the sound. 8 banks of 8 surfaces, warp, FM-style MOD, phase distortion, land shaping (aspect, rotation, erosion, ridge, wind, feedback), a drum page (pitch sweep, filtered noise), sync and key tracking.</td></tr>
</table>

### From the Monomachine

A track switched to one of these starts on VOICES 1; raise it for chords.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-sid-6581-dark.png"><img src="docs/img/icons/machine-sid-6581.png" width="54" height="42" alt="SID 6581"></picture></td><td><b>SID 6581</b></td><td>The Commodore 64's sound chip. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dpro-wave-dark.png"><img src="docs/img/icons/machine-dpro-wave.png" width="54" height="42" alt="DPRO WAVE"></picture></td><td><b>DPRO WAVE</b></td><td>DigiPRO wavetables. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dpro-ddrw-dark.png"><img src="docs/img/icons/machine-dpro-ddrw.png" width="54" height="42" alt="DPRO DDRW"></picture></td><td><b>DPRO DDRW</b></td><td>DigiPRO DDRW. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-dpro-dens-dark.png"><img src="docs/img/icons/machine-dpro-dens.png" width="54" height="42" alt="DPRO DENS"></picture></td><td><b>DPRO DENS</b></td><td>DigiPRO DENS. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-vo-6-voice-dark.png"><img src="docs/img/icons/machine-vo-6-voice.png" width="54" height="42" alt="VO-6"></picture></td><td><b>VO-6</b></td><td>Speech synthesis. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-fmplus-stat-dark.png"><img src="docs/img/icons/machine-fmplus-stat.png" width="54" height="42" alt="FM+ STAT"></picture></td><td><b>FM+ STAT</b></td><td>Two operators, self feedback. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-fmplus-par-dark.png"><img src="docs/img/icons/machine-fmplus-par.png" width="54" height="42" alt="FM+ PAR"></picture></td><td><b>FM+ PAR</b></td><td>Three operators in parallel, each with its own decay. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-fmplus-dyn-dark.png"><img src="docs/img/icons/machine-fmplus-dyn.png" width="54" height="42" alt="FM+ DYN"></picture></td><td><b>FM+ DYN</b></td><td>Two operators with pitch and volume envelopes. From dn2mk2, ported from the Monomachine's own firmware (SFX-6/60 OS 1.32B).</td></tr>
</table>

### From the Machinedrum

A track switched to MACHINEDRUM starts on VOICES 1.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-machinedrum-dark.png"><img src="docs/img/icons/machine-machinedrum.png" width="54" height="42" alt="MACHINEDRUM"></picture></td><td><b>MACHINEDRUM</b></td><td>The Machinedrum's TRX, EFM, GND and P-I machines (34), chosen by TYPE, with its track effects. From dn2mk2, ported from the Machinedrum's own firmware (UW OS 1.63).</td></tr>
</table>

### From dn2mk2

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-oneshot-dark.png"><img src="docs/img/icons/machine-oneshot.png" width="54" height="42" alt="ONESHOT"></picture></td><td><b>ONESHOT</b></td><td>The Digitakt II's sample machine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-werp-dark.png"><img src="docs/img/icons/machine-werp.png" width="54" height="42" alt="WERP"></picture></td><td><b>WERP</b></td><td>The Digitakt II's sample machine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-stretch-dark.png"><img src="docs/img/icons/machine-stretch.png" width="54" height="42" alt="STRETCH"></picture></td><td><b>STRETCH</b></td><td>The Digitakt II's sample machine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-repitch-dark.png"><img src="docs/img/icons/machine-repitch.png" width="54" height="42" alt="REPITCH"></picture></td><td><b>REPITCH</b></td><td>The Digitakt II's sample machine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-grid-dark.png"><img src="docs/img/icons/machine-grid.png" width="54" height="42" alt="GRID"></picture></td><td><b>GRID</b></td><td>The Digitakt II's sample machine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-slice-dark.png"><img src="docs/img/icons/machine-slice.png" width="54" height="42" alt="SLICE"></picture></td><td><b>SLICE</b></td><td>The Digitakt II's sample machine.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/machine-bounce-dark.png"><img src="docs/img/icons/machine-bounce.png" width="54" height="42" alt="BOUNCE"></picture></td><td><b>BOUNCE</b></td><td>FLEX: plays the recorder's buffers.</td></tr>
</table>

## FX inserts

Two slots a track: [FX] steps through FX 1/3 (stock), 2/3 (INSERT 1) and 3/3 (INSERT 2). M.SEL picks the effect,
MIX blends it in.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-chor-dark.png"><img src="docs/img/icons/fx-chor.png" width="54" height="42" alt="CHOR"></picture></td><td><b>CHOR</b></td><td>Chorus, one to four voices.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-dist-dark.png"><img src="docs/img/icons/fx-dist.png" width="54" height="42" alt="DIST"></picture></td><td><b>DIST</b></td><td>Distortion. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-fdn8-dark.png"><img src="docs/img/icons/fx-fdn8.png" width="54" height="42" alt="FDN8"></picture></td><td><b>FDN8</b></td><td>Eight-line feedback delay network reverb. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-fold-dark.png"><img src="docs/img/icons/fx-fold.png" width="54" height="42" alt="FOLD"></picture></td><td><b>FOLD</b></td><td>Wavefolder.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-fuzz-dark.png"><img src="docs/img/icons/fx-fuzz.png" width="54" height="42" alt="FUZZ"></picture></td><td><b>FUZZ</b></td><td>Fuzz with a gate.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-gatr-dark.png"><img src="docs/img/icons/fx-gatr.png" width="54" height="42" alt="GATR"></picture></td><td><b>GATR</b></td><td>Rhythmic gate, 16 patterns. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-harm-dark.png"><img src="docs/img/icons/fx-harm.png" width="54" height="42" alt="HARM"></picture></td><td><b>HARM</b></td><td>Adds harmonics above a frequency.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-juno-dark.png"><img src="docs/img/icons/fx-juno.png" width="54" height="42" alt="JUNO"></picture></td><td><b>JUNO</b></td><td>The Juno-106's BBD chorus, modes I, II, I+II. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-ring-dark.png"><img src="docs/img/icons/fx-ring.png" width="54" height="42" alt="RING"></picture></td><td><b>RING</b></td><td>Ring modulator. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-sub-dark.png"><img src="docs/img/icons/fx-sub.png" width="54" height="42" alt="SUB"></picture></td><td><b>SUB</b></td><td>Adds a tone an octave below. From Optimist.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-tape-dark.png"><img src="docs/img/icons/fx-tape.png" width="54" height="42" alt="TAPE"></picture></td><td><b>TAPE</b></td><td>Tape saturation, wow, flutter, hiss.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-wide-dark.png"><img src="docs/img/icons/fx-wide.png" width="54" height="42" alt="WIDE"></picture></td><td><b>WIDE</b></td><td>Stereo widener.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/fx-xdly-dark.png"><img src="docs/img/icons/fx-xdly.png" width="54" height="42" alt="XDLY"></picture></td><td><b>XDLY</b></td><td>Cross-modulated dual delay, inspired by the SOMA LYRA-8: two lines that move each other's time. From Optimist.</td></tr>
</table>

## Filters

FILTER SEL: the stock filters and five analog models (ANALOG 2, from Optimist), each in LP12, LP24, BP, HP and NOTCH.

<table>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-multi-mode-dark.png"><img src="docs/img/icons/filter-multi-mode.png" width="54" height="42" alt="MULTI-MODE"></picture></td><td><b>MULTI-MODE</b></td><td>Stock.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-lowpass-4-dark.png"><img src="docs/img/icons/filter-lowpass-4.png" width="54" height="42" alt="LOWPASS 4"></picture></td><td><b>LOWPASS 4</b></td><td>Stock.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-legacy-lp-hp-dark.png"><img src="docs/img/icons/filter-legacy-lp-hp.png" width="54" height="42" alt="LEGACY LP/HP"></picture></td><td><b>LEGACY LP/HP</b></td><td>Stock.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-comb-minus-dark.png"><img src="docs/img/icons/filter-comb-minus.png" width="54" height="42" alt="COMB -"></picture></td><td><b>COMB -</b></td><td>Stock.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-comb-plus-dark.png"><img src="docs/img/icons/filter-comb-plus.png" width="54" height="42" alt="COMB +"></picture></td><td><b>COMB +</b></td><td>Stock.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-equalizer-dark.png"><img src="docs/img/icons/filter-equalizer.png" width="54" height="42" alt="EQUALIZER"></picture></td><td><b>EQUALIZER</b></td><td>Stock.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-analog-svf-dark.png"><img src="docs/img/icons/filter-analog-svf.png" width="54" height="42" alt="ANALOG SVF"></picture></td><td><b>ANALOG SVF</b></td><td>State-variable.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-analog-ladr-dark.png"><img src="docs/img/icons/filter-analog-ladr.png" width="54" height="42" alt="ANALOG LADR"></picture></td><td><b>ANALOG LADR</b></td><td>Ladder.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-analog-ota-dark.png"><img src="docs/img/icons/filter-analog-ota.png" width="54" height="42" alt="ANALOG OTA"></picture></td><td><b>ANALOG OTA</b></td><td>OTA ladder.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-analog-diode-dark.png"><img src="docs/img/icons/filter-analog-diode.png" width="54" height="42" alt="ANALOG DIODE"></picture></td><td><b>ANALOG DIODE</b></td><td>Diode ladder.</td></tr>
<tr><td width="60"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/icons/filter-analog-ms-20-dark.png"><img src="docs/img/icons/filter-analog-ms-20.png" width="54" height="42" alt="ANALOG MS-20"></picture></td><td><b>ANALOG MS-20</b></td><td>MS-20 model.</td></tr>
</table>

## Under the hood

- Every build passes a safety gate before it can be installed: emulators of both processors (the ColdFire and the
  SHARC DSP) boot it, play it and compare stock's audio bit for bit; a RAM guard watches every write; a check
  refuses instructions the real chips refuse.
- Our DSP code is assembly generated from Python models, and proven bit-exact against them.
- Speed work is for the worst case only, never by skipping work when it is quiet: a constant pool in fast L1
  memory (about 6.4 KB of DSP program freed), multifunction instructions (multiply and add in one, after fixing
  our assembler's encoder and adding a check), effects and engines rescheduled (ANALOG 2's worst block is 13 %
  shorter, the FDN8 reverb's state moved to fast L2 memory), the ColdFire's hottest paths rewritten in assembly.
- On the ColdFire, the biggest gain was memory, not code: the modulation matrix's hot data moved into on-chip SRAM
  that stock leaves unused, or rebuilds only after our part of the audio frame (−11 % of the CPU on a real DN2), and
  the hot routines pinned to fixed cache sets. How to do the same on your own firmware, step by step:
  [docs/guides/cpu-speed.md](docs/guides/cpu-speed.md).
- The paraphonic engines play a whole chord in one voice.
- The [builder page](https://w0ts.github.io/dn2-wishes/) builds the firmware in your browser from your own
  Elektron files, and installs it over USB into a Multitone slot (never as the OS).

## Recovery

Back to stock: send Elektron's `Digitone_II_OS1.12.syx` with Transfer. If it does not boot:
hold [FUNC] while powering on, press [TRIG 4], and send the stock OS with Transfer's
*Legacy OS upgrade mode* over a 5-pin DIN MIDI cable. See `docs/guides/process/SAFETY.md`.

Not made or supported by Elektron. Install at your own risk. Back up your +Drive first.

## Changelog

- Ours: [CHANGELOG.md](CHANGELOG.md).
- Upstream's: the [dn2mk2 releases](https://github.com/De-Pattern/dn2mk2-firmware/releases) and
  [docs/history/upstream-history.md](docs/history/upstream-history.md).
- What is being built, queued and still open: [docs/plans/TODO.md](docs/plans/TODO.md).

## Credits

- [dn2mk2](https://github.com/De-Pattern/dn2mk2-firmware) by De-Pattern, and
  [dn2_firmware_explore](https://github.com/xrcstrecords/dn2_firmware_explore) by Ángel Linares.
- Engines: [Mutable Instruments Plaits](https://github.com/pichenettes/eurorack),
  [Open303](https://github.com/charlesvestal/schwung-303),
  [Schwung Sophie](https://github.com/mestela/schwung-sophie), Optimist (DRONE, ANALOG
  filters, JUNO, SUB, DIST, GATER, RING).
- Upstream of Optimist: ANALOG after eng_analog by Leo Kuroshita (Hügelton Instruments); JUNO after
  [fm-106](https://github.com/PatttF/fm-106) by PatttF and [Ultramaster KR-106](https://github.com/kayrockscreenprinting/ultramaster_kr106);
  DRONE after [Caravel](https://github.com/bonszaimusic/caravel)'s DRONE by bonszaimusic.
- RIFT's ten machines: [DN2-Rift](https://github.com/De-Pattern/DN2-Rift) by De-Pattern; ORGAN after Ravel, the FM-1 firmware.
- digikit's machines: PD, ANALOG and BD by fadedlimes, PLUCK by digikit, from
  [ElekLabs' digikit](https://github.com/ElekLabs/digikit) (AGPL-3.0). digikit by Em D - https://github.com/ElekLabs/digikit
- TERRAIN by em, from [terrain-dn2](https://github.com/ycmdynp9vw-coder/terrain-dn2) (AGPL-3.0), derived from digikit.
- Inspirations: the SOMA LYRA-8 (XDLY), the Roland TR-808 and TR-909 (DRUM).
- [digihealth](https://github.com/irpina/digihealth) by irpina (the USB probe's design).
- Inserts: the two-slot idea after [Overtone](https://github.com/complex-ping/overtone) by complex_ping; no code taken.
- Tools: [digikit](https://github.com/m-dwyer/digikit), [selache](https://github.com/js216/selache).
  The rest in [THIRD-PARTY.md](THIRD-PARTY.md).

*Digitone*, *Digitakt*, *Machinedrum* and *Monomachine* are Elektron's trademarks.

## Licence

[GNU AGPL-3.0-or-later](LICENSE). The source, the builder page's included: [github.com/w0ts/dn2-wishes](https://github.com/w0ts/dn2-wishes).
Ported parts keep their own notices ([THIRD-PARTY.md](THIRD-PARTY.md)). Report problems with a Wishes build on the
Wishes repository, not to upstream. Nothing here is Elektron's: the builder reads their firmware and tables from your
own files, in your browser, and sends nothing anywhere. Not affiliated with Elektron.
