# Stereo samples: the ColdFire and the import side

2026-12-24. A stereo file is sent, stored, loaded into a project and shown as stereo. Playing it is the DSP's part (the
reader and the voice chain, `docs/design/dsp-load/voice-chain.md` section 11), built apart. Everything here sits behind
one build switch, **on by default since 2026-12-25** (for 2.1). Off, the compiled ColdFire code has none of it, and a stereo sample is refused.

    DN2_STEREO=0 python3 scripts/gen_waverider_code.py      (a tree without it; the DSP's code too: voice-chain.md)

The switch is `pages.stereo_on()`; the C sees `STEREO` 0 or 1. `waverider_code.json` says `"stereo": true` when it was generated
on, and a build whose switch disagrees stops with an error.

## The format

Format 2 (`FMT_I16S`; `FMT_ST` in the C): one 32-bit word a frame, left int16 low, right int16 high. Everything counted in
frames stays in frames (start, end, loop, slices). The number is in byte 12 of a library entry and in the low byte of word 3
of a pool entry. It is the format of De-Pattern/dn2mk2-firmware's stereo branch (`stab/stereo-v116`) and of its app TRANSMIT.

One helper, `csrc/sampler/frame.h`: `FRAME_BYTES(fmt)` (float 4, int16 mono 2, stereo 4) and `IS_ST(fmt)`. A lamp's file
(`LIB_LAMP_FMT` 0x4C, in the same byte, library only) is 1 byte a "frame" and is tested before it.

**Memory:** twice mono. The project pool's 368 MB hold about 33 minutes of stereo at 48 kHz.

## The question a computer asks

As TRANSMIT does: BEGIN with 2 frames, format 2, name `STEREO?`; WRITE 8 zero bytes at 0. A stereo firmware accepts the 8
bytes; one that counts 2 bytes a frame refuses. Then the asker ends it with a check that cannot match: no entry is written.
Our manager and `tools/dn2samples.py` ask the same. A BEGIN makes the library if the +Drive has none, so on such a DN2 they look at
the length of LIST's reply instead: with the switch on it carries the four formats after the 128 bytes every page reads (DIR
the five formats after its 84), which also gives the sizes shown.

## Every place that depends on the format

| Place | With the switch on |
|---|---|
| `lib.c` w_begin | 4 bytes a frame; a format that is none of ours is refused; the identity hashed with two channels |
| `lib.c` LIST, `link.c` DIR | the formats after the reply's old end |
| `link.c` load to project, samples coming back, slices saved, pool room, trim, slot range | `FRAME_BYTES` |
| `pools.c` | `FRAME_BYTES`; the match by length and format keeps a stereo and a mono sample apart |
| `recall/samples.c`, `recall/pool.c` | `FRAME_BYTES` (Total Recall's sample extents) |
| `link.c` waveform (overview, slice analysis) | the louder side of each frame |
| `slice.c` slice editor | draws the louder side; the snap to a zero crossing looks at the mix |
| previews: +DRIVE, slot, slice | a mono mix, (left + right) / 2, made while it is copied; the DSP's player is unchanged. At most 10 s, as the library's |
| `smp_page.c` | `ST` beside the name in both browser stores and the SAMP list, and on the sample machine's page 2 |
| `pages.py` | the C code's room 8 KB larger, taken from the Machinedrum graphics' room (6.8 of 32 KB used), which move up 8 KB |

Trim moves whole frames. Normalising works on int16 values, so one gain serves both sides.

**Stay mono:** the recorder's takes and what works on them (`rectrig.c`, the record path of `link.c`, TRIM's preview, the recordings'
way into the library) and STRETCH. To make them stereo: `rectrig.c`'s and `smp_rec_place`'s `* 2` byte counts, the
recorder's own capture on the DSP, the format in a take's entry, and for STRETCH a reader and a second overlap buffer for the right side.

**Later playback** (the User): a mono sample is computed once and becomes left and right only at the pan; only a voice
playing a stereo sample has a second side. Nothing here stands in the way: the entry's format says which one a voice has.

## A stereo sample on a firmware without this

- **Sent to it:** refused at the first WRITE past 2 bytes a frame.
- **In the +Drive library:** safe. The entry holds its own sector count, so its room is kept. LOAD TO PROJECT copies half of its
  bytes; its preview is noise.
- **In a project's pool:** silent (the DSP refuses a format above 1). Its room is counted as half, so a new sample may be put over its
  second half. Back on a stereo firmware its check fails: it is loaded again, whole, from the library if it came from there;
  if it was sent straight into the project, it is emptied.

So a project with stereo samples belongs on a stereo firmware.

## Identity

The standard (Multitone's `spec/sample-identity.md`) covers two channels. The import's own identity is in this repository. The
background one, the sidecar and USED IN are the kit's (`third_party/multitone/kit/csrc/mtdata/ids.c`), with `MT_IDS_STEREO` (set by
`cpage.py` in a stereo build): the submodule's pin has it since 2026-12-25 (Multitone bbb8e39). That commit has to be on GitHub
before `main` is pushed.

## Checks

- `scripts/emu_stereo.py`, the `stereo` scenario of `emu_waverider_menu.py` (link16): the compiled code, both settings.
- `scripts/emu_pools.py` with `POOLS_STEREO=1`: projects saved, switched and loaded with stereo library samples beside mono ones.
- `test/test_stereo_import.py`, `test/test_sampler.py`, `test/test_linkread.py`; Multitone's `test/test_web_stereo.py`.

## The switch

The switches (`dnfw.switches`): the generated `waverider_code.json` says `"stereo": true`, and the generators, the build
and every gate step take it from there, without the variable. `DN2_STEREO=0` with `scripts/gen_waverider_code.py` turns the tree off, `1` on again. A build whose variable says other than the tree is refused.
The gate follows the tree: the graphics' place (`pages.MDUI_LOAD`), and two steps, `stereo` (`scripts/emu_stereo.py`; in a tree
without stereo samples, that the question is refused) and `pools`, which then runs with stereo library samples.

## Before a stereo build ships

- The DSP's entry check has to accept format 2.
- **The Multitone pin.** The commits below exist only in local clones (Multitone branches `claude/stereo-samples`, the kit's
  identities and the manager, and `claude/stereo-samples-fix`, the question to a full library). With the pin as it is, a stereo
  build works, but a stereo sample has no identity (backups and "Used in" do not know it), and the manager mixes stereo files down
  to mono. Moving it: merge both branches in `third_party/multitone`; push that commit to Multitone's GitHub (a pin nobody
  can fetch breaks every fresh clone and the site's workflow); `git add third_party/multitone` here; generate the code again
  (`kit/csrc/mtdata/ids.c` is compiled into the C chunk; without stereo it gives the same bytes); then the steps `code-fresh`,
  `stereo`, `pools` and `sidecar`'s own (`wsidecar`).

The old bench snapshot (`ui800M-v014`) held an address of its own build in a saved register; a stereo build resumed from it
wrote once to 0x807e1169 while warming up. `scripts/emu_modulation.py` (`resume_ui`) moves that address now. The firmware makes no
such write: neither a boot from reset nor a snapshot of another build shows it.
