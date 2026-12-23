# Third-party notices

`dn_firmware` is licensed under the [GNU AGPL-3.0-or-later](LICENSE). Parts of
it are derived from the projects below. Most are MIT-licensed, which permits their
incorporation into an AGPL work provided their copyright and permission notices
travel with it; digihealth is GPL-2.0-or-later, used under GPL-3.0. Those notices are reproduced here.

What was taken from each is set out in `docs/references.md`, and every module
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
`docs/mainos-image.md` rest on, including the measurement that radare2's m68k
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

## digihealth (GPL-2.0-or-later)

<https://github.com/irpina/digihealth> -- irpina.

The USB SysEx probe's design: the read-only HELLO / STATS / PEEK protocol, the
8-in-7 packing, the SysEx-router hook, the render timing and the Windows MIDI
port. Adapted for the Digitone II 1.11 in `csrc/usbprobe/`,
`src/dnfw/mods/usbprobe.py`, `scripts/{build,gen,emu}_usbprobe*.py`,
`tools/dn2probe.py`, `tools/winmidi.py` and the live view (`tools/dn2live*`,
`tools/dn2poll.py`, `tools/dn2port.py`, `tools/dn2stats.py`, `tools/dn2log.py`).
Every DN2 address was found again on DN2 1.11 (`docs/usbprobe.md`); none is
digihealth's. Each derived file names this origin in its header.

digihealth is licensed GPL-2.0-or-later (irpina/digihealth `72f0183`). It is used
here under GPL-3.0, which section 13 of the AGPL-3.0 allows to be combined with
this project. Those parts remain under the GPL-3.0's terms.

> Copyright (C) 2026 irpina and contributors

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

## Salamander Grand Piano V3 (Alexander Holm), in VESSEL

<https://archive.org/details/SalamanderGrandPianoV3>, by Alexander Holm, **CC-BY 3.0**
(<https://creativecommons.org/licenses/by/3.0/>). VESSEL's ATCK and HAMR (RIFT v0.42) play the first
250 ms of three of its notes, resampled to 16 kHz and stored mu-law in `src/dnfw/vessel/bank.json`
(made by `scripts/vessel/gen_bank.py`). Changes: cut to 250 ms, resampled, mu-law encoded. Credited
in the manual's VESSEL section too.

## MnM FX and Routing Fork

<https://github.com/marky1389/mnm-fx-and-routing-fork> — kittito (marky1389), an AGPL-3.0 fork of the DN2 mk2 mod.

CHORUS (RIFT v0.33) is his port of the Monomachine's chorus (`src/dnfw/mfx2/chorus.py`, `src/dnfw/chorus/`).
Track routing (RIFT v0.44) takes his ROUTE AUDIO TO screen and record from his v0.640..v0.642 (fork commit
93ed88f): `csrc/waverider/route.c`, `route_layout.h` and `route_hooks.S` (renamed `ro_*`; his per-pattern
routes, their undo hooks and his FX-page shortcuts left out), the tuning record's routes (`csrc/sampler/tune.c`),
the link's send (`csrc/sampler/link.c`), `scripts/emu_route_screen.py` and `test/test_route_layout.py`. The DSP's
part (`src/dnfw/route/`) is RIFT's own, after his rule that a routed track keeps its sends.

## dn2-wishes (w0ts): ANALOG 2's filters, from Optimist

<https://github.com/w0ts/dn2-wishes> — w0ts, an AGPL-3.0 fork of the DN2 mk2 mod (commit aa3ace5).

RIFT v0.45's five filter types (SVF2, LADR, OTA, DIOD, MS20) are its ANALOG 2 filter machines:
`src/dnfw/a2filters/` is its `src/dnfw/engines/analog2/filters/` (models, ref, sched, its DSL, the pass's
program and run-mode model) and the one exp2 leaf of its `dnfw.fdn8`, with `test/test_a2f_slots.py`,
`test/test_a2f_long.py` and the runner step after its `scripts/sharc_a2f_step.py`. Changed for RIFT: filter
types 6..10 (its 7..11), 48 kHz (its 44.1), the pass a subroutine of FASCIA's walk in L1, every model admitted
against the frame, the names through RIFT's FLTR page mechanism (`dnfw.glass`). Each module keeps its SPDX line.

The models are ported from **Optimist** (w0ts's synth firmware, GPL-3.0-only): firmware/src/engines/analog/
a2_models.c and the SVF of eng_analog2.c (eng_analog.c: Copyright (C) 2026 Leo Kuroshita (@kurogedelic),
Hügelton Instruments). GPL-3.0-only code combined with this AGPL-3.0 work, as GPL-3.0 section 13 allows.

## airwindows Tape and ClipSoftly (RIFT v0.56: MSTR DRIVE TAPE)

MSTR DRIVE TAPE (`dnfw.sampler.tape`, `dnfw.sampler.program.mtape`) is airwindows' Tape into airwindows' ClipSoftly
by Chris Johnson (https://github.com/airwindows/airwindows, plugins/LinuxVST/src/Tape and ClipSoftly), ported sample
for sample at 48 kHz, MIT licence (the notice as under Longhand below, Copyright (c) 2016 airwindows). RIFT's version
holds sin's argument to ±π/2, leaves out ClipSoftly's one sample of latency and the dither, and runs both on the master
overdrive knob (Tape's Slam 0..+6 dB, ClipSoftly's input 0..+3 dB; Bump 0.5). One knob for both was a tester's idea.

## airwindows Longhand (RIFT v0.53: MSTR DRIVE LONGHAND)

The MASTER DRIVE curve, `y = sin(x · A² · 7.72)`, is airwindows' Longhand by Chris Johnson
(https://github.com/airwindows/airwindows, plugins/WinVST/Longhand), MIT licence:

> Copyright (c) 2018 Chris Johnson
>
> Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
> documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
> rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
> permit persons to whom the Software is furnished to do so, subject to the following conditions: The above copyright
> notice and this permission notice shall be included in all copies or substantial portions of the Software.
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.

RIFT's version runs it over A 0.36 to 0.50 on the master overdrive knob, faded in from v0.51's clip over its first 16 steps, and holds its argument to ±π/2, so the sine never folds back.
