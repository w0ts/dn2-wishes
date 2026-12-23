# Presets

Digitone II sounds (`.dn2pst`) for the machines this firmware adds, made with this repository's own tools: an INIT
and a set of sounds for each machine of ours and for RIFT's ten, and an INIT for each of the other machines. Download them all, or one
set, as a zip from the [presets page](https://w0ts.github.io/dn2-wishes/presets.html) (sizes and sha256 there), or
take single files from the folders below.

<!-- sets: presets_sync.py writes this table -->
| folder | sounds | what |
|---|---|---|
| [`AN2/`](AN2/) | 33 | ANALOG 2 (type 51): an INIT and sounds after Optimist's factory presets; AN2 25..32: Optimist's eight JUNO presets remade on ANALOG 2 while JUNO was out (2026-11-30 .. 2026-12-04). Since 2026-12-20 ANALOG 2 has no filter of its own: these sounds play without the filter they were made with (not remade yet) |
| [`DRN/`](DRN/) | 10 | DRONE (type 52): an INIT and sounds after Optimist's factory presets |
| [`JUN/`](JUN/) | 8 | JUNO (type 57 since 2026-12-04; 50 is retired): the Juno-106 voice, an INIT and sounds after Optimist's JUNO presets |
| [`SPH/`](SPH/) | 15 | SOPHIE (type 53): an INIT and drum sounds after Schwung Sophie's factory kit |
| [`303/`](303/) | 5 | TB-303 (type 54): an INIT and acid sounds after Optimist's ACID presets |
| [`PLT/`](PLT/) | 7 | PLAITS (type 55): an INIT and sounds after Optimist's PLAITS presets |
| [`DRM/`](DRM/) | 84 | DRUM (type 56): KICK, SNARE, CLOSED and OPEN HAT, TOM, CLAP, RIDE and CRASH sounds (TYPE on page 1 H), named by kind (BD SD CH OH TOM CP RD CR); a name ending +DS, +FZ, +FD or +TP wants the DIST, FUZZ, FOLD or TAPE insert on its track (the project's, not the sound's) |
| [`MD/`](MD/) | 14 | MACHINEDRUM (type 5, PERC): an INIT and drum sounds of the Machinedrum models |
| [`MNM/`](MNM/) | 15 | MONOMACHINE (type 6): an INIT and sounds of each engine (SID, WAVE, DDRW, DENS, VO-6) |
| [`RIFT/`](RIFT/) | 89 | RIFT's ten machines by De-Pattern (types 36 to 44 and 47; Wishes 2.0 with RIFT's lamps): an INIT and sounds each of FASCIA (FSC), ORGAN (ORG), SILT (SLT), LIGATURE (LIG), JUNCTION (JNC), CONTOUR (CTR), SPALL (SPL), STRATA (STA), CHORUS (CHR) and CONTACT (CNT); FASCIA's and LIGATURE's after De-Pattern's own patches, AGPL-3.0 (RIFT/LICENSE) |
| [`DIGIKIT/`](DIGIKIT/) | 28 | digikit's PD, ANALOG and BD by fadedlimes and PLUCK by digikit (wide machines of the digikit lamp, 0x2005: Wishes 2.0 with the digikit lamp): an INIT and sounds each, PD, ANA, BD and PLK; AGPL-3.0 (DIGIKIT/LICENSE). Each file carries its machine in a Wishes record (wishes.bin), which Transfer does not send |
| [`TERRAIN/`](TERRAIN/) | 8 | TERRAIN by em, from terrain-dn2 (the terrain lamp's wide machine, 0x2006: Wishes 2.0 with the terrain lamp): an INIT and sounds; AGPL-3.0 (TERRAIN/LICENSE). Each file carries its machine in a Wishes record (wishes.bin), which Transfer does not send |
| [`INIT/`](INIT/) | 14 | an INIT sound for each machine that is not ours: Elektron's FM TONE, WAVETONE, FM DRUM, SWARMER; upstream's ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, FLEX and FM+ STAT / PAR / DYN |
<!-- /sets -->

## Which firmware they need

Our machines are machine types 51 and up (ANALOG 2 51, DRONE 52, SOPHIE 53, TB-303 54, PLAITS 55, DRUM 56, JUNO 57;
`docs/design/machines/machine-types.md`), plus MACHINEDRUM (5) and MONOMACHINE (6). A sound stores its machine by
that number. On stock firmware, a sound of one of our machines loads as another machine or as a silent one. The INIT set's sounds are for
machines that are not ours (Elektron's and upstream's); they are made for this firmware too and tested only on it.

JUNO is back, on machine type 57 (2026-12-04). Its old type 50 stays retired: a sound saved on 50 loads silent
(no conversion). The JUNO set (`JUN/`) holds Optimist's eight JUNO presets again, stored on type 57: they need a
Wishes build made since 2026-12-04 with the builder's JUNO part. Between 2026-11-30 and 2026-12-04 these eight were
remade as ANALOG 2 sounds; those stay in the ANALOG 2 set (AN2 25..32, `docs/design/machines/juno-to-a2-study.md`),
and six of them (AN2 26..31) play the Juno's filter and its envelope on the FLTR page as the A2 OTA filter machine,
so they need a build with the builder's A2 OTA part (on by default).

## The RIFT set

Sounds for RIFT's ten machines, by De-Pattern ([DN2-Rift](https://github.com/De-Pattern/DN2-Rift), AGPL-3.0). The set
is offered under the same licence: `RIFT/LICENSE` and `RIFT/NOTICE.txt` go with it, in the folder and in the zips.
They were made and measured with RIFT's own model of each machine; nobody has listened to them yet.

**What they need:** a Wishes 2.0 build with RIFT's lamps. The machines are types 36 to 44 and 47: FASCIA 36, ORGAN 37,
SILT 38, LIGATURE 39, JUNCTION 40, CONTOUR 41, SPALL 42, CONTACT 43, CHORUS 44, STRATA 47. Elsewhere, checked in the
emulator:

- Wishes 2.0 without the lamp: the sound keeps its machine and its values, the track shows `?` and the machine's name.
  With the lamp in, it plays.
- Wishes 1.1.1: the same, but the track shows `---`.
- Stock 1.12: the track becomes FM TONE.

**How many play at once.** These machines need much of the sound processor. In a new project about 133,000 cycles of
a block are free. Every sound of the set asks for less than that, so each plays alone; the heaviest FASCIA sounds
leave no room for a second one beside them (BEND DRUMS, BOWED STRNG, DROPLET VIB, SNARE WIRES and WATER GLASS ask for
about 130,000).

**CHORUS and CONTACT** make no sound of their own: they play another track. These sounds have SRC = T1, so load them on
any track but T1, put something on T1, and place a note on their own track: they sound while that note is held. For
another source, turn SRC.

**FASCIA: whose sounds.** Its 31 sounds are the patches of De-Pattern's [rift-norns](https://github.com/De-Pattern/rift-norns)
(AGPL-3.0); INIT is its `init`. Envelope, level, sends and octave around them are ours. Upstream's `init`
and `vibraphone` have the same settings: VIBRAPHONE differs by the tremolo we gave it. These settings of the patches were
changed:

| sounds | change | why |
|---|---|---|
| PLASTICINE, STEEL PAN, THUMP TOM, SNARE WIRES, COL LEGNO | the second body off (BODB; it was MEMB, PLATE, BELL, PLATE, STRING) | with it they asked for 160,875 to 187,125 cycles and would stay silent in a new project |
| TRADE BELL | the second body BELL -> TUBE | 136,875 cycles; still two bodies that trade their energy, but the sound is clearly another one |
| BEND DRUMS | the second body MEMB -> TUBE, LPG 40 -> 0, DAMP 65 -> 40, MIX 30 -> 64 | 166,375 cycles; still two bodies; rings longer, to be as loud as the others |
| SNARE WIRES, BEND DRUMS, DROPLET VIB | DUST 20 -> 0 | 1,375 cycles less |
| TUBULARBELL 28, WIND CHIMES 44, MARIMBA 44, PLONK SKIN 112, PLASTICINE 112, GLASS BOWL 20, KALIMBA 90, STEEL PAN 70, BELL TOWER 16, GONG MORPH 34, TABLA 100, TUNED KICK 100, TZFM CLANK 34, SNAP PERC 118, TICK GLASS 44, THUMP TOM 70, SNARE WIRES 116, SITAR 32, COL LEGNO 80, SWELL VIBE 34, WATER GLASS 44 | CHAR up to this value | the patch was much quieter than the others; CHAR drives it harder |

**LIGATURE** has De-Pattern's 13 factory patches, one a sound (PATCH picks it), under their names. **JUNCTION** has two
sounds for each of its six drums (BD SD CH/OH CP CY TOM). These and all of ORGAN, SILT, CONTOUR, SPALL, STRATA, CHORUS and
CONTACT are ours, except each INIT, which is the machine's own start.

## The DIGIKIT and TERRAIN sets

Sounds for digikit's PD, ANALOG, BD and PLUCK ([digikit](https://github.com/ElekLabs/digikit)) and for TERRAIN
([terrain-dn2](https://github.com/ycmdynp9vw-coder/terrain-dn2)), both AGPL-3.0: each folder's `LICENSE` and `NOTICE.txt`
go with it. They are ours, an INIT and six or seven sounds per machine, each rendered on the bench with the machine's
own code (not silent, not clipped, none like another); nobody has listened to them yet.

**What they need:** a Wishes 2.0 build with the digikit lamp (machines 0x2005:0 to 3) or the terrain lamp (0x2006:0).
These are wide machines: the sound names its machine in a Wishes record, `wishes.bin` inside the file, and Elektron
Transfer does not send it. After Transfer, send the same files with `python scripts/wish_pst.py send FILES` (a Wishes
build over USB); without the record the sound loads as "?" and stays silent.

## How to load them

1. Unzip the download.
2. Open **Elektron Transfer** with the Digitone II connected over USB.
3. Send the `.dn2pst` files to a bank of the Digitone II's +Drive presets (a free bank keeps your own sounds apart).
4. On the Digitone II, load one onto a track as any other preset.

Back up your +Drive with Transfer first, as before any change.

## How they are refreshed

The presets are made in a folder outside the repository. `scripts/presets_sync.py FOLDER` checks every file in it
for anything private (only Elektron's own fields, no +Drive slot, no text but the sound's name, the machine one of
the set's types, only INITs of machines that are not ours) and, when all pass, copies the new and changed ones into
their set's folder here and rewrites the table above; one failing file and nothing is copied. A new machine of ours
is one row in its `SETS`. `scripts/presets_sync.py --check` checks this folder (the tests run it).
`scripts/presets_zip.py OUTDIR` makes the downloads, byte for byte the same from the same files;
`scripts/make_site.sh` runs it for the presets page.
