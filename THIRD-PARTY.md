# Third-party notices

`dn_firmware` is licensed under the [GNU AGPL-3.0-or-later](LICENSE). Parts of
it are derived from the projects below. Most are MIT-licensed, which permits their
incorporation into an AGPL work provided their copyright and permission notices
travel with it; digihealth is GPL-2.0-or-later, used under GPL-3.0. Those notices are reproduced here.

What was taken from each is set out in `docs/research/references.md`, and every module
that ports from one names its source — and, more usefully, names where it
diverges and why.

None of these projects is affiliated with Elektron, and neither is this one.

---

## elektron-firmware-tool

<https://github.com/mischa85/elektron-firmware-tool> — Marcel Bierling.

The reference for the SysEx transport, the ELE3 container, the aPLib codec and
the integrity algorithms. Ported into `src/dnfw/syx/`, `src/dnfw/codec/`,
`src/dnfw/container/`, `src/dnfw/integrity/` and `src/dnfw/firmware/build.py`.

> Copyright (c) 2026 Marcel Bierling

## octa-bt-pt

<https://github.com/bryantysinger/octa-bt-pt> — Bryan Tysinger.

The declarative patch model — patch records carrying the bytes they expect, a
guard that refuses the wrong image, and discovery over `patches/*.py`. Adapted
into `src/dnfw/patch/`.

> Copyright (c) 2026 Bryan Tysinger

## octabam

<https://github.com/sambanks/octabam> — Sam Banks.

The ColdFire V4e disassembly findings that `src/dnfw/cli/disasm.py` and
`docs/research/os-file/mainos-image.md` rest on, including the measurement that radare2's m68k
backend misreads this CPU silently. Its code-cave model is the intended
mechanism for Phase 2. No code has been ported yet; the debt here is to its
measurements and its method.

> Copyright (c) 2026 Sam Banks

## midisc

<https://github.com/bkkbrls-del/midisc> — Sam Banks.

The ColdFire `Asm` encoder (`tools/ot3_asm.py`) and the cave helpers
(`tools/midisc/util.py`) — every instruction encoding checked against a stock
instruction, `.w` branch displacements resolved rather than hand-typed. Ported
into `src/dnfw/patch/coldfire.py` and `src/dnfw/patch/cave.py`. Only the
CPU-level encoding transfers; nothing about the Octatrack's engine or memory
map is carried over.

> Copyright (c) 2026 Sam Banks

## octamax

<https://github.com/mxldyn/octamax> — Maxolydian.

midisc's upstream, credited in midisc's own notice. No code is ported from it
directly; its Octatrack architecture account is used only as a hypothesis to
test against the DN2, never as fact about it.

> Copyright (c) 2025-2026 Maxolydian

---

## Schwung Sophie

<https://github.com/mestela/schwung-sophie> — Matt Estela and digisophie contributors.

The SOPHIE machine's synthesis (`src/dsp/sophie.c`'s voice: carrier, modulators, envelopes,
feedback, noise, the models and the crusher), ported to the DSL in `src/dnfw/engines/sophie/sophie.py`
(`docs/design/machines/sophie.md` says what was left out).

> Copyright (c) 2026 Matt Estela
> Copyright (c) 2026 digisophie contributors

## Schwung 303 (GPL-3.0-only) and Open303 (MIT)

<https://github.com/charlesvestal/schwung-303> -- Charles Vestal and contributors; its engine
Open303 by Robin Schmidt (`src/dsp/open303/`, MIT), with jc303's Devilfish extensions.

The TB303 machine's voice: Open303's getSample (the oscillator's two shapes, the TB-303 ladder,
the envelopes, the filters, the 4x oversampling and the elliptic decimation filter) and its note
handling, as Schwung 303's plugin.cpp configures it with the Devilfish modifications off and no
drive, ported to the DSL in `src/dnfw/engines/tb303/tb303.py` (`docs/design/machines/tb303.md` says what changed).
Schwung 303 is GPL-3.0-only; dn2mk2 is AGPL-3.0, which GPL-3.0 section 13 allows combining.

> schwung-303 -- TB-303 emulator for Schwung. Copyright (C) 2026 Charles Vestal and contributors.
> Copyright (C) midilab / jc303 contributors (Devilfish extensions to Open303).
> This program is free software: you can redistribute it and/or modify it under the terms of the
> GNU General Public License as published by the Free Software Foundation, version 3 of the
> License.
>
> Open303: Copyright (c) 2009 Robin Schmidt (www.rs-met.com). Permission is hereby granted, free
> of charge, to any person obtaining a copy of this software and associated documentation files
> (the "Software"), to deal in the Software without restriction, including without limitation
> the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
> the Software, and to permit persons to whom the Software is furnished to do so, subject to the
> following conditions: The above copyright notice and this permission notice shall be included in
> all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT
> WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.

## Mutable Instruments Plaits (MIT)

<https://github.com/pichenettes/eurorack> (`plaits/`, and `stmlib/` from
<https://github.com/pichenettes/stmlib>) -- Emilie Gillet.

The PLAITS machine's two engines, WAVESHAPING and GRANULAR FORMANT
(`plaits/dsp/engine/waveshaping_engine.cc`, `grain_engine.cc`, `dsp/oscillator/oscillator.h`,
`grainlet_oscillator.h`; stmlib's poly-BLEP, parameter interpolator, one-pole filter), ported to
the DSL in `src/dnfw/engines/plaits/plaits.py` (`docs/design/machines/plaits.md` says what was left out); its tables are
rebuilt from `plaits/resources/lookup_tables.py`'s formulas.

2026-11-09: eleven more of its engines, each in `src/dnfw/engines/plaits/plaits_<name>.py` (`plk.py` their
common ground): VIRTUAL ANALOG, FM, ADDITIVE, SWARM, NOISE, PARTICLE, STRING, MODAL, BASS DRUM,
SNARE DRUM, HI-HAT (`plaits/dsp/engine/*_engine.cc` and the oscillators, noise sources, drums,
physical models, diffuser and downsampler they use; stmlib's Random, SVF, polyblep, delay line).
FM's frequency quantizer is rebuilt from `lookup_tables.py`'s formula.

> Copyright 2016 Emilie Gillet.
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software
> and associated documentation files (the "Software"), to deal in the Software without
> restriction, including without limitation the rights to use, copy, modify, merge, publish,
> distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
> Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or
> substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
> BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
> NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
> DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## Optimist (GPL-3.0-only): DRONE, ANALOG 2's filters, JUNO, inserts SUB DIST GATER RING

The User's own synth firmware (`~/GitHub/optimist`, GPL-3.0-only), ported to the DSL (float32 at
44.1 kHz; what changed is in each module's docstring). GPL-3.0-only code combined with this
AGPL-3.0 work, as GPL-3.0 section 13 allows; each module keeps its SPDX line and this credit.

- **DRONE** (`src/dnfw/engines/drone/drone.py`): firmware/src/engines/drone/eng_drone.c, drone_mem.h and
  voice.c's glide; the network after Caravel 0.3.3's DRONE by bonszaimusic
  (<https://github.com/bonszaimusic/caravel>, firmware/src/eng_drone.c, GPL-3.0-only).
- **ANALOG 2's filters** (`src/dnfw/engines/analog2/filters/`): firmware/src/engines/analog/a2_models.c and the SVF of
  eng_analog2.c (eng_analog.c: Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments).
- **JUNO** (`src/dnfw/engines/juno/juno.py`, its tables `src/dnfw/engines/juno/juno_data.py`): firmware/src/engines/juno/
  (eng_juno.c, juno_dsp.h, juno_tables.h), itself fm-106 by PatttF (<https://github.com/PatttF/fm-106> at
  `be74757`, GPL-3.0-only), a fixed-point port of Ultramaster KR-106 by Kayrock Screenprinting
  (<https://github.com/kayrockscreenprinting/ultramaster_kr106>, GPL-3.0; its commits are Karl LaRocca's). Neither
  project puts a copyright line in its files: the copyright is their authors'. The tables are KR-106's
  measurements and models (one Juno-106 voice card's cutoff at 93 DAC codes, the resonance's tables, the sub and
  noise levels). A model of the Roland Juno-106; not affiliated with or endorsed by Roland. Roland's factory
  patches are not included.
- **Inserts SUB, DIST, GATER, RING** (`src/dnfw/inserts/`): firmware/src/fx/insfx/insfx.c (ifx_mod),
  firmware/src/fx/fx.c (dist_gains, dist_run), firmware/src/fx/insfx/gater.c (its patterns).

## DN2-Rift (AGPL-3.0): RIFT's engines, and the pages of its ten machines

De-Pattern's DN2-Rift, through the fork <https://github.com/w0ts/DN2-Rift>.

- **The engines** (`src/dnfw/rift/`): vendored; `src/dnfw/rift/NOTICE.md`, `LICENSE` and `THIRD-PARTY.md` there carry the
  details, the commit and the notices of what they contain. They ship in the `rift` lamps, not in the base.
- **The machines' pages**, in the base (`csrc/rift/page.c`, `src/dnfw/rift/pagetab.py`): DN2-Rift's
  csrc/sampler/smp_page.c, csrc/sampler/fmt.c and src/dnfw/waverider/pages.py, put on this base's screen code.
- **The RIFT presets** (`presets/RIFT/`, with their own `LICENSE` and `NOTICE.txt`): FASCIA's 31 are the patches of De-Pattern's
  rift-norns (<https://github.com/De-Pattern/rift-norns>, AGPL-3.0), some changed (`presets/README.md`); LIGATURE's are its 13 factory patches.

## digikit (AGPL-3.0): machine modules lampised at build time

ElekLabs' digikit, <https://github.com/ElekLabs/digikit>, commit 40e1f995add1.

- **Vendored as they are** (`src/dnfw/lampise/vendor/digikit/`, its `LICENSE` and `VENDOR.json` there): the modules
  `fadedlimes/pd` (Phase Dist), `fadedlimes/analog` and `fadedlimes/bd` (Bass Drum), by fadedlimes, and `digikit/pluck`;
  the machine contract `sdk/dsp/contract/dk_machine.inc`, the macros `sdk/dsp/osc/oscillator.inc` and
  `sdk/dsp/osc/noise.inc`, and `_dv_exp2` from `runtime/platform/dsp-voice/src/dsp/dsp-voice-dn2.s`.
- `dnfw.lampise` rewrites their assembly into a lamp unit (docs/design/dsp-load/lampise.md); they ship in lamps, not in
  the base.
- digikit's NOTICE (its additional terms under section 7 of the AGPL-3.0: the attribution "digikit by Em D -
  https://github.com/ElekLabs/digikit", origin, names) is kept in `src/dnfw/lampise/vendor/digikit/NOTICE`.

## terrain-dn2 (AGPL-3.0): TERRAIN, lampised at build time

TERRAIN for Digitone II, <https://github.com/ycmdynp9vw-coder/terrain-dn2>, commit 1722b406929f; derived from digikit
(digikit by Em D - https://github.com/ElekLabs/digikit).

- **Vendored as it is** (`src/dnfw/lampise/vendor/terrain-dn2/`, its `LICENSE`, `NOTICE` and `VENDOR.json` there): the
  machine module `em/terreno` (TERRAIN, by em): `module.toml`, `src/module.c`, `src/dsp/terreno.s`. Its graphics pages
  and the rest of the project (its OS mods, its site) are not taken.
- `dnfw.lampise` rewrites its assembly into a lamp unit (docs/design/dsp-load/lampise.md section 7); it ships in a lamp,
  not in the base.

## Voyce (AGPL-3.0-or-later) and VocalSet (CC BY 4.0): the Voyce genie

Voyce, a singing voice machine for the Digitone II, <https://github.com/shhimhuntingrabbits/digivoice-voyce>, commit
f5f3f61e54ab; derived from dnfw (angellinares/dn2_firmware_explore, AGPL-3.0-or-later).

- **Its engine** (`src/dnfw/voyce/vendor/`, `NOTICE.md` there): Voyce's DSP engine and its compiler, changed for the
  genie and the 16-bit sound (each change named there). It ships in a lamp, not in the base.
- **Its Python reference and sound bank** (`third_party/voyce/`, unchanged, with Voyce's own `LICENSE`, `README.md`,
  `CREDITS.md` and a `NOTICE.md` listing every file and its sha256): the model the gate step `voyce` holds the genie to.
- **Its page texts** (`csrc/voyce/vy_text.c`, 2.2): from Voyce's ColdFire page code (`engine/voyce/cf/vy_page.c`,
  `vy_pages.py`: the syllable lists, PTCH in tenths), put on this base's wide-machine page as the voyce lamp's ColdFire
  module (`dnfw.voyce.lamp`). It ships in the voyce lamp, not in the base.
- **The voices: VocalSet**, a singing voice dataset by Julia Wilkins, Prem Seetharaman, Alison Wahl and Bryan Pardo,
  ISMIR 2018, doi:10.5281/zenodo.1442513, licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Voyce cut,
  levelled, resampled and compressed them; Wishes stores them as 16-bit samples in the Voyce lamp. This credit travels
  with the sound bank and with any lamp or firmware that holds it.

## Overtone (AGPL-3.0): the idea of the THRU genie

Overtone, a firmware for the Digitone II by complex-ping, <https://github.com/complex-ping/overtone>, 2.3.

- **The idea of THRU** (`src/dnfw/thru/`, `csrc/thru/`, `docs/design/sampling/thru.md`, 2.2): a machine that plays
  another track's sound through its own track's chain, as Overtone's README describes its THRU machine. Overtone's
  repository holds no source of it; the genie and its ColdFire part are written here from that description, and no code
  of Overtone's is in them.

## dn2mk2's Waverider (AGPL-3.0-or-later): the Waverider genie

Waverider, the wavetable machine of dn2mk2 up to its v0.10 (De-Pattern, <https://github.com/De-Pattern/dn2mk2-firmware>,
commit 88d8b7bcd7f3), the upstream project Wishes is built on.

- **Its model and tables** (`src/dnfw/wavegenie/v010/`, `NOTICE.md` there listing every file, its sha256 and the one
  import line changed in two of them): v0.10's Python model of its DSP code, the model the gate step `waverider` holds
  the genie to, and its nine generated wavetables (no Elektron data).
- **Its machine, written again as a genie** (`src/dnfw/wavegenie/genie.py`, `lamp.py`, 2.2): the same computation and
  the same pages for the RIFT walk, owner 0x2008 in Multitone's registry. It ships in the waverid lamp, not in the base.

## digihealth (GPL-2.0-or-later)

<https://github.com/irpina/digihealth> -- irpina.

The USB SysEx probe's design: the read-only HELLO / STATS / PEEK protocol, the
8-in-7 packing, the SysEx-router hook, the render timing and the Windows MIDI
port. Adapted for the Digitone II 1.11 in `csrc/usbprobe/`,
`src/dnfw/mods/usbprobe.py`, `scripts/{build,gen,emu}_usbprobe*.py`,
`tools/dn2probe.py`, `tools/winmidi.py` and the live view (`tools/dn2live*`,
`tools/dn2poll.py`, `tools/dn2port.py`, `tools/dn2stats.py`, `tools/dn2log.py`).
Every DN2 address was found again on DN2 1.11 (`docs/guides/tools/usbprobe.md`); none is
digihealth's. Each derived file names this origin in its header.

digihealth is licensed GPL-2.0-or-later (irpina/digihealth `72f0183`). It is used
here under GPL-3.0, which section 13 of the AGPL-3.0 allows to be combined with
this project. Those parts remain under the GPL-3.0's terms.

> Copyright (C) 2026 irpina and contributors

## Digiwerk / dn2-cfw (GPL-2.0-or-later): CMP3, the Turing-machine arp, the Deja vu LFO waves

<https://github.com/naturarum/dn2-cfw> (`2559cc2`) and its elekloader fork's `dn2-1.12` branch
(`examples/arp-modes-dn2` 0.3, `examples/lfo-dejavu-dn2` 0.2) -- naturarum and contributors.

- **CMP3**, the 3-band master compressor (`fx/mbcomp.c`, `fx/fxmath.h`, `notes/T6.4-compressor-map-and-plan.md`):
  ported as our own DSL program in `src/dnfw/cmp3/` (`docs/design/effects/cmp3.md` lists where it differs);
  `scripts/sharc_cmp3_step.py`, `test/test_cmp3.py`.
- **TM** (the arp's Turing Machine loop of notes, after Tom Whitwell's Turing Machine) and the **Deja vu** waves
  (DV-F, DV-T, seven scales, KEY: loops in the spirit of Emilie Gillet's Marbles, no code of it, with the behaviour
  and names of Kari Gardarsson's Digitakt II "Musical WAVE / Deja Vu"; its KEYBOARD SETUP reading after research
  findings of dn2_firmware_explore; the Deja vu idea after Bezronczek's for the Syntakt): ported in 2.2.0
  from arp-modes-dn2 0.4 and lfo-dejavu-dn2 0.2 and linked from `csrc/dwmods/` (a first, unlinked port in
  `csrc/digiwerk/` was removed) (`docs/design/modulation/dejavu-tm.md`). Digiwerk's two
  files, unchanged, are test fixtures (`test/fixtures/digiwerk/`, GPL-2.0-or-later, their own headers kept).

dn2-cfw is licensed GPL-2.0-or-later. It is used here under GPL-3.0, which section 13 of the AGPL-3.0 allows to be
combined with this project. Those parts remain under the GPL-3.0's terms; each derived file says so in its header.

> Copyright (C) 2026 naturarum and contributors

## selache's selas (GPL-3.0), a build tool

<https://github.com/js216/selache> -- Jakob Kastelic. Its SHARC+ assembler, selas, assembles our
SHARC sources (`scripts/gen_waverider_sharc.py`); it is a tool, and nothing of it is copied into
the firmware (an assembler's output is not a work derived from the assembler). Nothing of selas is
served by the builder page: the page builds from the already assembled sources.

> selache. Copyright (c) 2026 Jakob Kastelic. Licensed under the GNU General Public License,
> version 3.

## The MIT License

They all carry the same terms:

> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in
> all copies or substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

## Not third-party, and not bundled

**Elektron firmware.** This repository contains none, and never will. `dnfw`
operates on an OS file you obtain yourself from Elektron. No key is stored
here either: the Digitone II signing key is recomputed at run time from
material inside the image you supply, and accepted only when it reproduces that
image's own digest.

**DNX**, the sibling project this one depends on for Digitone data formats,
shares no code with it. It is referenced, not incorporated.

**ems-octakit** (<https://github.com/emuyia/ems-octakit>) ships **no licence**,
so none of its code is used. It was read only for architecture — the idea of
assembling real `.S` with the GNU toolchain into linker-placed caves — and that
general technique, not its expression, informs `src/dnfw/patch/assemble.py`.

---

## arpscale and degreetranspose (w-winter, via dn2_firmware_explore)

<https://github.com/angellinares/dn2_firmware_explore> (AGPL-3.0, the project this one was forked
from), pull requests #212, #214 and #278 by [w-winter](https://github.com/w-winter). v0.70 applies
their 1.11 specs (`src/dnfw/mods/arpscale_code.json`, `src/dnfw/mods/degreetranspose_code.json`,
byte for byte, upstream commit 5923e1b) through `src/dnfw/mods/inkey.py`; the scripts that
assembled them are in `scripts/upstream_inkey/`, unchanged. Same licence as this project.

---

## Pull requests to this repository

Contributions made here under this repository's licence, credited where they are used:

- **Ericxgao**, [#6](https://github.com/De-Pattern/dn2mk2-firmware/pull/6): the one-scan
  slide/record lock lookup and idle PERFORM and tuning paths (v0.79); live recording's step
  clear in one setter call (v0.96, `docs/record-clear.md`).

---

## The Wishes app and plugin (`app/`)

- **Overwitch** (<https://github.com/dagargo/overwitch>): the layout of Overbridge 2's audio blocks, ported to `app/crates/obusb/src/audio.rs`;
  its MIT notice is at the top of that file.
- **nice-plug** (ISC), **baseview** and **egui-baseview** (MIT or Apache-2.0): patched copies in `app/crates/dn2plug/third_party/`, every change
  marked "DN2 patch".
- **clap-wrapper** (<https://github.com/free-audio/clap-wrapper>, MIT): makes the Audio Unit; fetched when that is built.
- **egui** and the other Rust libraries (MIT, Apache-2.0, Zlib, ISC, BSD and similar): each package carries their list and texts in
  `Licences.txt` (`app/crates/dn2plug/xtask/src/licences.rs`).
