# DN2 WISHES — CHANGELOG — Digitone II (all builds are based on OS 1.12)

## Wishes 2.1.0 test build 264ba097 (26 Dec 2026; test build, slot 6 of the User's DN2)

- **File:** `DN2wishes_v2.1.0_12-26_264ba097_TEST.syx`, SHA-256 `2bf2af0c409ea2352524116710162f8e692088561f10b02e3aaa598ae18bf42c`;
  main 69ab1576 with VERSION 2.1.0 (branch claude/v210); the 11 release lamps of main cb0cf046 (byte for byte the same).
- **Checks:** the guest quick checks: preflight 28 of 28, boot from reset (sandbox).
- **On the DN2 (26 Dec night, release tests 1-8 of releases/v2.1.0.md):** 3 PASS (15.3 MB in 33.7 s after a software
  restart), 6 PASS (SILT* MAX 8, steady star), 7 PASS (MACHINEDRUM EFM-SD keeps 16 voices struck again; the guard
  skipped one voice for time in 2 of 3 runs, other tracks differed from the count's), 8 PASS (VOICES 4 -> 1 -> 4);
  1, 4, 5 partly (lamps all accepted, notes reach every track, ST sample on the stereo path; no audio: Fades held the
  DN2's audio), 2 not run.
- **Not in it:** the inserts' speed-ups (claude/abcfast).

## Wishes 2.1.0 (27 Dec 2026; release; branch release/2.1.0 6b68b858, build commit 177b2f96)

- **File:** `DN2wishes_v2.1.0_12-27_177b2f96.syx`, SHA-256 `1918ca996b960992360f8d3123f94c73c0fcf34f3051906032e594d3adde61a7`,
  published as `builds/v2.1.0/DN2mod_v2.1.0_OS1.12.syx`; the builder page's `wishes/v2.1.0` (code zip 5a2b9d5a) with this release's 11 lamps,
  lamp ABI 1.1, lamp version 1.1.0: WISHES SYNTH, WISHES FX, WISHES INS, DN2MK2 SMP+, FM+*, MACHINEDRUM, RIFT, RIFT*,
  RIFT* 2, DIGIKIT, TERRAIN (no FM+ lamp without the star: every FM+ machine has it).
- **What it adds, since 2.0.0** (each part has its own entry below):
  - **Stereo samples** on ONESHOT, WERP, STRETCH, REPITCH, SLICE and GRID, through our voice chain (`DN2_CHAIN`,
    `DN2_STEREO` on): 16 stereo voices at 72.9 % of the DSP (DN2); the right side costs 4.7 to 7.3 % at 16 voices (DN2).
  - **Faster machines, bit exact:** nine of RIFT's ten machines; SOPHIE; PLAITS ADD, SD, MDAL; DRUM's metal; FM+'s
    decimator pairs; VO-6 (pulse table in L2); MACHINEDRUM EFM-CB and the regs+pair step; DRONE's two ears in one
    pass; the sample reader; FILTER 2 in pairs; the five savings on Elektron's machines (`DN2_STOCKOPT`: WAVETONE,
    FM TONE, SWARMER, FM DRUM). DN2 bench, 2.0.0 against 2.1.0-rc2 (25 Dec,
    guard on, one track alone): LIGATURE 3 -> 13 voices, ORGAN 5 -> 12, STRATA 2 -> 10, CONTOUR 9 -> 14, PLAITS SD 7 -> 16,
    SOPHIE BOOM 3 -> 16, VO-6 12 -> 15. The final build was not benched again on the DN2.
  - **The voice guard retuned from DN2 measurements** (claude/guard21, f46b7c82): RIFT's asks from the DN2's strike and
    held costs with a 15 % margin (ORGAN 80k -> 32k, SILT 109k -> 81k, LIGATURE / CONTOUR / STRATA to the 30k floor,
    JUNCTION about 60 % less a drum, FASCIA 106.5k -> 83.7k); the guard-off limits measured on the DN2
    (25 Dec, up to the first missed frame); the worst settings kept (`src/dnfw/load/worst_settings.json`).
    The second search (claude/guard7): the dearest settings of PLAITS MDAL, SOPHIE STAK / KICK, VO-6 and MD TRX-S2, EFM-SD, EFM-CB.
  - **Machines that play 16 voices, and the star:** from the DN2 counts in `src/dnfw/load/voices.csv` (the lists in
    releases/v2.1.0.md and FIRMWARE.md are generated from it; MACHINE SEL's star and MAX, the overviews' star, the
    lamps' split, the app and the no-glitch page all read it). FILTER 2's star follows its row: every type played 16
    on the DN2 at its worst corner, so no type has a star.
  - **Added 26 Dec, each measured on the DN2:** PLUCK plays 16 (its note clears only the unwritten range, bit exact);
    SOPHIE KICK and STAK play 16 (five bit-exact cuts; the SOPHIE unit outgrew its 4 KB, 16 units moved, every lamp
    repacked); MACHINEDRUM keeps its voices when struck again into its own release tails (the ColdFire voice budget
    no longer releases held notes for a note that takes a tail's slot; held strikes as before); the 12 MD models at
    init counted (14 to 16, EFM-CB 12, EFM-RS 10, EFM-CY 5); the one-voice rule from one list (MACHINEDRUM,
    MONOMACHINE, SLICE, the FM+, DRONE, SOPHIE, TB-303, PLAITS, DRUM; RIFT, the wide machines, ANALOG and JUNO keep
    the track's VOICES; gate step voices1 asks every type); the overview blink capped at the DN2 count; a lamp file
    that does not read back is read again, LAMPS NOT LOADED when the DSP refused the library (issue 10). The
    inserts' speed-ups (claude/abcfast, bit exact): 420 to 584 instructions a voice less in the SHARC runner (FUZZ 3,655 -> 3,139, SUB 4,647 -> 4,063, FILT 2,335 -> 1,916); their costs measured on the DN2 (fx_costs.json).
  - **The 16-voice star in the SYN and FILTER overviews** (claude/ovstar): steady when the machine cannot play 16 voices
    at its init sound, blinking when this track's settings cannot fit 16 now; the lamp lists show it too.
  - **Lamps split by the star:** RIFT (CONTOUR, SPALL, ORGAN, STRATA, CONTACT, CHORUS, LIGATURE), RIFT* (SILT, JUNCTION) and RIFT* 2 (FASCIA); FM+* (FM+ PAR, STAT, DYN; no FM+ lamp without the star); each release lamp's info names
    its starred machines.
  - **The sample engines as a lamp, DN2MK2 SMP+** (claude/englamp): ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE and
    FLEX leave the base (u_dt2); the recorder, the link, the pool, FLEX's takes and the guard stay in it. Without the lamp
    the seven types leave MACHINE SEL and sample tracks are silent; when it does not fit it is refused like any lamp
    (POOL FULL). Placed from the last block back, the tables' room as its fallback. The builder page ticks it, with a
    warning line when unticked.
  - **Loading at power-on 1.73x faster** (claude/load21b): 15.3 MB in 37 s instead of 63 s (rc2), measured on the DN2;
    the loader sends a chunk ahead; the slice analysis and LOAD TO PROJECT's copy do more a pass (not timed on the DN2).
  - **The stored analysis (DN2Y):** each library sample's overview, fine waveform (1,024 columns) and first 128
    transients, made once on its first load and kept on the +Drive; made only on the DN2, never from a computer; records
    of no sample swept once a boot; ERASE THIS FIRMWARE'S DATA clears them. Gate step `peaks`.
  - **Lamp ABI 1.1** (FILTER 2's stereo imports, PERC's exp2 table, PLAITS' and DRUM's SIMD scratch as pointers): a lamp
    loads only on a base of exactly its ABI; another ABI's lamp is skipped quietly (state 11, "for another Wishes
    version"), no error; an install replaces only the same id and ABI. Lamp version = ABI + build: 1.1.0.
  - **The Lamps page** (Multitone f60ee29): Version and Lamp ABI columns, groups per Wishes version, "Add this release's
    lamps"; the manager shows each lamp's machines, installed and before install.
  - **Fast sample transfer** (USB TRANSFER, 5 to 7 MB/s against 0.16 by MIDI, DN2), RENAME, USED IN, 224 folders.
  - **STRETCH's ALGO** on knob C: SMOOTH, BEATS, PADS; its name once on both screens.
  - **FILTER 2's ATK works with DEL 0** (fc91eb91).
  - 2.0.1's two fixes (RESTART kept while busy, the newest lamp of an id replaces the older); upstream v1.16 (VO-6's late
    consonants); the voice chain's combs 0x8200 apart; DN2_PARK on; the JANK row only with a menu host.
- **Not in 2.1:** FASCIA's tables copied into L2 (fix 5b, reverted: no gain on the DN2 for 2,808 B of L2); CONTOUR on
  an L1 copy (no gain on the DN2, dropped).
- **Checks:** the full `ship_gate.py` on release/2.1.0, CLEARED TO FLASH 27 Dec 2026 17:11 UTC: 252 gates (248 PASS, 288
  reuse records), one known issue (the feature step `flexlag`). The first full run failed only at the DSP memory map's
  last step (the 2.1 objects' shared words and new memory were not yet declared); the review declared them
  (docs/memmap.json, docs/memmap-footprint.json; no clash found; on main the per-image check scripts/memmap_pools.py),
  the 23 stale memory-map parts were run again, and the second full run cleared (56 min). Before it, 13 tests that no
  longer matched the code were fixed (tests only; no firmware change).
- **On the DN2:** installed into slot 6 with the 11 release lamps (27 Dec): it boots, all 11 lamps accepted (51 DSP
  units, no lamp refused). The 26 Dec test build's release tests: see its entry above.
- **Known issues:** a FLEX take plays back 3.7 ms early (the gate allows 3 ms; as 2.0.0); FASCIA's heaviest sounds 2 or
  3 voices (guard off, DN2); MACHINE NOT SAVED; the system meter at 100 % CPU; the Windows app and plugin unsigned, fast
  transfer untested on Windows.

## Projects made with dn2mk2 (26 Dec 2026; for 2.1, not released)

- **Fixed: the first power-on with Wishes erased data of dn2mk2's projects:** every project's microtuning and its sample lists of banks
  B to D. They stay now. A +Drive already started with Wishes 2.0.1 or older has lost them.
- **SID 6581, DPRO WAVE, DPRO DDRW, DPRO DENS and VO-6 sounds of dn2mk2 load as MONOMACHINE** on the same engine, TUNE included, in a project or as a preset
  on its own (SID opened as MONOMACHINE with a wrong ENGN and TUNE, the other four were silent).
- **A dn2mk2 project opens read-only, and a window at the LOAD asks to save it as a new project now** (DN2MK2 PROJECT / SAVE AS NEW NOW).
- **Best effort, not full support:** docs/design/system/dn2mk2-projects.md.
- **Known issues:** parameter locks and LFOs on dn2mk2's TUNE move ENGN; a Wishes project saved again with stock 1.12 can get the
  same window; sounds saved by dn2mk2 v1.16 were loaded in the emulator, no real project yet, nothing was tried on the DN2.

## Stereo samples and faster machines on by default (25 Dec 2026; for 2.1, not released)

- **On in every build now:** our voice chain, stereo samples (`DN2_CHAIN`, `DN2_STEREO`), and the five savings on Elektron's machines
  (`DN2_STOCKOPT`: FM TONE's mix and operators, SWARMER's and WAVETONE's oscillators, FM DRUM's folder). `=0`, or an empty `DN2_STOCKOPT`, builds
  without them.
- **Lamp ABI 1.1:** three imports for FILTER 2, after 1.0's. Lamps made for 1.0 fit; a lamp of this build needs 1.1.
- **SHARC runner:** the corrections G20 to G23 are on in every run; `DNFW_FIXUPS_ON` is gone. A new snapshot (`_g23`) is needed.
- **FILTER 2's ATK works with DEL at 0** (it did nothing there: the attack was over in one step). A sound with FILTER 2 on, DEL 0 and ATK
  above 0 now opens at its ATK, as filter 1 does. Not heard on the DN2 yet.
- **Checks:** unit tests of the changed files only. Nothing here ran in the emulators, the SHARC runner or on the DN2 yet: the gate on main does it.
- **Known issues:** the lamps' L2 is about 22.5 KB smaller; a FILTER 2 lamp from 2.0 does not know stereo voices.

## Fast sample transfer (25 Dec 2026; in main e3840d5c, not released)

- **Test files on the DN2, with stereo samples on:** DN2wishes_v2.0.1_12-25_faststereo_TEST.syx (SHA-256
  5dd060d35c7e38c6d7d08e6053bc0c3278bf5f7c836315c7b93578211166e31f, slot 21) and DN2wishes_v2.0.1_12-25_fastlists_TEST.syx (SHA-256
  c93c6f20535fbaa28d8e23a379555579de178b2ad8e071803ac23747538bc3ad, slot 20); then the stereo session's combined build 06a15ab5.
- **What it adds:** USB TRANSFER, a USB mode of its own for the manager's sends (docs/design/system/usb-transfer-mode.md); long
  replies for the lists (link command 102); RENAME (103); USED IN (104): the projects that use each library sample, kept by the
  DN2; 224 library folders (128 before).
- **On the DN2:** 5.2 to 7.1 MB/s from Chrome against about 0.16 MB/s by MIDI, stereo kept, read back with 0 different bytes; the User sent
  a library of more than 1,200 samples, and tried the combined build with USED IN and the folders: "works".
- **Checks before the merge:** the crash steps, linkfast, linkread, usbxfer, usbstall, wsidecar, pools and erase on 7b30bd98; stockout on
  d357649e. link16 failed there on its own list of allowed sectors (fixed in 66d10d18), not run again as a whole: with the
  batch's gate on main.
- **Known issues:** the USB product ID is a prototype's; not tested on Windows; stage 1's ERASE does not know the folders past 128 yet.

## Wishes 2.0.1 (24 Dec 2026; cleared, then dropped and never released: its two fixes are in 2.1.0; claude/release-2.0, build commit 9e345958)

- **File:** DN2wishes_v2.0.1_rel20_9e345958.syx (SHA-256 ce54434977862e4b9c157f1a85b1ea2bf75959ae35c3693fd2874ce163e0f889);
  the builder page's `wishes/v2.0.1` (code zip 23d553b5) with 2.0.0's 9 lamps, byte for byte.
- **What it fixes:** RESTART (7D 03 command 10) kept when its 200 ms pass finds the receiver at work (a request inside its
  +Drive read) or held, and done at a later pass; an install opened since still cancels it (2.0.0 dropped it and the
  page asked for off and on). A lamp's END deletes every other lamp of the same id, as DELETE does: the newest replaces
  the older (the User's choice); power-on keeps its one id, one lamp rule for what an older firmware left. Multitone
  pin 09e072f; `releases/v2.0.1.md`.
- **Room:** six small library routines moved into the hot text's padding (five new pins), so .text ends below
  .rodata's window as 2.0.0's did: every hot routine, .rodata, .data and the image size (720,168 B) as 2.0.0's.
- **Checks:** the full `ship_gate.py`, CLEARED TO FLASH on this file 2026-12-24 21:35 UTC, 242 gates; known issue the
  feature step `flexlag` (-3.7 ms, as 2.0.0). New gate step `mtroute` (Multitone's receiver in the build: RESTART
  kept busy and held, cancelled by an install, reset after one and after lamp writes). Before the fixes (both reverted,
  the same tree) mtroute's busy and held cases and link16 `lamps`' two replace checks fail; with them they pass.
- **Test fixes the gate found:** recall-ask and slotchk want the question's line exactly as the kit writes it
  ("MADE WITH WISHE 2.0.1": 21 characters; 2.0 left room for WISHES); abi-old, the first run with a previous release,
  counts the lampised units of this build's own lamps (DIGIKIT, TERRAIN) as its own.
- **Stage 1:** Multitone 1.2.2 (166e1bfc, 1.2.1 + the same RESTART line) CLEARED by the stage-1 gate with this build
  as its guest, 127 steps.
- **Known issues:** as 2.0.0 (a FLEX take about 4 ms early; LIGATURE beside MACHINEDRUM over its reserve). Not yet
  tested on the DN2.

## Wishes 2.0.0 (24 Dec 2026; release; claude/release-2.0, build commit d553387d)

- **File:** DN2wishes_v2.0.0_rel20_d553387d.syx (SHA-256 4d76a8bcfb1afa29242a128257451210da6cd75cf788151d0a227702e8810cef),
  published as `builds/v2.0.0/DN2mod_v2.0.0_OS1.12.syx`; the builder page's `wishes/v2.0.0` (code zip 4ac2114d) with
  9 lamps: WISHES SYNTH, DN2MK2 FM+, MACHINEDRUM, WISHES INS, WISHES FX, RIFT 1, RIFT 2, DIGIKIT, TERRAIN.
- **What it adds:** everything of the 2.0 batch since 1.1.1 (genies and lamps, RIFT's ten machines, RECT/FLNG/FILT, the
  Wishes app and plugin, BOOST, [TRK] red, PARA drive, upstream v1.12 to v1.15 with PERFORM back); `releases/v2.0.0.md`.
- **Checks:** the full `ship_gate.py`, CLEARED TO FLASH on this file 2026-12-24 06:10 UTC, 241 gates; known issue the
  feature step `flexlag` (-3.7 ms). The lamp names (abi, link16, widesel, mselall, engother, 246 lamp unit tests) pass
  against this build.
- **The installer page, fixed on the DN2 (24 Dec):** it waits until Wishes has read its lamp library after a power-on
  (it read too early: no old lamp deleted, every lamp then "not in the library"); it sees the DN2's restart by the port's
  drop event (the drop lasts about 0.3 s, shorter than its 1 s poll, so it asked for off and on after the DN2 had already
  restarted); no empty licence lines.
- **On the DN2:** a clean install from stock 1.12 + Multitone with no lamps: slot, PICK, restart, 9 lamps, restart, all
  accepted, zero errors, no hands (the User, 24 Dec).
- **Known issues:** a FLEX take about 4 ms early; LIGATURE beside MACHINEDRUM over its reserve (2.0.1); RESTART dropped
  silently when the DN2 is busy at that instant, and a same-id lamp stored twice by a tool that does not delete first
  (both firmware, 2.0.1).

## Wishes 2.0.0 test build revboost: the send reverb's BOOST on H (23 Dec 2026; branch claude/revboost, dffb246b; for the 2.0 batch; not fully gated; not yet on the DN2)

- **File:** DN2wishes_v2.0.0_revboost_dffb246b_TEST.syx (SHA-256 cead8c72dc78743d0135509a5aa403a5f26ade1237af3ddb1a47617ef16785c6),
  `DNFW_MOD_DATE=2026-12-23`, built on main 8442d6a2 (trkred in). Lamp base key 0x9f75aa2d, ABI 1.0: all nine lamps packed
  again for this key.
- **BOOST, the reverb's wet level** (the User: "i wish the reverb could be louder compared to the dry signal ... we have knob H
  that is not used"): on the Reverb page 1, whatever its TYPE (STOCK, FDN8, LONG), H is BOOST: 0, 3, 6, 9, 12 dB, a dial and its
  dB. It is the kit's (its wishes record, tag 0x0102; 0 dB is no field, so every kit saved before plays as before). The DSP
  multiplies the send reverb's output pair by 1, √2, 2, 2√2 or 4 (exact float32); at 0 dB the output is bit for bit as before.
  222 DSP instructions a block when on, 4 when off. The ColdFire code sits in the hot code's padding: .rodata and .data
  keep their addresses (the measured cache layout unchanged).
- **Checks:** on these bytes, on the sandbox (`ship_gate.py --only`; no full gate): preflight, code-fresh, DSP objects
  current, rebuild, coldfire, abi, boostui, sharc:stockout (types 0-4 bit-identical to stock, BOOST 0 in every block):
  PASS. sharc:boost, every check PASS for STOCK (gate run), FDN8 and LONG (the runner's boost step per TYPE, 176 / 264
  blocks): exact float32 gain, RMS within 0.1 dB (max error 0.04 dB), 0 dB bit-identical, 222 instructions a boosted block.
- **Tests on the DN2:**
  1. On the Reverb page (FUNC + FX, the Reverb page), turn H right: 0dB, 3dB, 6dB, 9dB, 12dB; the reverb gets louder at each
     step, the dry sound does not change.
  2. Same with TYPE FDN8 and LONG.
  3. Save the kit at 6dB, load another kit (0dB), load it back: 6dB, as loud as before.
  4. At 0dB, the reverb sounds exactly as on the build before.
- **Known issues:** the gain jumps at a step (no smoothing); the Wishes app's live edit does not show BOOST.

## Wishes 2.0.0 test build trkred: [TRK] red while TRK SELECT is SILENT (23 Dec 2026; branch claude/trkred, cb1d0cc8; for the 2.0 batch; not fully gated; not yet on the DN2)

- **File:** DN2wishes_v2.0.0_trkred_cb1d0cc8_TEST.syx (SHA-256 07159e6deefde6d4f6a7491d8fc06b5e5f55f5502c4319c2a1c3ccb3ba2d0c01),
  `DNFW_MOD_DATE=2026-12-23`, built on main da8fe350.
- **[TRK] is red while SETTINGS > PERSONALIZE > TRK SELECT is SILENT** (the User: "when track select is in silent mode, can the
  track button be red (unless set to another color by a mode like mutes etc)"). Red replaces only the backlight stock gives an
  unlit [TRK]; wherever stock lights the key itself (held, mute mode, ...) it stays stock's. NORMAL is exactly stock's. The
  double tap on [TRK] that switches the setting changes the colour at once. Gate step `trkred`.
- **Checks:** on these bytes, on the sandbox (`ship_gate.py --only`; no full gate, the brick-risk and livectl steps left to the
  2.0 batch's full gate as the coordinator asked): preflight, code-fresh, rebuild, coldfire and trkred (68 checks: stock 1.12
  and the build through the same keys on ui1200M): every one PASS. Stock lights [TRK] white (2, 113) while held and teal
  (2, 131) in mute mode ([FUNC] + [TRK]); both kept. With [FUNC] alone held stock claims [TRK] unlit (1, 131), so it is not red
  then. The page renderer's .text now ends 14 B before its .rodata window; .rodata, .data and the image size unchanged.
- **Tests on the DN2:**
  1. TRK SELECT NORMAL: [TRK] looks as before.
  2. Double tap [TRK] (TRACK SELECT: SILENT): [TRK] turns red at once; a double tap again: back to normal.
  3. SILENT, [TRK] held: stock's colour while held, red again when let go.
  4. SILENT, mute mode: the [TRK] key shows stock's colour where stock lights it.

## Wishes 2.0.0 test build combo: PARA through the inserts, ColdFire CPU cuts, SOLO refused (23 Dec 2026; branch claude/combo, f83ab950; not fully gated; not yet on the DN2)

- **File:** DN2wishes_v2.0.0_12-23_combo_f83ab950_TEST.syx (SHA-256 c87a0bac5fd837c427270de093ce5b0454b618c58a0ffcdcda0cc2f930255889),
  a Multitone guest, `DNFW_MOD_DATE=2026-12-23`, built on claude/speed20 49909a91. Lamp base key 0xa32babe1, ABI 0.25: the
  lamps made for speed20 (or any earlier key) are refused, so all nine are packed again for this key (WISHES, MACHINEDRUM,
  DN2MK2 FM+, WISHES INS, WISHES FX, RIFT TEST, RIFT TEST 2, DIGIKIT, TERRAIN).
- **PARA chords drive the inserts at −3 dB a doubling** (claude/parains): a PARA track's chord of n notes enters its inserts at
  1/√n and the level is made up after them, so a chord through FOLD or another drive sounds like its single notes, not
  harshly overdriven. One note is the plain copy, bit for bit. Gate step `sharc:parains`.
- **ColdFire CPU cuts** (claude/cfcpu2): the DSPI staging's command halves are written once (each fill makes 1,344 moves, not
  2,688); Overbridge's packet builder reads each receive frame in one movem; the frame's hot data sits in other D-cache sets
  than stock's hot data (a cache model over the traced audio interrupt: ~141 → ~92 line fills a frame); Multitone kit 3b407ca
  (local, not pushed): the sample identity sweeps run in slices and ask once an entry.
- **A host SOLO is refused** (claude/seqstuck, live control protocol 24): a Launchpad's mixer pads could leave tracks soloed,
  which stops the other tracks' trigs while the DN2's panel can neither show nor clear it. MUTE unchanged; MIXER still reports
  the solo mask.
- **Checks:** on these bytes, on the sandbox, each group with the preflight steps first (`ship_gate.py --only`; no full gate): preflight,
  code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, abi; the brick-risk steps rammap, boot, bootpoison,
  machines, engine and fuzz (on this build's own ui800M snapshot); SHARC: stockout, parains, mnm-para-a2, mnm-para-juno, heldnote,
  inserts, insall, inspost, insbus; matrix, modulation, lfowaves, perform, performwalk, f2page, f2seq, insmove, insowner, linkfast,
  link16, wsidecar, presetload, usbfs, usbcue4, cue, srampool and the ten livectl steps: every one PASS. The gate's step name of
  livectl-edit was shortened (3c2c1210): with seqstuck's longer name its reuse-cache file name passed 255 bytes and the gate
  crashed before the step ran. The ColdFire hot data layout is unchanged by the merges (every .rodata/.data symbol at the same
  address as in cfcpu2), so cfcpu2's measured offsets still hold.
- **Tests on the DN2:**
  1. A PARA chord through FOLD (or another drive insert) sounds like its single notes, with no harsh distortion.
  2. One note in PARA through the same insert sounds unchanged.
  3. A SOLO from a host (Fades / a Launchpad's mixer pads) is refused: no track is soloed, every trig keeps playing.
  4. CPU: the meter with the same 3-track project, compared with ~85–90 % before.

## Multitone 1.2.1 (18 Dec 2026, stage 1 7816d471, CLEARED)

- The PLAY list: UP or DOWN held repeats as stock's own lists (first after 0.2 s, then every 67 ms), late and early path.
- The working-project question is the two-row list (LOAD A PROJECT / START NEW).
- `menu.c` made smaller to fit both: 8 bytes are free below the kernel's sectors.
- Gate: the full stage 1 profile, every step PASS, no known issues. `dmasecs` and `rx-box` have more room for END's
  read-back: the emulator charges a loop in a page's last 32 bytes up to 9 times as much; the instructions executed are the
  same as in 11e21f1e (90,839,499).
- On the DN2: flashed, the running kernel read back equal to the build, the repeat tried by the User, 12 slots unchanged.
- Published as Multitone 1.2.1 (w0ts/multitone 63c226f).

## Wishes 2.0.0 test build rc (19 Dec 2026; branch claude/rift10, 47482a51; not fully gated)

- **File:** DN2wishes_v2.0.0_12-18_rc_47482a51_TEST.syx (SHA-256 38d6b031a9af7bbfd68f40baa57b3d143c7b370e4bdf5bd345a7a0d312934ba6),
  a Multitone guest, `DNFW_MOD_DATE=2026-12-18`; lamp base key 0x5ab4f2d2, ABI 0.18: rb's, so the seven lamps made for rb stay valid.
- **Checks:** on these bytes: preflight, rebuild, the ColdFire scan and the boot from reset; code-fresh, SAFE MODE, the DSP identity,
  hardware rules (the genies too), symbols and Overbridge; stock's output bit for bit (stockout, with its control), the send effects,
  XDLY, the insert bus, the frame; RIFT's knobs at any velocity, MACHINE SEL with the lamps, the lamp ABI and the sample link. 125
  verdicts passed, none failed. Not run: the fuzz, SAVE/LOAD's engine step and the rest of the full gate (a guest in a slot, not a
  flash). Not yet on the DN2.
- **Fixed: a RIFT machine's knob was the note's velocity.** The base writes the velocity into a frame word of our own machines' voices, and did
  so for RIFT's machines too, where that word is a knob: FASCIA's ATK, ORGAN's BLOM, SILT's SHAPE, LIGATURE's 11B, JUNCTION's RAIL. FASCIA
  swelled, slower the harder the note. A lock on that knob was lost too. Only 2.0 test builds with RIFT's types had it; 1.1.1 does not.
  Found on the DN2. Gate steps `riftvel` (a MIDI note at three velocities on each machine, a lock, a slide; fails on rb) and `riftpick` (a
  pick writes every default); the hardware rules now also read every lamp machine's code.
- **All seven lamps fit together.** Their library is built in the CPU profiler's memory at power-on: 422,944 B instead of 226,820 B; the seven
  need 412,964 B (docs/design/dsp-load/plugins.md 3.6). A machine that has no room is in no list, the DN2 says "NO ROOM: NAME" once
  after power-on, and `lamp_cli.py status` names each refused machine and why. PROFILE START answers busy until the lamps are sent.
- **RIFT's pages** (claude/riftpages): each machine's own symbols, labels, value texts and knob steps (docs/design/dsp-load/rift-lamp.md). 21,184 B
  of ColdFire code; nothing on the DSP.

## Wishes 2.0.0 test build rb: RIFT's ten machines (19 Dec 2026; branch claude/rift10, 61e21ded; slot 27 of the DN2; not fully gated)

- **File:** DN2wishes_v2.0.0_12-18_rb_61e21ded_TEST.syx (SHA-256 5a6af8cda6cfc9d023b35184260ae0c52ccee43f84b588e6434441bf4068879c),
  a Multitone guest, `DNFW_MOD_DATE=2026-12-18`; lamp base key 0x5ab4f2d2, ABI 0.18. Lamps made for another key are refused, so all
  seven are packed for it: RIFT TEST (CONTOUR, SPALL, ORGAN, STRATA, CONTACT, CHORUS, FASCIA), RIFT TEST 2 (LIGATURE, SILT, JUNCTION),
  WISHES, MACHINEDRUM, DN2MK2 FM+, WISHES INS, WISHES FX.
- **New since c4:** RIFT's other nine machines beside CONTOUR, by De-Pattern (DN2-Rift, AGPL-3.0); RIFT in its own lamp of MACHINE SEL; a
  voice the DSP has no time for fades out and in and does not click; a released note that swells or pauses is not cut; the lamp builder
  refuses a machine the loader could not load; START NEW starts with every insert off.
- **Checks:** preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, boot, machines, stockout, xdly, insbus,
  sendfx, mnm-ma, frame, msel, genietype, mgsel, widesel, abi, insowner and link16 PASS on this file. On the same DSP bytes: RIFT's step (light 21,
  heavy 14, guard 14, fascia 7, beside 6, turned 6 cases, the whole frame 15) and the loader's `rift` case (SILT, JUNCTION, ORGAN, STRATA) PASS.
  No full gate.
- **On the DN2 (19 Dec):** all 24 machines and effects of RIFT TEST, RIFT TEST 2, DN2MK2 FM+ and WISHES INS accepted. ORGAN, SILT, LIGATURE, JUNCTION,
  CONTOUR, SPALL and STRATA play at once when struck; CONTACT and CHORUS pass another track's sound. FASCIA swells instead of striking
  (fixed since: see "After rb"). Of eight RIFT machines struck together six or seven sound.
- **Known issues:** the seven lamps do not fit together (226,820 B in all): with both RIFT lamps only DN2MK2 FM+ and WISHES INS go in. RIFT's pages are stock's grid with stock's drawings. FASCIA's heaviest sounds play one voice, and beside many heavy
  machines of ours none. The block in which inserts on every track start together with 16 heavy notes can pass the frame, with our own machines
  too (docs/design/effects/inserts.md, OPEN, 2026-12-19).

## Wishes 2.0.0 test build c4: wide machine numbers, Total Recall, the lamps on the DN2 (18 Dec 2026; branch claude/mt120, b785eb9c; in slot 26 of the DN2, six lamps installed; not fully gated)

- **File:** DN2wishes_v2.0.0_12-18_v2_b785eb9c_TEST.syx (SHA-256 a8aa9786aed9716751db8a174ad17a0cc72a99cf0406e7231234b3e56b2c5132),
  a Multitone guest; lamp base key 0xafaef0d6, ABI 0.17. It replaces c3 (08c741ab, SHA-256
  5523c3389d243709dc5f145605e82505c7273bc143fb656b278deed3e770d326, slot 25), whose lamps fit it.
- **New since 17932d25:** machine numbers above 63 in load, save, play and the list, 32 installed at once; Overbridge Total
  Recall brings back everything of ours (a trailer behind the project image), on another DN2 too, and tells the host what came of
  the missing-lamp box (command 90 op 3, 28 bytes); PARA, NEW PROJECT and the clears as in 1.1.1; a host that leaves USB mode 6 no
  longer holds PLAY and STOP; a broken Overbridge block from a host cannot write below the transmit half.
- **Checks on this file (relevant steps only, no full gate), all pass:** preflight with rebuild and coldfire, boot from reset,
  drumamp, recall, recall-new, recall-bad, recall-live, recall-ask, recall-wide, lmiss, srampool, wedit, mxedit, usbnote. On c3:
  parachord, paraunison, ournote, clears, newclean, abi, usbtmp, paralive, machines, spreadmod. wsguard on be1cc77b, before c3.
- **On the DN2 (18 to 19 Dec):**
  - Started on the first try, without lamps and with them: WISHES 7, MACHINEDRUM 3, DN2MK2 FM+ 3, WISHES INS 11, WISHES FX 11,
    RIFT TEST 1 genies, all accepted.
  - One note on every machine of the list: all of ours and stock's sound. The DT2 machines stay silent (no sample in the
    empty project), MIDI too.
  - JUNO with PARA: 36 chords, no note missing; ANALOG 2: 18 chords, none missing. Each note let go stops while the others go on;
    one STOP ends the sequencer's chord.
  - 96 random machine choices by keys with the sequencer and chords playing, 56 of them with the lamps in: no hang, the screen
    answers within 15 ms.
  - Total Recall with the User's own plugin: 10 recalls, each read back as sent, 3 of them with lamp machines and effects. The
    missing-lamp box answered YES and NO, also in Live; NO loads the saved project from before again.
- **Not tested yet on the DN2:** NEW PROJECT, INIT, the clears, SAVE and LOAD of 2.0's own records; the effects' sound.
- **Known issue:** a sound whose record is missing on the +Drive cannot take a lamp's machine ("MACHINE NOT SAVED").

## Wishes 2.0.0 test build: the 2.0 line with everything of 17 Dec (17 Dec 2026; branch claude/v2-next, 17932d25; not installed yet)

- **File:** DN2wishes_v2.0.0_12-17_v2_17932d25_TEST.syx (SHA-256 b3e8365492e8b282653ada1df109fd1a2b3a4a07897f044d77466bdf98819fcf),
  a Multitone guest, `DNFW_MOD_DATE=2026-12-17`; lamp base key 0x4f49f11b, ABI 0.14. Six lamps built with it: WISHES,
  DN2MK2 FM+, MACHINEDRUM, RIFT TEST, WISHES INS, WISHES FX (the effects).
- **New since the DRAM build:** upstream v1.06 OWNCOST and v1.09 LINK; the effects as a lamp (FX, stage 4 families 1-6);
  the meter's DSP RAM row; the loader's boot part waits for the library (a restart); FDN8 to a stock effect clears what
  still held the old sound; YES after a double PRESET goes back to the screen before too; remote knob turns past stock's
  rest; 87 USB MODE (a host's temporary USB mode); 88 MATRIX EDIT and 89 MATRIX NOTICE; LIVE ON bit 4 for the User's own
  app (no USB popup for it; protocol 18); the wishes table's lock without tas.b (a save or a load that finds it taken
  keeps the record; counters wish_save_busy, wish_save_noname, mx_take_fails); the missing-lamp box reads its slot header
  outside the C chunk (a DMA sector, as the other +Drive readers); the CPU cuts (claude/cpucut: the sampler and identity
  polls cached, the load planner re-plans only on a change, the audio interrupt's hot routines pinned): -3 % of the CPU
  measured on the DN2, idle and dense.
- **Checks on this file (relevant steps only, no full gate):** pass: preflight (26 checks), rammap, boot, bootpoison, engine, machines, fuzz; the DSP section byte-identical to
  55c3ab48's. **On 55c3ab48, the same line before the CPU cuts
  (only MAIN_OS differs; claude/cpucut's own 21 steps passed on its build):** pass: preflight (26 checks), rammap, boot, bootpoison,
  engine, machines, fuzz, abi, lineonly, pvlamp, link16, insel, insmove, insovw, insowner, longkeys, louisr, meterkeys,
  lists, meter, msel, fx1swap, genietype, wishes, saver, remoteturn, usbfs, usbnote, usbtmp, cue, linkfast, mxedit,
  matrix, destpop, setuprows, spreadmod, lfo4page, presettrack, lockcache, lanezero, lmiss, preset2x, livectl,
  livectl-chg, -edit, -chain, -jank, -link, -pages, -lp15, -rec, -loops. The DSP section is byte-identical to 2465d9b8's, whose run
  passed every SHARC part and the loader's cases. Host tests of the touched files: 353 pass. **Fails:** a2fdef (known:
  stock's YES from SVF to LADR keeps filter 8).

## Wishes 2.0.0 test build: the DRAM row in the system meter (16 Dec 2026; branch claude/v2-dram, 3c0a2e7d; not installed yet)

- **File:** DN2wishes_v2.0.0_12-16_v2_3c0a2e7d_TEST.syx (SHA-256 b289acf5469d887ed9522942cac3468e8b4ad69e7db33af4f7d7a6a42aae334b),
  a Multitone guest; lamp base key 0x8cf3cff9, ABI 0.13: the five lamps of the build below fit it.
- **New:** the system meter has four rows, DSP, DRAM, CPU, RAM (the User's pick). DRAM: how much of the pool for lamp code
  (160,256 B) the loaded lamp parts take; one MACHINEDRUM 4 %. With the meter on, TRK, PTN, SONG, the trigs and KEYBOARD
  work as on any page (claude/meterkeys); FUNC held leaves it up (fixed in 3c0a2e7d, found by the step lineonly).
- **Checks on this file:** preflight, rammap, boot, engine, lineonly, meterkeys, longkeys, pvlamp, meter, noexits: pass. fuzz,
  link16 and preset2x passed on 016dcd44, the same build before the FUNC fix. No full gate.

## Wishes 2.0.0 test build: 1.1.1 merged into the 2.0 line (16 Dec 2026; branch claude/v2-111, 23d9443b; in slot 4 of the DN2)

- **File:** SHA-256 d2cd0ed2..., with the lamps WISHES, MACHINEDRUM, DN2MK2 FM+, RIFT TEST and WISHES INS.
- **New:** everything of 1.1.1 (8b33cd9e); the preset list's preview loads the machine it needs (4d63b715).
- **Checks:** every relevant step and the loader's 14 cases pass. No full gate.
- **On the DN2:** boots, the five lamps accepted. Not heard yet: the preset preview, SVF to LADR.

## Wishes 1.1.1 (19 Dec 2026, 2f165c79, the third release: a Multitone guest only; cleared, the User's go for the release is open, not published)

- **File:** DN2wishes_v1.1.1.syx (SHA-256 2f165c79a3ae11db61c4e83db0b8e8ca51cee9057ee6328af975c3b6d5f7a332), built as
  DN2wishes_v1.1.1_12-19_389ce72f.syx from 389ce72f (claude/up106), `DNFW_MOD_DATE=2026-12-19`. On the builder page as
  wishes/v1.1.1 (code zip 32216ade; the zip alone rebuilds this file, checked). It replaces the files 6d8539d9 (f752d90a) and
  0fa651a7 (bb68d02d), both cleared and never published.
- **Its clearing:** the full `ship_gate.py` on this exact file, 2026-12-19T11:19 UTC: **CLEARED TO FLASH**, 183 gates
  (206 passes reused, each with every input unchanged). **One known issue**, as in 1.1.0 (the feature step `flexlag`,
  the User's OK): a FLEX take plays back about 5 ms early.
- **The step `drumamp` failed once, by the check's own fault:** it calls the machine change from outside, and one call landed
  while a stock task was inside free(), which broke the memory list. The earlier build b4d8913f stops at the same place when its
  calls land there. With changes made by keys the UI task waited for stock's memory lock in 95 of 95 cases and then finished
  (emulator). The check now waits until no task holds the lock; two builds broken on purpose still fail it.
- **On the DN2 (19 Dec, this file, slot 28):** started healthy; a held note with VOL at 0 for 1.2 s comes back on MONOMACHINE,
  FM+ STAT/PAR/DYN, PLAITS, TB-303, DRONE, ANALOG and JUNO, after 4 s on MONOMACHINE and on JUNO with PARA; JUNO with PARA 56
  chords, no note missing, a released note stops and can be pressed again; START NEW after 2.0 left a project with an insert: the insert is off.
- **On the DN2 (18 and 19 Dec, the file before it, 0fa651a7):** ANALOG 2 with PARA 18 chords, also with UNISON 3; one STOP and a double STOP;
  163 machine changes by keys, 162 of them with the sequencer running, no hang; NEW PROJECT starts empty; INIT, CLEAR PATTERN and CLEAR KIT remove
  a route, UNDO brings it back; SAVE AS and LOAD bring the route, insert and settings back.
- **The Wishes link is saved again.** From 1.1.0 on, the wishes table's lock stayed taken from boot on the DN2: the
  CPU's copyback cache and the tas.b instruction did not see the same memory. Every save then stored the sound without
  its Wishes link, so matrix routes were lost and a converted LFO's DEP was saved as A. Matrix edits did not go live
  either. The emulator has no data cache, so it never showed this. Fixed: the lock is taken with interrupts masked and
  no tas (the gate now refuses any tas in our code). A save that finds the lock busy still stores the link, read safely
  without the lock, or counts a lost save instead of storing an empty lane. A load that finds it busy is queued
  instead of dropped (claude/lanezero; gate steps `lockcache` and `lanezero`; `docs/design/system/wishes-lock.md`).
- **NEW PROJECT and the clears start empty:** a new project, and a sound, kit or pattern you cleared or set to INIT, kept the
  old routes, ENV2 and first LFO depths. This was so since 1.0. A project made before this build keeps them until you clear
  its sounds, kits or patterns again (`docs/design/system/wishes-record.md`; gate steps `newclean` and `clears`).
- **A held note comes back when you turn the volume up again:** a custom voice rested after 43 ms in which its track was silent
  after the AMP and VOL, whatever its key did, so a note held at VOL 0 (or an LFO on VOL) stayed silent until the next note.
  1.1.0 has this too. A voice now rests when stock's AMP envelope has closed, or when its own sound has died away
  (`docs/design/dsp-load/rest-rule.md`; gate step `heldnote`).
- **START NEW at boot starts with the inserts off:** after another firmware had left an unsaved project, START NEW kept that project's inserts.
- **FDN8 back to the stock reverb is clean:** the switch left one block of FDN8's old sound (-23 dB) and a faint
  residue (-80..-100 dB). The last clearing block now also zeroes the stock reverb's 422 state words outside its
  buffers and the register that carried the last block over (claude/fdn8clear).
- **The double PRESET press:** two presses of PRESET open the preset list, as PRESET then YES (the User's request of
  15 Dec). NO, and YES after loading the preset, go straight back to the screen before (claude/preset2x, preset2xno,
  preset2xyes; gate step `preset2x`).
- **The working-project question at boot** is a two-row list: LOAD A PROJECT / START NEW, UP/DOWN and YES; NO does
  nothing (claude/mtpopup, the guest and Multitone's stage 1).
- **Remote knob turns move the knob** (the test channel, `dn2ui turn`): stock's knob step keeps a rest per encoder and
  ate a remote turn after a pause. The channel empties the rest of an encoder it turned within 1.5 s, only while armed;
  a turn by hand is as before (claude/remoteturn; gate step `remoteturn`).
- **From upstream, v1.02 to v1.06** (details in docs/history/upstream-history.md): a PERC or Monomachine note the
  load guard leaves out plays on the next block instead of being lost (at most 8 blocks, about 5 ms); the guard plans a
  PERC machine at its measured worst from its first note, then at the slot's own measured cost, so a changed machine is
  not locked out beside many ringing samples; FUNC + YES previews the slot's own bank (B, C, D previewed bank A's slot
  127); a skipped audio pass no longer leaves the output "8-bit" until a power cycle; the sample voices' output guard.
  **PERFORM is off, as upstream** ([MOD] + [FX] opens nothing; the macros stay saved; the User's ruling, 2026-12-18).
- **PARA (ANALOG 2, JUNO): a note you let go stops while the others go on** (the User's decision of 18 Dec). Until now it
  sounded until the chord's last key went up. It now sounds about 50 ms more, then fades in 2 ms; the other notes keep their
  level. The last note keeps the chord's release, and keys lifted together (within about 40 ms) all ring out in it. The same
  holds for notes the sequencer and the ARP end, so a sequenced note sounds about 50 ms past its length while others hold.
  WDTH belongs to the chord's first note: when that note stops, the chord has no width until a new chord starts
  (`docs/design/dsp-load/paraphonic-onevoice.md` section 16).
- **PARA, fixed:** the first note pressed again hung, and the track stayed silent after a double STOP; one STOP did not end the
  sequencer's joined notes; in every 16th chord only the first note sounded. All three are older than 1.1.1:
  1.1.0 has them too (the same document, sections 13 to 15).
- **Lighter:** the Machinedrum EFM/TRX loops tightened, bit for bit the same (claude/opt16-drum).
- The test builds "1.1.1" of 16 Dec (3e214e31) and "1.1.2" (f5f534ed) below are both inside this release; VERSION went
  back to 1.1.1 (4ce22e30).
- **Samples with a changed second send page:** a project with values on page 2 of the send FX could come up without its samples:
  that page was sent again before the DSP's check of the first page, so every try failed. Seen in the emulator, not looked for on the DN2.
- **Known issues:** a FLEX take plays back about 5 ms early; VOICES follows the one-voice rule only through MACHINE SEL; an Overbridge
  Total Recall does not bring back the inserts, send page 2, the tuning and the sample list, and a SAVE over the project's own slot
  after it files the wrong ones there (2.0 recalls all of it).

## Wishes 1.1.2 test build: upstream v1.06 OWNCOST (16 Dec 2026; branch claude/up106, not merged into main yet; not tested on the DN2; not fully gated)

- **File:** DN2wishes_v1.1.2_12-16_f5f534ed_TEST.syx (SHA-256 1fccda8be014fbab7e4517fbc8af3f71e7216dca4f48b761202cf2f8d90b150b),
  built from f5f534ed (claude/up106: main 8b33cd9e + upstream v1.06), `DNFW_MOD_DATE=2026-12-16`.
- **Taken from upstream:** the load guard plans a PERC note at what its machine costs at worst (a table in the build,
  `dnfw.perc.costs`) instead of one figure for all (60,000 cycles), from the first note and at a machine change, so a
  changed machine is no longer left out beside many ringing samples. Each slot's own measured cost then takes over. The
  two new SHARC parts `lockout` and `lateguard`.
- **Our machines:** the table holds upstream's figures (measured on their DSP program, not again on ours). Our
  Monomachine-style machines and the sample machines never read it: the guard plans them as in 1.1.1.
- **Moved for our layout:** the table to DDR 0x81218000; each slot's record to 0x2DC0 of the PERC scratch (upstream's
  place holds our type words). The DSP upload grows 1,112 B (2,183 B left).
- **Not taken:** upstream's VERSION, FIRMWARE.md. Its announce workflow runs only in upstream's own repository.
- **Checks on this file (relevant steps only, no full gate), all pass:** preflight, code-fresh, rebuild, dsp-identity,
  hwrules, symbols, coldfire, overbridge, safeboot-table, rammap; boot, bootpoison, machines, engine, fuzz, stress,
  wsguard, preset2x; SHARC: stockout (nothing new declared), chords, guard (with decode, map, voice), drum-guard,
  mnm-plaits, mnm-ma, mnm-mb, smp, smpcost, reserve, pageslip, lockout, lateguard. Unit tests: 598 pass, 1 fails on
  main too (`test_dsp_regions.py` asks for MV_RING, which went with INSERT 2 on 28 Nov; not a gate test). **Not run:** the
  `memmap` step (`docs/memmap-footprint.json` was edited by hand for the three new areas, not traced again).

## Wishes 1.1.1 test build: upstream v1.02 to v1.05 (16 Dec 2026; merged into main b7295af7; installed in slot 3, not tested on the DN2 yet; not fully gated)

- **File:** DN2wishes_v1.1.1_12-16_3e214e31_TEST.syx (SHA-256 75af1d5b168eb421f4d9189da5f3d868bb76ed900b6e5fcecb48a1ed00f714df),
  built from 3e214e31 (claude/up105: main 5b6beb81 + opt16-drum c28bea10 + upstream v1.05), `DNFW_MOD_DATE=2026-12-16`.
- **Taken from upstream:** v1.02/v1.03: a PERC or Monomachine note the guard leaves out on its first block plays on
  the next block instead of being lost, waiting at most 8 blocks (about 5 ms). v1.02: **PERFORM switched off**
  ([MOD] + [FX] opens nothing of ours, no macro offset reaches a sound; the macros stay saved), as upstream, until
  the User rules on it. v1.04: FUNC + YES previews the slot's own bank (B, C, D previewed bank A's slot 127) and a bad
  entry previews nothing. v1.05: a skipped audio pass flips the output page (no lasting "8-bit" output after a late
  block), the sample voices' output guard, the load guard ignores off-length frames, a voice's peak cost starts at
  FLOOR at a machine change.
- **Moved for our layout:** the owed-note words to 0x2E90..0x2EE0 of the Monomachine scratch (upstream's sit in our
  frame guard's words); `page_slip.asm` to 0x2deb80 (upstream's 0x2ded80 is inside our entry_mark.asm); smp.asm's L2
  span 0x6300 (it grew 556 B past its room), insbus.asm 0x300 up to 0x200bc300 (its end kept).
- **Not taken:** the GUARDW age fix and the fastpaths control (neither exists in ours); upstream's VERSION, FIRMWARE.md.
- **Checks:** see the branch's report (relevant steps only; the full gate runs once for the 1.1.1 batch).

## Wishes 1.1.0 (16 Dec 2026, 1c5a7f15, the second release: a Multitone guest only; cleared, released on the User's go)

- **File:** DN2wishes_v1.1.0.syx (SHA-256 1c5a7f1566af65e1557838596144ba632bcfea194a909439ed87be308348f376), built as
  DN2wishes_v1.1.0_12-14_d550ce40.syx from main d550ce40. The release's source is 5cf3a0b9: d550ce40 plus gate-input
  fixes only (the memory map's review of the DSP objects added since v0.99, `docs/memmap*.json`; the inserts and inspost
  runner steps send idle voice slots track 0, as stock 1.12 does), which leave the build unchanged. It replaces the
  27dd20fb build of 13 Dec below, which was never published. On the builder page (wishes/v1.1.0, code zip 5340e192,
  made from a clean 5cf3a0b9 checkout with Multitone pinned at 2bd1e63; the zip alone rebuilds this file, checked).
- **Its clearing:** the full `ship_gate.py` on this exact file, 2026-12-16T03:56 UTC: **CLEARED TO FLASH**, 176 gates.
  **One known issue** (the feature step `flexlag`, the User's OK, d75716b9): a FLEX take plays back about 5 ms early
  (lag -240 samples in the emulator, limit 3 ms; the take is the input and is heard, only its start is early).
- **On the DN2:** installed in slot 2; the User gave the go to release it (16 Dec 2026).
- **New since the 13 Dec build (27dd20fb):**
  - **Wishes' own sample identity again (MT_SV_OWN, 1adf2e28, d1753d15):** the sample record on SAVE and USED IN no
    longer need Multitone's services; the Multitone 1.1 stage 1 is still read for the guest limits. This is what was
    planned for 1.1.1; the User kept the version at 1.1.0 (a0a9d0c2).
  - **A double STOP mutes our XDLY and FDN8 inserts** as stock mutes its send FX (XDLY FDBK and MIX 0; FDN8 SIZE 0 and
    MIX a frame at x127/128); the kit's values come back at PLAY. A plain STOP changes nothing (160fa7e2).
  - **XDLY / FDN8 page 2 is a page dot**, not a "1/2" tag that hid stock's tempo (1c5b6c21).
  - **The DSP peek's answer no longer sits inside the link's receive buffer** (9fe7a5df): every ColdFire packet
    overwrote it; measured on the DN2 (rc10).
  - **PARA:** pv_out is the last writer of a PARA voice's row, so an LFO, a route or a slide on a PARA voice is not
    overwritten (58fd61ec).
  - **Upstream v0.97 to v1.01:** GUARDW (the DSP guard's read-only load readout, `tools/dn2diag.py guard`; the memory
    check in the gate), CURSOR and HARDENING (DPRO-WAVE, DPRO-DDRW and DPRO-DENS build their tables with a checked
    place; every power-on zero is loaded as zero), CHORDS (the guard plans each PERC and Monomachine voice at what its
    machine really costs: fewer dropouts beside ONESHOT chords), RELATCH (an LFO on SLICE SELECT no longer restarts
    the note). Details in docs/history/upstream-history.md.
- **Not in it, still on main:** the double PRESET press (claude/preset2x); the Wishes 2.0 lamps (the synths, dn2mk2
  FM+, MD, RIFT's CONTOUR) and the missing-lamp dialog.
- **Everything else is as in the 13 Dec entry below** (a Multitone guest only; every 1.0.1 entry; FILTER 2 fixes; the
  cue bus; upstream v0.86 to v0.96; not in it: RECT, FLNG and FILT).

## Wishes 1.1.0 + upstream v1.01 RELATCH (14 Dec 2026; branch claude/up101, merged into main, in the 16 Dec build above)

- **Taken from upstream:** v1.01's re-latch fix: on GRID and SLICE, an LFO on SLICE SELECT no longer restarts the note every block; a SLCE change in a note's first 24 blocks still takes the note again, but the window stays the note's first (`sampler/program.py`, test `test_sampler_relatch.py`). `scripts/audit_reserve.py`'s heavy, sweep and storm scenes.
- **Not taken:** the GUARDW copy retry in `link.c` (we do not carry GUARDW since v0.97, so there is nothing to fix); upstream's VERSION, FIRMWARE.md. DSP objects (`smp.asm`, `smp.json`, `sharc_code.json`) and `waverider_code.json` regenerated with `DNFW_MOD_DATE=2026-12-14`.

## Wishes 1.1.0 (13 Dec 2026, 27dd20fb, the first 1.1.0 build: a Multitone guest only; replaced by the 16 Dec build above, never published)

- **File:** DN2wishes_v1.1.0.syx (SHA-256 27dd20fbafd73b01e0441db87450755f673c77b0eac3bcb40758b2bc9187cef7), built
  as DN2wishes_v1.1.0_12-12_f6303ca5.syx from main f6303ca5 (claude/rc11); the release's source is a10e05e0
  (claude/release-1.1.0: f6303ca5 plus three harness fixes for flexplay and flexlag 3b, no firmware change). On the
  builder page (wishes/v1.1.0, code zip 65cbf865, made from a clean a10e05e0 checkout; the zip alone rebuilds this
  file). Multitone pinned at f82b57a.
- **Ships only as a Multitone guest (the User, 2026-12-12):** installed into a +Drive slot, never flashed as the OS.
  The preflight checks it against stage 1's guest limits (read from csrc/multitone): guest image 3,854,852 of
  4,194,304 B, staged ranges 703,484 of 3,079,680 B; the 2 MiB USB upgrade buffer is information only for a guest
  (2,097,063 of 2,097,152 B). DSP upload 1,044,500 of 1,048,575 B.
- **What it holds since v1.0:** every Wishes 1.0.1 entry below (the send-FX page crash fix, ERASE THIS FIRMWARE'S
  DATA, ONEVOICE, the two-column lists and MODULATION SETUP's META line, LFO 4 as the 4th MOD page, CLIP and the
  LFO 4 / ENV2 values, issues 5, 6 and 7, PLAITS PART, the inserts' fix, USB CUE), then the FILTER 2 fixes (TYPE
  change silence, COMB/FDBK, the comb's first-note click, OFF = stock's two pages, the deadline add-back), the cue bus
  (MIX law, LC_DACVOL), DRUM's even voices and our machines' velocity, the sample identity through Multitone 1.1's
  services, the kept working stamp, the DMA sectors out of the chunks, the USB full-speed audio telemetry, and
  upstream v0.86 to v0.96 (the plate reverb left out). **Not in it:** the FX 1/3 types RECT, FLNG and FILT and WIDE's
  AP mode (af578ecb, reverted by 959e04d2: they return as plugins in 2.0).
- **Its clearing:** the full `ship_gate.py` on this exact file (sandbox, 2026-12-13T16:31:45): **CLEARED TO FLASH**,
  174 gates passed (3 n/a: data chunks that never execute), no known issues; flexplay (the feature step) passed, with
  the harness fixes of a10e05e0 (the voice's own pitch and note read inside the DSP block).
- **On the DN2:** installed as a guest in slot 2 (12-12); the slot's v2 image is 4,558,844 B, CRC 7dace916, exactly
  what mt_slot.py gives from the cleared file. Slot 2 is the active pick: it booted healthy (healthy_state 5, tries 0)
  at every power-on of 12-13 (about 12 restarts) and played the test project's pattern. The release post's numbered
  tests (releases/v1.1.0.md), 13 Dec, driven by Claude through the remote panel, nothing saved, restarted after:
  1 PASS (boots healthy; the pattern plays, main mix -20 to -23 dB each second on USB); 2 PASS (Chorus JUNO, XDLY
  page 2 KNEE and FDN8 page 2 WDTH changed, no crash); 4 PASS (FILTER 2 OFF: FLTR 1/2..2/2; ON: 4 pages; TYPE
  switched three times while playing, the recorded mix steady, still healthy; OFF again: 2 pages); 5 PASS (LFO 4
  on: MOD (4/4); a turn of WAVE opens its list). 3 not on the DN2 (VOICE SETUP's knobs do not answer remote turns)
  and 6 not on the DN2 (it needs jank as the DAC): the User accepted the gate's voices1 and cuebus steps on this
  file for both.
- **Found while publishing:** the builder's zip lacked scripts/mt_slot.py, which the guest check loads, so the zip
  alone (the page's build) stopped at the preflight; fixed in scripts/wishes_bundle.py (beside_package, 7995bbab).

## Wishes 1.0.1: ERASE THIS FIRMWARE'S DATA (10 Dec 2026; branch claude/erase, not merged yet; test build DN2wishes_v1.0.1_12-10_erase_TEST.syx, sha256 0eee7f407038f363caa213e200e44de343276488f05c43894f483169836a6c3f; not installed, not on a DN2, not fully gated)

- **Renamed (the User, 10 Dec 2026: a firmware erases only its own data):** ERASE MOD DATA is now ERASE THIS FIRMWARE'S DATA. On the DN2: sample browser, +DRIVE, RIGHT, the first row ERASE DATA; the question reads ERASE WISHES' DATA? / +DRIVE SAMPLES AND OTHER / FIRMWARES STAY (it said ERASE ALL SAMPLES AND MOD DATA?, which had not been true since 28 Nov); then ARE YOU SURE? as before. The Sample import page's button and the help page say the same.
- **What it erases:** Wishes' records only: PROJECT RAM (the pool image), the projects' sample lists and RAM banks, the inserts, the microtuning and PERFORM records, the per-sound records (cells holding another firmware's section are kept), Wishes' and DIRECT JUMP's settings, SAFE MODE's record and the cached DSP programs. Never the +Drive samples (the library, its index extension and folders), another firmware's data, a slot, the move marks, or Elektron's data. The samples are erased from the web manager (Erase, ERASE SAMPLES), by Multitone at the next power-on.
- **Fixed:** the microtuning (`0x6E0400..0x6E04FF`) and PERFORM (`0x6E0500..0x6E05FF`) records survived an erase; now erased, as Multitone's own ERASE DATA erases them for Wishes.
- **Room:** USB image 2,094,942 of 2,097,152 B (slack +2,210, was +2,311 on main 8fefa6a1: 101 B more, one SysEx packet). `waverider_code.json` regenerated in the bench with `DNFW_MOD_DATE=2026-12-10`.
- **Checks:** the gate step `erase` now ties its regions to the registry (every Wishes record erased; the library, Multitone's root, stamps and slots and the move marks never named) and compares every library sector byte for byte: on main's build (8fefa6a1) 45 of 52 checks pass, 7 fail (the tunings and PERFORM left behind); on this build 52 of 52 checks pass (547 TRIM calls, 44 library sectors unchanged, not one command in the library). New `test/test_erase_regions.py` (erase.c's jobs against the step's regions and the registry: fails on main, passes here); `test_lib_ceiling.py`'s stale erase test (failing on main since 28 Nov) now asserts ERASE never names the library. Sandbox, step by step: preflight group (preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge), boot, erase, dialogs: all passed. No full gate (one runs for the batch). DN2: not tested.

## Wishes 1.0.1 ONEVOICE: leaving a one-voice machine gives the VOICES back; LIVE SELECT NO undoes it all (10 Dec 2026; branch claude/onevoice, not merged yet; no test build sent)

- **What was wrong (reproduced in the emulator on main 78def71f):** a track on VOICES 3 switched to PERC (VOICES 1 by the one-voice rule) and back to FM DRUM came back on DYN, not 3. (LIVE SELECT's NO already gave the VOICES back since b0af57ed; gate runs F and G pass again here.)
- **Fix:** when the rule sets VOICES 1 (PERC, SLICE or a Monomachine host chosen from another kind), the VOICES found is kept in the sound's wishes record (new field `WT_VOICES_WAS`, 0x0017: the track and its VOICES; our record only, no stock byte changes). Leaving for a polyphonic machine, still on VOICES 1, gives that VOICES back; with nothing kept (a sound made before 1.0.1, or copied from another track) DYN, what stock gives a track it adds (its project converter writes VOICES 0). A VOICES the user changed on the one-voice machine is left as it is. LIVE SELECT keeps the sound's whole wishes record when the list opens and puts it back with NO (or a close without YES), the kept VOICES included.
- **Not changed (a question to the User):** VOICES is one setting per project in stock (VoiceConfig, project storage +10264), the machine is per pattern kit; the rule acts only through MACHINE SEL, so a pattern change, a sound paste, a kit or preset load and undo leave VOICES as they were.
- **Room:** USB image 2,094,942 of 2,097,152 B (slack +2,210, was +2,311 on main 78def71f: +101 B); DSP upload unchanged (1,048,484 of 1,048,575). ColdFire `waverider_code.json` regenerated with `DNFW_MOD_DATE=2026-12-10`.
- **Checks (sandbox, step by step, on build f00a327f):** preflight group (preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge), boot, machines, voices1 (runs A-G as before; new H: VOICES 3 -> PERC 1 -> back 3, was DYN on main, measured; I: PERC keeping 3, preview FM DRUM, NO: the kept 3 back; J: AMP ON survives a preview and NO), livesel, wishes, drumamp: all PASS. Unit tests of the touched files: 114 passed, 1 failed (`test_live_select::test_default_on_and_the_sector_keeps_other_flags`, fails the same on main 78def71f: not this change). Not on a DN2.

## Wishes 1.0.1 UI: the last lists in the grid, MODULATION SETUP's META line (10 Dec 2026; branch claude/uirest, not merged yet; no test build sent, not on a DN2, not fully gated)

- **Lists in two columns, the re-audit (the User, 2026-12-01: "everywhere there is a list of items"):** four lists still
  showed one value at a time. LFO 4's WAVE (E) and MODE (G) on MOD (4/4): their popup had been taken away on 12-06,
  because it moved LFO1's values. They now have their own popup, and WAVE's list starts with ENV2, the place below the
  first wave that turns LFO 4 off again. GATER's PATN (16 patterns) on the INSERT pages. The A2 filters' MODE and MOD2
  (LP12 LP24 BP HP NTCH), on filter 1's FLTR pages and on FILTER 2's ANALOG pages. All four use MACHINE SEL's grid at
  stock's SETTINGS rate; the arrows move them one entry, or six. No other list of items is left: the full list is in
  `docs/design/ui/popups.md`.
- **The overview's star (the User, 2026-12-01):** it was already on main (SYN, FLTR, AMP, FX, MOD). Now also checked on
  MOD (4/4), LFO 4's page: four dots, the 4th lit, the star below them.
- **MODULATION SETUP (FUNC + [FLTR] twice), from the User's answers on the screen's mock-up:** stock's META line is
  back (FX / AMP / SYN / MM above each destination). Below our two name lines the screen is stock's page, pixel for
  pixel (checked against stock's own VELOCITY page). The names are shorter: KEY TRK, VELOCITY, AFTERTCH, PB, MOD WHL,
  BREATH. The arrows are unchanged.
- **Room:** USB image 2,095,447 of 2,097,152 B (+606, slack 1,705). Each change alone on main: LFO 4's lists +202,
  GATER's PATN +101, the A2 filters' MODE +404, MODULATION SETUP -202. No DSP change.
- **Checks (sandbox, branch build; the new checks fail on main 78def71f):** `lfo4page` (new scenario popup; switch
  reaches ENV2 through the list; MOD (4/4)'s dots and star), `lists` (new steps 6, 7, 8), `macros` (new step 8: stock's
  rows 21..63, values included).

## Wishes 1.0.1 + upstream v0.92 to v0.94 (10 Dec 2026; branch claude/up094 f73345d2, not merged yet; test build DN2wishes_v1.0.1_12-10_up094_TEST.syx, sha256 3c8dc5d6fc8ce57e863b726ddf69d3f00d5f9225c39613d32a53ecaa14289b79; not installed, not on a DN2, not fully gated)

- **Taken from upstream:** v0.92 POOL FULL fixed (a load may take the room of another project's samples that the +Drive library still holds, only when the pool is otherwise full; they come back from the library when their project opens, SAMPLES COMING BACK; every slot read twice before it counts as changed); v0.93 room (the parameter slides' working memory, 11.5 KB, moved to the pool's mirror RAM) and two gate checks against the USB MULTI crash's kind (no stock routine declared as returning a pointer; every emulator step traps a bad free); v0.94 a PERC voice left out for a block fades back in on its next block (a note struck there keeps its attack). Nothing left out.
- **Changed on the way in:** SAMPLES COMING BACK shows in our MESSAGE box (the User's ruling, 2026-12-02/03), not stock's title-bar pop-up, and without upstream's count (the box holds 20 letters). Upstream's allocator trap was written in OS 1.11's addresses: ported to 1.12's (read in 1.12's image). Our `sl_on` byte flags and the velocity fix kept with v0.93's move.
- **Found by v0.93's new check, in our own code:** live control's own MIDI-out message (sent when stock posts nothing in that interrupt) took its address from the wrong register: the old build wrote the message near address 0 and posted that address. Now it reads the address stock returns (`csrc/livectl/rt.c`; checked in the disassembly of both builds).
- **Room:** USB image 2,094,841 of 2,097,152 B (slack +2,311, was +3,523); DSP upload 1,048,454 of 1,048,575 B (margin 121, was 125); PERC span 7,536 B left (was 7,750). v0.94's fade in put the DSP upload 87 B over; fixed with `perc/outline.py` MIN_GAIN 50 -> 35 (more outlining in PERC's event code only, never a block's steady work; stored DSP +28 B). No feature of ours was cut.
- **Checks on this file (sandbox, step by step):** preflight (25 checks), rammap, boot, bootpoison, fuzz, slides, livectl, SHARC stockout (stock outputs bit-identical), SHARC decode/map/voice/guard (with v0.94's fade-in check), SHARC stress and reserve, pools (v0.92's facts 14a-14c), banks: all passed, every emulator step under the new allocator trap. Unit tests of the touched files: 118 passed, 1 failed (`test_lib_ceiling.py::test_erase_stops_at_the_ceiling`, which fails on main too: `erase.c` and the test are untouched by this merge). No full gate (one runs for the batch). DN2: not tested.

## Wishes 1.0.1 + upstream v0.89 to v0.91, plate left out (9 Dec 2026; branch claude/upmerge 39f2316c, merged into main; test build DN2wishes_v1.0.1_12-05_upmerge_b9da5fbc_TEST.syx, sha256 d9fa6f2a8a6cf6938dadf17e3491b4b81c072cca405ae1cbe8df7829ededf4fc; not installed (the DN2 was off), not on a DN2, not fully gated)

- **Taken from upstream (v0.88 .. v0.91):** v0.90 slice keys in order (SLICE or GRID track, KB SETUP folded, chromatic, root C: the trig keys play slices) and the slice editor's D naming its mode; v0.91 sample-voice reserve 30,000 instead of 60,000 (a sounding sample voice holds back what it really costs, so busy projects keep more voices), and the PERC fade and third strike (a PERC or Monomachine voice the guard has to leave out fades instead of clicking); v0.89 IDLE only in the recorder source loop (idle 15,283 -> 15,045 instructions per block; our own TDM loop already equalled upstream's).
- **Left out on purpose (the User, 9 Dec 2026):** the plate reverb (v0.91): the stock reverb stays, its outputs stay bit-identical. v0.92 POOL FULL is not out yet and is not merged.
- **Found and fixed in upstream's code:** its slices rule called 0x4018A97A, the OS 1.11 address, which is not code on 1.12 (a KEYBOARD key in that mode would have jumped into garbage); now 0x4018AC5A. Its slices harness used 1.11 addresses (now 1.12's). Our gate ran retired generators (rings, cz, gran) and failed preflight; the stale mbx object after the recorder loop moved labels is regenerated and now checked.
- **Room:** USB image 2,093,528 of 2,097,152 B (slack +3,624, was +89); DSP upload 1,048,450 of 1,048,575 B (margin 125, was 69); PERC span 7,750 B left (was 8,050). The merge was 227 B over on the DSP upload and 315 B over on the USB image; fixed with `perc/outline.py` MIN_GAIN 80 -> 50 (more outlining in event code only, -364 B raw) and a harder LZMA encoder search for section 7 (`codec/lzma7.py`: mf BT2, nice_len 48, depth 0; stored DSP -3.9 KB, same stream format and decoder). No feature of ours was cut.
- **Test premise changed (the User's ruling):** SHARC `stress` F and G required voices to be left out; under the lower reserve none are (G skips 17 -> 0, our_end 0.331 -> 0.359; F skips 133 -> 0, our_end 0.316 -> 0.482). They now require that no voice is lost silently (every voice left out is counted, or every PERC voice started at block 1 sounds in blocks 2..5), our_end <= 0.8, the ONESHOT identical to its output alone, buffers finite; every other assertion is kept.
- **Checks on this file (sandbox):** crash set (preflight 25 checks, rammap, boot, bootpoison, engine, fuzz, machines, lfo4page, destpop, updown, knobnotch, mixmeter, fx1swap, slices-fold, paravoice, dronehold, drumamp, meter), SHARC stockout (required: stock outputs bit-identical), decode/map/voice/guard, reserve, partstale, chords, link/rec/mainrec/pvmix/tdm, stress (after the rewrite), unit tests (test_perc_rest_compose, test_perc_outline, test_lzma7, test_lzma7cache, test_waverider_dsp, test_waverider_slicer): all passed. DN2: not tested.

## Wishes 1.0.1 PLAITS PART: a young voice no longer reads stale words (8 Dec 2026; branch claude/plaitsfix 86d1b0a1, merged into main; test build DN2wishes_v1.0.1_12-05_plaitsfix_7a4e7842_TEST.syx, sha256 10a645cd09885564604767d3bd43eca1ec4080ea67ef006fbccbbe0a21a5142d; not flashed, not a release)

- **What the User saw:** on track 2 the PLAITS machine on PART clipped and sounded different, one note at a time, on voices 6, 7, 8 and 15 (voice slots 5, 6, 7, 14); the unit's `skc_wipes` counted 2 to 3 wipes per 12 notes at every knob extreme (about 70 ms after the note on).
  Wishes 1.0 (4af9da99) wipes the same way: it is not a regression of the LFO 4 work.
- **Cause:** a PART voice's delay buffer (a 8,192-word ring in DDR) is not cleared at the voice's start. `_jit` (plaits_part.py) zeroes each word no write has reached just before the half that reads it,
  but for the two moving lines (AP4, DEL) it left the zeroing out in a half whose every read is unwritten and relied on `_moving`'s stale loop. `_moving` has its own test and, when the half's read window wraps round the ring's end,
  runs the masked walk, which has no stale loop and reads the words themselves: stale DDR on the unit holds NaN, so AP4 / DEL read NaN, DAPA, DAPB and DEL followed, and the output guard wiped the voice (BLOWN info 0x23 + slot).
  Only the first ~3,400 samples of a voice, and only on a slot whose ring wrap falls there (the write pointer starts at 544 x slot): AP4 wraps in slot 14 at block ~15, DEL in slot 5 at ~78, slot 6 at ~97, slot 1 at ~4.
- **Fix:** `_jit` clears the skip flag when `_moving` would take the masked walk (the same test, `MOVING_LOHI`), so those words are zeroed like every other half's. Zeroed buffers: the output is bit-identical to before.
- **Numbers:** PERC object 171,570 -> 171,662 B (+92 B): the L2 span's room 8,142 -> 8,050 B (span 179,712 B); perc2a and perc2b unchanged (2,578 and 2,184 B left). The 1 MiB upload: 1,048,506 B unpacked of 1,048,575 (69 B left);
  the 2 MiB USB image: +89 B. ColdFire: `waverider_code.json` regenerated with `DNFW_MOD_DATE=2026-12-05`: byte-identical to main's (no ColdFire change).
- **Test:** the runner's step `partstale` (scripts/sharc_part_stale_step.py, blocking, a part of its own in gate_sharc.GROUPS): PART on slot 1 (DEL wraps) and slot 14 (AP4 wraps) with the PLAITS big buffers zeroed and with stale noise (every odd word NaN): no wipe, no silent block,
  the stale output bit-identical to the zeroed one. Before the fix both slots fail (1 wipe each, silent blocks 4-17 and 15-17); after, both pass. 424 s, 5.35 GB (gate_times.json).
- **Checks on the build (sandbox, 8 Dec):** preflight (24 checks), rammap, boot, bootpoison, engine, fuzz, fx1swap, lfo4page, destpop, updown, knobnotch, mixmeter PASS; emu_lfo4 PASS; the SHARC runner's stockout (stock-identical outputs, types 0-4) PASS (1,926 s, 3.44 GB); partstale PASS. No full gate.

## Wishes 1.0.1 LFO 4 is the 4th page of the MOD key (8 Dec 2026; branch claude/lfo4mod a7f743fd + 51540f56, merged into main; test build DN2wishes_v1.0.1_12-05_lfo4mod_a7f743fd_TEST.syx, sha256 b3e0b0eac511f682d8dd6b83005552c5117a5baae7dcbd30239f7084489a588d, installed in DN2 slot 5, CRC 64598dc4; not on the User's DN2 tested yet, not fully gated)

- **What the User asked:** LFO 4 on the MOD pages, a 4th page added dynamically; on page 4, a switch to a track without LFO 4 goes to LFO 1.
- **What it does:** on a track whose LFO 4 is on, stock's own page list gets a 4th entry (stock gives the title "MOD (n/4)", the dots and the wrap) and our LFO 4 picture is drawn over LFO 3's page. A track without LFO 4 keeps stock's three pages (glass-identical, checked). A track switch from page 4 to a track without LFO 4 goes to LFO 1 and stock's pointers are restored. AMP 2/2 of an LFO 4 track shows only E, as the word OFF (E down gives RESET). E on page 4 switching LFO 4 off retitles the page "MOD (1/3)".
- **Room:** ColdFire 2,097,063 of 2,097,152 B in the USB image (39 B real slack). Both shrinks were needed: #2 FXS_ICON as u16 plus a mask for row 16, and #5 `perc_what_upper` derived. UI cost (wr_screen instructions per redraw): MOD 3/4 152,796; MOD 4/4 216,764 (+42 %, stock draws LFO 3's page underneath).
- **Known gap:** LFO 4 toggled by an outside write while MOD is up on the same page leaves the title stale until the next MOD tap.
- **Test:** `emu_lfo4_page.py` rewritten (11 scenarios), new gate step `lfo4page` in `ship_gate.py`; fuzz gains MOD taps, track switches with LFO 4 on and LFO 4 switches under the page.
- **Checks on the build (sandbox):** preflight (24), rammap, boot, bootpoison, engine, fuzz, lfo4page, destpop, updown, knobnotch, mixmeter, fx1swap, emu_lfo4 (140 cases) and 49 unit tests: all passed. Not run: the full gate, the `modulation` step. DN2: not tested.

## Wishes 1.0.1 CLIP follows the outputs only + LFO 4 and ENV2 draw their values (8 Dec 2026; branch claude/combine = claude/clipinner + claude/lfo4blank; not on main, not flashed, not a release)

- **CLIP (the User's rule of 8 Dec 2026, replaces the 20 Nov ruling):** CLIP stayed lit on tracks 1 and 2 at mixer volume 0 (track 1: FUZZ 63 +
  DIST 70, whose output stops at exactly 1.0). The User: "what reach an output AND will clip at that OUTPUT". The CLIP title label and a
  track's "!" now light only for audio that reaches an output and clips at that output (the DSP's clip word, judged after the track volume and
  the mix); a track at volume 0 never lights it. A flat top inside a voice or an insert (the clip packets) stamps nothing: the packet is only
  counted (`mix_inner_n`) and its slots and tracks are kept (`mix_inner_last`) for diagnosis. The DSP still sends the packets (no DSP change).
  Measured on the DN2 (8 Dec): the recording of track 1 never passed 1.0 but had 132 / 846 / 812 samples exactly at 1.0 in 3 runs.
  csrc/meter/mixer.c; docs/design/ui/mixmeter.md; test_mixmeter (`test_a_voices_own_clip_stamps_nothing`, with a control that bit 20 still lights
  the label), the emulator's `mixmeter` step (`inner`).
- **LFO 4's page and ENV2's G (DEST) and H (DEP) drew labels only, no values:** the knob method's label-only argument was set for ids above 74 on
  LFO 4's page and on ENV2's G and H (label-only is for the shape's knobs, ids below 68). The emulator's lfo4 page check counted calls, not pixels,
  so it passed; `emu_lfo4_page.py` now fails on a page of labels only and on a blank G or H. csrc/matrix/env2_page.c.
- **Numbers (measured by the agents of the two branches, before this merge):** the CLIP change: the ColdFire step room was +101 B, now +291 B;
  the LFO 4 / ENV2 change: +4 B net.
- **Merge:** src/dnfw/mods/waverider_code.json (generated) conflicted and was regenerated from the merged sources with
  `DNFW_MOD_DATE=2026-12-05` (main's recorded date; the two branches had been regenerated on the sandbox with 2026-12-08).

## Wishes 1.0.1 FX 1/3 swaps: FUZZ, FOLD, DIST, HARM start every note levelled (7 Dec 2026, GitHub issue 5; branch claude/fix5auto; not on main, not flashed, not a release)

- **What was wrong:** the AUTO level control scales the effect by sqrt(power in / power out), two averages of about 50 ms. On a
  voice slot that had not played for about a second both sit at their floor, so the first block of a note was not levelled
  (FUZZ +24 dB over the dry in the runner). The DN2 reproduction (FUZZ about 63 on A, DIST about 70 on B, track 1, single notes):
  every onset 0 dBFS in the first 20 ms, then -30 to -40 dBFS after 100 to 200 ms; at 0.6 s and 0.2 s spacing the onsets
  alternated (-18.5 .. 0 and -14.5 .. 0 dBFS), because a slot that still carried the last note's powers levelled by them.
- **What changed:** a block whose input power is more than 4 times the instance's own input average (design.FRESH_K; a note on
  an unused slot, or a loud note on a slot that still carries a quiet tail) first runs the effect once over a copy of the block
  from zero averages; the averages it leaves are scaled to the block's own means, and the real run starts from the effect's
  state as it was and levels by that ratio. TAPE keeps its own fix. Within 4 times (steady play) and AUTO off: the same words as
  before (host test, bit for bit). The guard's bound for such a block is doubled. The dead bypass code (dsp.BYP_ON is off since
  29 Nov) is no longer emitted (design.BYP_EMIT False, the User approved; an assert keeps BYP_ON from being turned on without it;
  its three entry jumps stay, every address is the same): it made the room.
- **Runner, case 2e (FUZZ + DIST swaps, AUTO on, tracks 0 and 1, decaying notes of 2.5 ms time constant: a note from silence at
  block 25, and a loud note again at block 49 over the first one's quiet tail), output over the dry, dB:** first 4 blocks' peak,
  fresh slot at the note: new -0.8 (slot 0), 1.5 (slot 1); old behaviour (control) 13.4, 12.3. The same slot at the second note:
  new -1.1, 0.7; old behaviour 7.7, 6.6. Block by block (the 4th block is where the dry is near a zero crossing):
  slot 0 fresh -2.0 -1.3 0.6 8.9, warm -2.0 -1.5 0.3 8.4; slot 1 fresh -1.3 0.1 5.4 6.7, warm -1.4 -0.2 4.6 6.0;
  old behaviour slot 0 fresh 14.2 10.3 8.4 23.9, warm 5.5 2.8 2.0 19.4; slot 1 fresh 12.3 7.7 18.1 15.5, warm 3.4 1.9 12.8 10.0.
- **Steps, sandbox, on the build below (relevant steps only, no full gate), all PASS:** preflight, code-fresh, rebuild, dsp-identity,
  hwrules, symbols, coldfire, overbridge, rammap, boot, SHARC inserts (all 22 checks, case 2e included: the model bit for bit over
  70 blocks, a fresh slot's first 4 blocks at most 6 dB over the dry, within 12 dB of the warm slot's, the control fails), insall,
  insorder, insbus, stockout (types 0-4 bit-identical to stock). Host tests: test/test_inserts_fresh.py 28 pass; test_inserts*.py and
  test_para_inserts.py 69 pass; test_insert_sel's one-drawing test fails on main too; test_inserts_c.py needs the C harness
  (does not link for arm64 here: not run). **NOT RUN:** the full gate, the unit step, inspost, a2f, clipinner, flex.
  Before the case's warm sample was a true retrigger it used a slow swell (no note start there) and failed the 12 dB check
  with 17.5 dB; the check itself was not changed.
- **Room:** section 7 1,048,414 of 1,048,575 (161 B margin; main 1,048,262, margin 313); inserts program 9,894 B in its 10,384 B span.
- **Test build (not a release, not flashed, nothing tested on the DN2):** DN2wishes_v1.0.1_12-05_fix5auto_3b9d07df_TEST.syx,
  sha256 8d1aa232d6dc62942e47653e1cf14031de55b467e696799fff0484e5fa10fdf1 (the same bytes as the earlier file named 367bcaf2).
- **Check on the DN2:** the f5_play.py test: single notes every 3 s, 0.6 s and 0.2 s, FUZZ + DIST at about 63/70 on track 1.
  Expected: the first-20 ms peaks all alike within a few dB and not at full scale. Failure: hot clicks on slow notes or alternating onsets.


## Wishes 1.0.1 functurn: FUNC + turn steps on our pages (7 Dec 2026; branch claude/functurn; not on main, not flashed, not a release)

- **What changed for the User:** with FUNC held, a turn of a knob moves in steps on our pages (the User, 2026-12-07):
  - a plain 0 to 127 control with no step of its own (the controls of our machines that did not move at all with FUNC held before: PERC, the Monomachine machines and the sample machines; ENV2's and LFO 4's knobs; FILTER 2's knobs) stops on every multiple of 4 and on both ends, 0 and 127. A bipolar knob (ENV2 H, FILTER 2's ENV) steps by 4 each side of its 0, and 0 is always a stop;
  - a route's depth in the routes popup and the LFO DEST popup moves in 10 % steps of its travel (3,277 units, about 13 counts): its 0 (0x4000) and 3,277 units each side, and both ends. 0 is always a stop, so a route can still be deleted by turning to 0;
  - with FUNC held the snap-to-0 notch has no hold (0 is one of the steps); let go of FUNC and the knob moves in single values again.
  - Unchanged: stock's ids (their own FUNC jump), TUNE of the sample machines (stock's octave jump), FUNC + G FILTER 2 SEL, FUNC + E / H zero crossing, FUNC + E slice grid, FUNC + pushed knob (macro reset), choices, FM+ ratios, FX page 2, FLEX R.LEN. Knob-driven writes only: a CC, NRPN, Overbridge, a load and the sequencer are never stepped (the notch's guard). A CC that arrives while FUNC is held and a knob was just turned is now written as it comes (it was dropped before on those controls).
  - Not stepped: MOD SETUP's depth rows (setup_turn), ranges under 32 values (they already move a value a click).
- **Files:** `csrc/knobs/notch.c` (`kn_stop`, `kn_func`, `kn_func_dep`, `kn_funcing`; `kn_value` returns the value as it comes with FUNC held), `csrc/knobs/knob.h` (`KN_FUNC_STEP` 4, `KN_FUNC_DEP` 3277, `KN_FUNC_DEP_TOP`, `KN_FUNC_DEP_ZERO`), call sites `csrc/sampler/fmt.c` (func_kind NONE), `csrc/matrix/dest_pop.c`, `csrc/matrix/routes_pop.c`, `csrc/matrix/env2_page.c` (ENV2 and LFO 4), `csrc/filter2/f2_page.c`; tests `test/test_knob_c.py` (8 new), gate steps `knobnotch` (scenarios func, funcdest, funcenv2 in `scripts/emu_knobnotch_func.py`) and `functurn` (its NONE cases now step; a CC case); `docs/design/ui/knob-notch.md`, help cards (FUNC + turn: steps; Snap to 0) in `site/help.html`, a line in `site/about.md`; `waverider_code.json` regenerated on the sandbox.
- **Byte cost:** 303 bytes of ColdFire (all call sites; one shared stop routine). Room in the 2 MiB upgrade buffer: 392 -> **89 bytes** (measured on the sandbox, main 6ea7c284 built the same way: +392; this build +89). Under 100 bytes left: the next ColdFire change must give something back.
- **Checks (sandbox, relevant steps only, no full gate):** build sha256 8b1963efd772000f9a395f655424fb3762322ea5aac10a483c871e4a9790a92e (a test build from this branch, deleted from the sandbox with the run: **not a release**, never gated as a whole: no `CLEARED TO FLASH`, do not flash on these checks alone).
  PASS (sandbox, one container each): preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge (one run, 8 steps); rammap; boot; **knobnotch** (the old scenarios and the new func, funcdest, funcenv2); **functurn** (its NONE cases now step: 32 -> 36 and 28, 126 -> 127, 1 -> 0, 127 stays, a CC with no knob item as sent, FUNC released as sent; a new CC case); destpop; matrix. Host test: `test/test_knob_c.py` 24 passed (8 new, 16 before). Before the fix to the depth's 0 (a first run stepped a route's depth from 0 instead of its 0 at 0x4000: funcdest failed, knobnotch FAIL) the build was regenerated and every step above re-run on the final build. Peaks (container): destpop 7.8 GiB, matrix 3.2, knobnotch 2.0, functurn 2.0, build 0.4.
  **NOT RUN:** the other brick-risk steps of rule 2 (bootpoison, machines, engine, fuzz, ournote and the rest), the full `ship_gate.py`, the coupled DSP steps, the `unit` step (`test_help_page.py` has 2 failures on main too: a stock key RECORD in the lit-key test; its site build needs the multitone submodule, empty in this worktree); nothing on the DN2.
- **To check on the DN2 (nothing tested on hardware):**
  1. A PERC track (track 1), SYN page 1, knob C (HOLD): hold FUNC and turn right slowly: the value should go 0, 4, 8 ... 124, 127, one stop about every 3 counts; left: back down to 0. Without FUNC single values again. Stock's octave jump on PERC's first control (knob A) must still jump by octaves.
  2. A sample machine track (ONESHOT), a plain knob (for example a level): the same steps of 4; TUNE keeps stock's octave jump.
  3. ENV2's page (hold MOD / the ENV2 page key), knob H (the attenuverter): FUNC + turn steps by 4 and goes through its 0 without holding on it; without FUNC a slow turn holds on 0 (snap to 0).
  4. LFO 1's page, D pushed (the DEST popup) with a route: FUNC + turn moves its depth in 10 % steps; at its 0 the route is deleted. Same in the routes popup (push a knob and let go).
  5. A failure sounds and looks like: a value stuck between stops, no step on a turn, a step with a MIDI CC (a controller moving the same knob while FUNC is held), or FUNC + turn on a stock page (a filter's FREQ on a stock machine) behaving differently from before (it must be stock's).

## Wishes 1.0.1 fix6: a sample track plays more than one voice (7 Dec 2026, GitHub issue 6; branch claude/fix6; not on main, not flashed, not a release)

- **What changed for the User:** a sample machine (ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE) was priced by the VOICE
  BUDGET at its retrigger block (old and new note together, twice its steady block): ONESHOT 31,577 cycles. At the
  unit's idle room (bus 44,768, voices 134,800) one such voice already filled the room, so every new note stole the
  held voice: one voice, clicks. Now the price is its steady block (ONESHOT 15,837). The note's own block is no longer
  asked twice: a note takes the room by its block (voice + 15,740 for ONESHOT, `load_type_extra`) until the DSP's next
  packet shows it, so notes of one tick are not admitted into a room that is too big. That also holds for a note that
  takes a free slot with nothing sounding to steal (it was not counted before).
- **Slots taken by 12 notes held in turn on one ONESHOT track** (emulator, stock allocator, a fresh DSP packet per note,
  each sounding voice at the DSP's steady 13,241), before / after, measured again on main f4c7cd7c (the design note's
  numbers, 1 / 6 / 12, were unchanged by LFO 4, VO-6, FILTER 2 and v0.87 / v0.88):

  | room bus / voices | before | after |
  |---|---|---|
  | 44,768 / 134,800 (the unit's idle) | 1 slot, 11 steals | 2 slots, 10 steals |
  | 120,000 / 200,000 | 6 slots | 7 slots |
  | 200,000 / 300,000 | 12 | 12 |

  VOICE BUDGET OFF: 12 slots, as before. Other sample prices: WERP 36,845 -> 18,620, STRETCH 19,768 -> 9,941, REPITCH
  32,191 -> 16,023, GRID 31,534 -> 15,700, SLICE 31,431 -> 15,706. Engines (JUNO, PLAITS, VO-6 ...) and the stock tracks
  are not touched. So on a default all-stock project the second voice is the most the unit's idle room gives; more at a
  lighter kit.
- **Worst frame (the User's rule: only the worst frame counts); arithmetic from the model's rows, the emulator's counts of
  steals, the coupled frame was NOT run:** a note's block is about 13,640 on a free slot and 26,928 when it retriggers a
  sounding voice (net about 13,700 more than that voice's steady block). Notes admitted by the room are now counted at
  their block, so they cannot add up past the room. The one new case: 1 voice sounding, 1 new note: before it stole the
  held voice, now it takes a second slot (13,640 against 31,527 left). What the budget does not stop, before or after:
  with nothing sounding to steal, every note of one tick takes a free slot unchecked, so 4 sample notes in one block
  (about 54,600) pass the idle bus room 44,768 by about 9,800 cycles = 1.5 % of the 666,667-cycle frame (at most 9.4 %
  if every block were the retrigger 26,928); and with voices sounding, extra notes of the tick steal them (2 sounding, 2
  new notes: 54,000 at most against 18,300 left). The DSP's frame guard is the safety net: it leaves a voice out of the
  block when its expected cost does not fit before its limit (silent for that block, counted; a sample voice left out
  twice in a note stops). Listen for a short dropout or a missing start of a note when several sample notes start
  together (a chord of 4 or more on a sample track, or several sample tracks on one step): that is the guard, not a crash.
- **Files:** `src/dnfw/load/__init__.py` (`per_voice`, `trig_extra`), `scripts/gen_load_table.py`, `table.json` (type,
  type_extra), `csrc/load/load.c` (`load_extra`, `pend`, `pend_now`), `cpage.py` (`load_extra` exported for the check),
  `scripts/emu_load_budget.py` (checks 22 and 23, a worst-frame report), `test/test_load_budget.py`; `waverider_code.json`
  regenerated on the sandbox (`gen_load_table.py` and `--check`, `gen_perc_asm.py`, `gen_waverider_sharc.py --assemble`,
  `DNFW_MOD_DATE=2026-12-05 gen_waverider_code.py`; the PERC and SHARC files came out identical: the DSP is unchanged).
  Not taken: rule B (two prices), the stock-track admission (issues 5 / 7).
- **Checks (sandbox, relevant steps only):** test build DN2wishes_v1.0.1_12-05_fix6_0d7001ec_TEST.syx, sha256
  b0012c3e71345fc914bf24c03be039e30fe1b1bd5c1c1603d43321d83661cb65 (deleted from the sandbox with the run; a test build
  from this branch, **not a release**, never gated as a whole: no `CLEARED TO FLASH`, do not flash on these checks alone).
  PASS: preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, rammap, boot, paravoice
  (30 of 30), dronehold (22 of 22), voices1; `scripts/emu_load_budget.py` 28 of 28 (the 26 earlier checks and the new 22
  and 23); `test/test_load_budget.py` 11 passed (one new). **`unit` FAILED: 3 failed, 1,069 passed, 30 skipped, 25 errors,
  none in the voice budget; the same 3 failures and the host-link errors (`undefined reference to ram_ok` in ins.c's
  host build) were reproduced on main f4c7cd7c itself:** `test_inserts_c.py` (a type picked starts at mix 0; its
  fixtures error), `test_fxpage.py::test_active_means_not_at_the_defaults` (its fixtures error),
  `test_sampler.py::test_the_host_tool_sends_into_the_drive_library`. Not fixed here. **NOT RUN:** the other gate steps
  (fuzz, machines, bootpoison, ournote, flexplay, the coupled DSP steps) and the full `ship_gate.py`; the coupled frame
  for the worst-frame numbers. Image room in the 2 MiB upgrade buffer: 392 bytes (main f4c7cd7c: 493; this fix costs 101
  bytes). Sandbox: 2 to 3 CPUs a container, 5 to 6 GiB caps, nice 19, three containers at most; peaks 0.46 GiB
  (generation), 1.9 GiB (emulator check), 2.1 GiB (the steps), 1.2 GiB (unit); load stayed under 3.
- **To check on the DN2 (nothing tested on hardware):** a default project, one sample track (ONESHOT) with a recorded
  sample, 12 notes held in turn: 2 voices should sound (before: 1, and a click on each new note); with VOICE BUDGET OFF
  12. A failure sounds like the old one (one voice, the held note cut with a click at every new note) or, new, short
  dropouts when several sample notes start in the same block.

## Wishes 1.0.1 upstream v0.88 RECFIX merged (7 Dec 2026, branch claude/up088; not on main, not flashed, no build sent)

- **Taken (v0.88 RECFIX):** the recorder's area (about 31 MB) belongs to the project that is open: a new, empty project no
  longer says NO ROOM (`link.c` `smp_rec_place` ignores the other projects' takes' room); a project loaded again finds
  its own takes, and one another project recorded over stays silent (`pools.c` `area_entry`, `AREA_UNKNOWN`: held, never
  another project's audio); `smp_rec_held` and `rec_any_empty` (NO SLOT only when no slot is free; the second line says
  what holds the space); `emu_pools.py` fact 13 (the `pools` step); the three symbols in `coldfire.py`'s export list.
  `pools.c` uses our one shared `le32`/`put_le32` (link.c), no second copy.
- **Ours where upstream's hunk is for the old screen:** upstream edited the old RECORDER box in `smp_page.c`; ours draws
  the DT2's box in `rec_dt2.c`, so the same rule is there: NO SLOT / FREE only when no slot is empty, else NO ROOM and a
  second line FLEX (the buffers' takes hold the space) or UNLOAD (this project's own recordings). Shorter than upstream's
  FLEX BUFS / UNLOAD ONE because the box is 32 px wide; **not seen on a screen or in the emulator's picture**.
- **Not taken:** `VERSION`, `FIRMWARE.md`, `CLAUDE.md`, `site/`, `releases/v0.88.md`, `releases/v0.84-t7.md` (their process
  and numbering; ours is series 1.0.1). Section in `docs/history/upstream-history.md`. `waverider_code.json` regenerated on the
  sandbox (`gen_perc_asm.py`, `gen_waverider_sharc.py --assemble`, `DNFW_MOD_DATE=2026-12-05 gen_waverider_code.py`: only
  `waverider_code.json` changed; the PERC and SHARC files came out identical, so the DSP is unchanged; the section 7 size was not measured again).
- **Checks (sandbox, relevant steps only, on a test build DN2wishes_v1.0.1_12-05_up088_7be7e449_TEST.syx, sha256
  ff04b29392cd58420ef08b6a2a2b00991e519984c166c6dd57ff078864eff9cd, deleted from the sandbox with the run, not a release):**
  PASS: preflight, code-fresh (ColdFire and SAFE MODE code current), reset-quiet, early-ro, rebuild, dsp-identity, hwrules,
  symbols, coldfire, overbridge, rammap, boot, flexcore (32/32). **NOT RUN, by the User's decision (the gate was stopped):
  flex (its coupled run had been going for over 45 min), flexrestart, linkread, pools (the step for this merge's
  change), and the unit tests.** flex failed once only because the cached engine-init snapshot was missing; it was built and the rerun was stopped. Nothing
  failed on the code. Peaks: 0.6 GiB (preflight steps), 3.4 GiB (flexcore), the coupled flex run about 2.9 GiB, at 8 CPUs, 16 GiB cap, nice 19.
- **Unverified:** the recorder behaviour itself (new project records, a loaded project's takes, NO ROOM / NO SLOT screens), on the
  emulator (`pools` not run) and on the DN2 (nothing tested on hardware).

## Wishes 1.0.1 upstream v0.86 LEAN + v0.87 FLEXFIX merged (6 Dec 2026, branch claude/up087; not on main, not flashed, no build sent)

- **Taken (FLEX, v0.86 + v0.87):** the Octatrack's recorder trigs: a one-shot belongs to the track (one bit a track in RAM;
  one take spends every one-shot of the track in every pattern; YES YES on FLEX REC and a project change re-arm); a
  recorder trig into its own running take starts it again (none refused); v0.87's fixes: the restart was refused because
  another command's echo made the take look manual (`rt_buf_live`), a manual recording is saved once, no trig refused NO
  ROOM while the room is worked out, one-shot re-arm and last-step-of-a-pattern fixes. `csrc/sampler/rec.c`, `rectrig.c`
  merged without a conflict; our link, protocol and command ids untouched. The ColdFire chunks were regenerated
  (`gen_waverider_code.py`), so `waverider_code.json` moves in every address after `rec.c`. Gate: `flexrestart` (new) and
  `flexcore` extended, `emu_coupled_flex.py --restart`, `emulib/panel.py` `EMU_EXACT=1` (a diagnostic, never set by the gate).
  `docs/design/sampling/flex-design.md`: upstream's section v0.86.
- **LEAN (lighter sample voices) NOT taken, ours already has it:** the DT2 reader's tables lie in L2 since 2026-11-12
  (`SMP_TABLES_L2`, decimator in L1); upstream's other L2 address, `smp.asm`/`smp.json`, `dsp.py`, `live.py`,
  `sharc_code.json` and test edits were left (ours wins). **The DSP is unchanged: section 7 is 1,048,446 B, 129 B under
  `lzma7.MAX` (1,048,575), measured on the merged build; nothing was cut.** `smpcost` taken and adapted: bounds are ours
  (per voice and block, measured: estimates 9,957 GRID .. 10,360 WERP; DDR -24; STRETCH, ours alone, 5,304 and 158),
  limits 300 DDR accesses and 12,000 estimated cycles; it fails a return of the tables to DDR.
- **Not taken:** upstream's `CLAUDE.md`, `VERSION`, `FIRMWARE.md`, `releases/v0.86.md`, `releases/v0.87.md`, `site/`
  (their process and numbering; ours is series 1.0.1). Sections in `docs/history/upstream-history.md`.
- **Checks (sandbox, relevant steps only, no full gate; build DN2wishes_v1.0.1_12-06_0a087000_TEST.syx, sha256
  429a9f7112303dca1abd5a4006214fa5a3464ae8a165809e850cc13ed873592e, built from the merged tree, not a release):** PASS: preflight,
  code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, rammap, boot, engine, machines, fuzz (the
  build's own snapshot), flexcore, flex, flexrestart, flexlag, flexlag0, sharc:flexlevel, sharc:stockout (Elektron's
  DSP bit-identical), sharc:smpcost. **flexplay (a feature step): its standing known issue, unchanged in kind (P3, the render is not the take at the note's pitch; corr 0.0138), not blocking.** Unit tests: 3 failed, 1066 passed, 30 skipped, 25 errors, **the same 3 + 25 on main
  964748c1** (test_inserts_c and test_fxpage: `ram_ok` undefined in the host harness; test_sampler's host tool), not this merge.

## Wishes 1.0.1 USB CUE, checkpoint B: guest test build (5 Dec 2026, 2d0e1610, branch claude/usbcue; not flashed)

- **File:** DN2wishes_v1.0.1_usbcue_2d0e1610_GUEST.syx (SHA-256
  2d0e1610a350d5362d8f58f65ef095eb2c6d1c23268402a1d8c8a4f958375690), a guest for a +Drive slot (NOBOOT), built from
  claude/usbcue 7fdb2584 on main cebaf275. No CLEARED TO FLASH: only the steps relevant to the change ran, each
  `ship_gate.py --only` on the sandbox (results below). Image: 2,095,447 of 2,097,152 bytes (1,705 to spare).
- **USB CUE's 4 channels to a computer** (the User, 2026-12-05): in USB CUE, a high-speed host (a computer) gets four
  input channels: 1-2 the main mix as in USB AUDIO/MIDI, 3-4 the cue mix (MIX and VOL applied). Choosing USB CUE with
  a computer plugged makes it enumerate again to see the 4 channels. jank and the FM-1 (full-speed hosts) keep 2
  channels, the cue mix, as before. USB AUDIO/MIDI stays stock's 2 channels byte for byte.
- **Cue mode with a Launchpad on the host** (the User, 2026-12-05): a Launchpad declared by the host (LIVE ON bit 0,
  e.g. the FM-1 with a Launchpad on its hub) no longer refuses the click and a half. The DN2's keys and the
  Launchpad's cue pads set the same cue: the last one wins.
- **SAFE MODE's Wishes half removed** (the User, 2026-12-05, for room; Multitone replaced SAFE MODE). What the User
  loses: **a Wishes flashed directly as the OS has no STOP recovery of its own any more** (STOP held alone at power-on,
  and the automatic SAFE start after a failed start, are gone); a guest keeps stage 1's STOP at power-on and its
  failed-boot counter. **The 7D 02 "stock section 7" sender gets no answer** (the builder page had already stopped
  offering it; `scripts/stock7_cli.py` sends it with no reply now). The `safeboot` gate step went with it. The SAFE
  MODE kernel still ships, unused.
- **Room** (the 2 MiB upgrade buffer): the SAFE MODE cut frees 1,717 bytes; small trims in the full-speed audio code
  (202) and one copy each of identical helpers (202) pay for checkpoint B.
- **Checks (emulator, sandbox, a partial run, never a gate pass):** every step PASS on this exact file: preflight, code-fresh, rebuild, dsp-identity,
  hwrules, symbols, coldfire, overbridge, safeboot-table, boot, bootpoison, linkfast, usbfs, usbcue4 (new), cue (with
  the Launchpad facts), usbnote, livectl, linkread, pools. Unit tests: 69 passed (usbfs, devtest_usbcfg, meter_quiet,
  safemode, gate_run_parts, mt_cli_end). Failing the same on main cebaf275, not this change: pagedots, tune, perform,
  usbstall, test_lib_ceiling, test_help_page (3), test_web_one_mode, test_flash_cli (collection).
- **To check on the DN2:**
  1. Install into a slot, pick it, power on: the DN2 starts; USB CONFIG shows OVERBRIDGE, USB MIDI, USB AUDIO/MIDI,
     USB CUE, REMOTE CONTROL.
  2. A computer: choose USB CUE in USB CONFIG with the computer plugged. The computer sees the Digitone again with
     4 input channels; record all 4: 1-2 the main mix, 3-4 the cue mix (cue a track with FUNC clicked then held +
     [TRIG]; MIX knob A, VOL knob B change 3-4 only).
  3. USB AUDIO/MIDI on the same computer: 2 channels, as stock.
  4. jank: USB CUE (AUTO) as before, 2 channels, the cue mix heard on jank.
  5. The FM-1 with its Launchpad: USB CUE (AUTO); FUNC click and a half enters cue mode.

## Wishes 1.0.1 test build: no FPU code (5 Dec 2026, 9ffeda7c, claude/nofpu; not gated in full, not flashed)

- **Fixed: Chorus TYPE JUNO, or a changed XDLY/FDN8 value, crashes the DN2 (EXCEPTION V0B); fixed in 1.0.1.** The
  DN2 showed `EXCEPTION DS0062 / V0B M5 P46A7481C`: vector 11, Line-F, at fxp_words + 2 (v1.0). The DN2's ColdFire
  is an MCF5441x, which has no floating-point unit (NXP MCF5441x Reference Manual MCF54418RM rev. 5, Table 3-9, D0
  hardware configuration, bit 12 FPU: "0 FPU execute engine not present in core. (This is the value used for this
  device.)"). The send pages' second page (csrc/fxpage/fxp.c fxp_words) was float C, compiled for -mcpu=5475 (a V4e
  with an FPU) into 48 FPU instructions; the emulator's m68k core has an FPU and ran them. fxp_words ran as soon as
  fxp_active() said 1: JUNO on the Chorus page, or any page-2 value of the Delay (XDLY) or Reverb (FDN8 / LONG)
  pages off its default.
- **The fix:** fxp_words in integers only: each float32 operation is the exact integer result rounded to 24
  significant bits (to nearest, ties to even), the constants (scripts/gen_fxp_derive.py) exact at 2^-31. The words
  the DSP gets are the same bits for every value 0..127 of every knob: against the design (numpy float32) and the old
  float C (host, no fused multiply-add), and the ColdFire code itself run in Unicorn, STOCK and JUNO
  (test/test_fxpage.py).
- **Every ColdFire chunk scanned for FPU instructions** (each function from its own start): in v1.0 and main only
  fxp_words had any (48); the Wishes asm, machines and filter chunks, Multitone's stage-1 kernel and debug chunk,
  SAFE MODE, the boot stamp and lfowaves' code have none. Now none anywhere.
- **Guards so it cannot come back:** the C build (dnfw.patch.cbuild) refuses an FPU instruction (first word
  0xF2xx / 0xF3xx) in its link and any of libgcc's soft-float helpers; the gate's ColdFire step
  (scripts/check_coldfire.py) refuses one in every CODE chunk's code (it fails v1.0 12ca3637 at 0x46a40000..
  0x46a9ce80, fxp_words); test/test_fxpage.py traps any FPU instruction the C chunk runs, as the DN2 does (v1.0's
  chunk: 0x46a7481c, the DN2's PC), with a planted control. The Machinedrum's screen graphics chunk (0x46af0000,
  bitmaps and fonts, never called) is now listed as data in the gate (two of its words read as F-line).
  -msoft-float was measured and not taken: it changes integer code too.
- **File:** DN2wishes_v1.0.1_12-05_nofpu_TEST.syx (SHA-256
  9ffeda7cab710c8121d28cee7ea9d0d4b1064f12052528cf944d02f32b4b830e), NOBOOT, main 63302567 (the inserts fix) + this
  fix. Size: the C chunk's code +124 B (fxp_words and its helpers), its image the same 539,160 B (the 2 KiB-aligned
  data does not move). Room: 190 bytes left in the 2 MiB upgrade buffer (main: 291; this fix costs 101 bytes
  packed). The DSP program is main's byte for byte.
- **Checks (sandbox, `ship_gate.py --only`, on this file; a partial run, never a gate pass):** preflight,
  code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire (every CODE chunk's code: no scale-8, no FPU
  instruction; MAIN OS against stock), overbridge, boot, insowner (8 facts), insmove (6 facts): PASS.
  test/test_fxpage.py (19): PASS (and test/test_patch_area.py before the merge). No full gate (one per batch).
- **On the DN2:** nothing yet. To check there: Chorus TYPE JUNO, and each XDLY / FDN8 page-2 value turned, no
  EXCEPTION.

## Fix: the inserts come back with their own project (5 Dec 2026, branch claude/insfix; no build sent, not flashed)

- **Seen on the DN2:** TAPE on T2-T5 came back after reboots and a power cycle on a 16 FM TONE project that never
  had them. The inserts' working copy (their record 128, written 2 s after a knob edit) was loaded at every
  power-on, whatever project stock came back with; stock restores its own working state, which can be another
  project (a crash before stock wrote it, a LOAD in stock 1.12 or a Multitone guest).
- **Now:** every inserts record names the project it was written for (the slot stock calls active, -1 for an unsaved
  one). At power-on the working copy is loaded only when it belongs to the project stock came back with; otherwise
  that project's saved inserts, otherwise every slot OFF. Unsaved insert edits of the same project still survive a
  power cycle; SAVE, LOAD and NEW behave as before, with the same +Drive writes. A working copy written by an older
  build is not trusted once (the active project's saved inserts load instead). Not told apart: two unsaved NEW
  projects.
- **Checks (emulator, sandbox, each `ship_gate.py --only`; a partial run, never a gate pass):** the preflight group
  (preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge), boot, `insmove` (6 facts)
  and `insowner` (new, `scripts/emu_ins_owner.py`, 8 facts: today's case, the unsaved edit kept, an old working
  copy refused, SAVE / LOAD / NEW, the same +Drive writes): PASS on the NOBOOT build b567e710 (sha256
  b567e710a49c3552bca6bac11da273cddd7cf3a8533f20035af0b8b82a501fbc). Negative control: main's store.c in the same
  harness brings TAPE back on project 3 (fact 3 fails). Room: 291 bytes left in the 2 MiB upgrade buffer (main:
  391; the change costs 100 bytes packed).

## Wishes 1.0.1 USB CUE, checkpoint A: guest test build (5 Dec 2026, 09e52c22, branch claude/usbcue; not flashed)

- **File:** DN2wishes_v1.0.1_usbcue_09e52c22_GUEST.syx (SHA-256
  09e52c2216498df309129d9b5e4ff110a80ff74e1c7f93a8cc5bbb440c00a121), a guest for a +Drive slot (NOBOOT). No CLEARED TO
  FLASH: only the steps relevant to the change ran, each `ship_gate.py --only` on the sandbox: preflight, code-fresh,
  rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, linkfast, boot, usbnote, cue, livectl: PASS. Image:
  2,097,063 of 2,097,152 bytes (89 to spare).
- **USB CUE, an explicit mode** (the User, 2026-12-05): USB CONFIG has four rows, OVERBRIDGE, USB MIDI, USB AUDIO/MIDI,
  **USB CUE**, then REMOTE CONTROL; the tick shows the row that is active now. USB CUE is stock's USB AUDIO/MIDI underneath
  (saved as stock's 2 plus a Wishes bit: stock 1.12 or an older build reads USB AUDIO/MIDI). Cue mode can be entered
  whenever USB CUE is active (no more "the host reads the audio" condition); a Launchpad host still owns the cue.
- **jank and the FM-1 switch to USB CUE by themselves**, now from a saved USB AUDIO/MIDI too (before: OVERBRIDGE and USB
  MIDI only); USB CONFIG then shows **USB CUE (AUTO)**, and the saved row comes back on unplug. A row chosen by hand
  while switched sticks (before, the unplug went back to the old row).
- **VOL (knob B) is applied on the DN2, for every host** (cue_usb's gains x VOL / 127). The jank and Optimist (FM-1)
  sides must stop applying it themselves, or it is applied twice.
- **The notes:** "USB CUE" when the switch is made, "USB AUDIO/MIDI" when a saved USB AUDIO/MIDI comes back.
- **Emulator finding:** a row's YES in USB CONFIG (stock's own USB AUDIO/MIDI row as the control, and USB CUE alike)
  stops the emulator: stock's teardown waits on ENDPTFLUSH (0xfc0b01b4, bit 17), which the emulator never clears
  (PC 0x400043a0; 500 ms of emulated time took 994 s). The real controller clears it; the checks call stock's setter
  and usbcue_choose directly, with the mode already 5 (no teardown).
- **On the DN2, to check:** USB CONFIG's four rows and the tick; USB CUE chosen with a computer, cue mode entered (FUNC
  click and a half); jank on a saved USB AUDIO/MIDI shows "USB CUE (AUTO)" and the note, unplug gives USB AUDIO/MIDI
  back; VOL heard on jank (applied twice until jank stops applying it).

## Wishes 1.0.1 test build (5 Dec 2026, 6e0eeabb, upstream v0.81..v0.85 merged; not gated in full, not flashed)

- **File:** DN2wishes_v1.0.1_12-05_up085_TEST.syx (SHA-256
  6e0eeabb25732efea1134a269faf49e5dc9293bbcd69a3a140c6a2025abf0b36), branch claude/up085 (main 2ba4e5b8 + upstream
  v0.85). No CLEARED TO FLASH: only the steps relevant to the merge ran, each `ship_gate.py --only` alone on the
  sandbox, on this file's snapshot.
- **Checks:** preflight (25 checks: code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge,
  safeboot-table), boot, jump (with upstream's boot read-out run), popup, readout, banks, autopv, drive, drivenav,
  samplist, slice, pools, recorder: PASS. mirror, linkread and link16 failed first in their harnesses (mirror tried
  32 sounds for our 59 types; linkread expected link 9; link16 could not find three of upstream's LOAD TO PROJ
  names, lost from the export lists in the merge). Fixed and rerun alone: PASS (mirror: 59 types on 64 sounds).
  unit: 1089 passed, 1 failed (test_linkread still asserted link 9); fixed, that file rerun: PASS. The firmware
  file did not change through these fixes (same sha256).
- **From upstream (docs/history/upstream-history.md):** the power-on record (hold PTN, then FUNC + NO: BOOT B F R H K
  on stock's pop-up, read-only), the `mirror` gate step (every one of our 59 machine types through stock's own SAVE
  and restore of the working project), LOAD TO PROJECT takes every ticked sample (queue 512), POOL FULL said in our
  message box ("FULL: n NOT LOADED"), the sample link's TAILS / FTAILS / PEEK (ours are 81, 82, 83: link 10), a
  quicker +DRIVE browser.
- **Not taken:** upstream v0.85's previews at the sample's own pitch. Its DSP part does not fit: the uploader takes
  1,048,575 B of DSP program unpacked, main's is 1,048,446 B, the stepped preview made it 1,049,366 B (measured) and
  the build was refused. A 44.1 kHz sample still previews about a semitone and a half sharp in the +DRIVE browser and
  the slice editor (on a track it plays at its pitch). The DSP program is main's byte for byte.
- **Nothing of ours lost:** every line main added since v0.80 is in the merge or changed on purpose (each change
  listed with its reason), unexplained losses: 0.
- **On the DN2:** nothing yet. To check there: the BOOT read-out after a power-on; LOAD TO PROJ with 20+ ticked; a
  full pool; the Multitone manager's sample tools against link 10.

## Multitone 1.0.1 (5 Dec 2026, stage 1 9b61977c, CLEARED)

- **File:** DN2multitone_v1.0.1.syx (SHA-256 9b61977ca11b72aeb40ed092aa2751048fe622333b1df4e1060c3e9c1c5644b9),
  stage 1 of main 2ba4e5b8. The full stage-1 gate (`ship_gate.py --profile stage1`, sandbox, the Wishes guest
  v1.0 12ca3637): **CLEARED TO FLASH**, 9866 s, no known issues. Not flashed yet.
- **The install box on the DN2's screen**, the same as Wishes': while the web manager or the installer writes a
  slot, stage 1 shows "INSTALLING SLOT n  42%", then "CHECKING SLOT n", then "INSTALLED SLOT n" or "INSTALL FAILED"
  over the page. Its code lives in the debug chunk (the stage-1 kernel has no room left); new gate step `rx-box`.
- Offered in Multitone's installer (the multitone repository's site/multitone.json, 0722d29, not pushed yet).
- **To check on the DN2:** install a build into a slot from the web manager and watch the box go through its
  four lines.

## Wishes v1.0 (5 Dec 2026, 12ca3637, the first release)

- **File:** DN2wishes_v1.0.syx (SHA-256 12ca3637ffa4c5a70ceca4f8c0d6db6aa4f7d3dc0ed1fbf07ebe5f395b727670), main
  8864541d's firmware (main 555457a8 builds the same file). On the builder page (wishes/v1.0, code zip 1c6d557c).
- **Its clearing, the User's decision (5 Dec):** the per-step results on this exact file, not one ship_gate.py run.
  gate9 (sandbox): 189 of 192 steps PASS; readout, dialogs and mixcpu failed there, and the cause was measured in the
  checks, not the firmware (dialogs: the harness's first USB request ran on its own stack, outside any task, and a
  task switch saved that stack; readout: its wait ended before stock's countdown did; mixcpu: one limit for the UI
  pass's phase plus the draw). With the fixed checks (claude/gate9-fix 0679b9d5) all three PASS on 12ca3637, and
  dialogs PASS on the 827f0350 control. The short checks gate9 never reached its final pass with: 25 PASS. flexplay (a
  feature step), rerun alone on this file: its known issue of gate5 and gate7, unchanged (corr 0.1109, head 39.0).
- **On the DN2:** the drum AMP fix measured on its branch build (silent machine switches); this file in slot 1 boots,
  healthy state 5. The VOICE-held + USB SysEx check and DRUM with AMP ON: before the push.
- What is new since the last test builds: the cue screen (routing, MIX/VOL kept, crossfade, [TRK] purple), the drum
  AMP fix, Multitone stage 1's read-only question (releases/v1.0.0.md).
- **Known issue (found 5 Dec on the DN2):** Chorus TYPE JUNO, or a changed XDLY/FDN8 value, crashes the DN2
  (EXCEPTION V0B); fixed in 1.0.1 (FPU instructions in fxp_words; the MCF5441x has no FPU).

## Multitone 1.0.0 (5 Dec 2026, stage 1 7c56e825, CLEARED)

- **File:** DN2multitone_v1.0.0.syx (SHA-256 7c56e825a9dd1e15b5a18b572948abea6a99dcfd38c38ede7f34bddeed6f5a7d),
  stage 1 of main 8864541d. Flashed on the DN2 4 Dec by Claude (flash_cli, YES through the remote UI) on the User's
  "flash it now". The full stage-1 gate after (`ship_gate.py --profile stage1`, sandbox, main 8864541d, the Wishes
  guest 12ca3637 of the same tree): **CLEARED TO FLASH**, 6944 s, no known issues; byte for byte the flashed file.
- **Loading a Wishes project from stock 1.12** shows only the slot check's question again, "MADE WITH WISHES 1.0 /
  OPEN READ-ONLY? Y/N" (YES: the project opens write-protected, SAVE AS works; NO: nothing loads). The type guard's
  own window, its every-slot hold and its deferred power-off write are removed; it keeps only the SAVE that keeps an
  untouched sound's machine type (B2). On the DN2 (5 Dec): a project saved with Wishes, loaded from stock and answered
  NO, checked by the User ("it works"); stock stayed on UNTITLED.
- Offered in Multitone's installer (the multitone repository's site/multitone.json, its first cleared build;
  merged there as af071c8, not pushed yet).

## DN2 slots (5 Dec 2026)

- On the User's request the DN2 holds only the Wishes build to be released: slot 1 = main 12ca3637
  (DN2wishes_v1.0.0_main_12ca3637_TEST.syx, SHA-256 12ca3637ffa4c5a70ceca4f8c0d6db6aa4f7d3dc0ed1fbf07ebe5f395b727670:
  the v1.0.0 candidate with the drum AMP fix and the cue screen), booted, healthy state 5; slots 2 and 3 forgotten.
  Its full gate (gate9) did NOT clear: dialogs, mixcpu and readout failed (all passed on main af5ecb2d); the cause is
  being looked for.

## Our notices in the message box (3 Dec 2026, TEST build, main 3feb6253)

- **File:** DN2wishes_v0.80.1_12-03_linknote_3feb6253_TEST.syx (SHA-256
  d8f1155b4d12481dfcbd3c5dde1fe0b564adcd8c64d0a7869840222d68c229f0), firmware of main 3feb6253. Not gated; installed
  in Multitone slot 1 on the DN2. Guest quick checks, PASS: preflight, code-fresh, rebuild (byte for byte), coldfire,
  boot from reset. Not run yet: stage 9's link part and the keyboard-hold step (with the batch's full gate). On the
  DN2: all three notices show in the box.
- **LINK: START AT BAR, KB HOLD ON / OFF and DIRECT JUMP ON / OFF** now show for 2 s in the centred message box that
  live control's MESSAGE and the USB notes use, instead of stock's small title-bar line, which menus and our overlays
  hid. The User asked for one popup layout everywhere (2 Dec); the USB notes were moved then, these three now.

## Launchpad notes and playhead with MIDI out, SRAM round 2, DSP reply double buffer (3 Dec 2026, TEST build, main 373ebd28)

- **File:** DN2wishes_v0.80.1_12-03_lppush_2c15f536_TEST.syx (SHA-256
  74db6585b123694ac9453285fb90a4ddf4e0b0acbb47fbabed5f35e1a0ec0ab3), firmware of main 373ebd28 (the last commit
  changes a test only). Not gated; installed in Multitone slot 1 on the DN2. Relevant steps only, PASS: the preflight
  group, boot, bootpoison, usbnote, usbstall (rx, tx, box, lease; its panel part fails on 3226d999 too), the livectl
  stages up to pages (the rest not run). On the DN2: the Launchpad's NOTE mode follows the sound "much better".
- **Live control notes and playhead leave with MIDI out:** the note push (47) is sent in the same MIDI-out pass as
  stock's own MIDI notes, when the note sounds (before: once a screen pass, about one step early). New: the playhead,
  cmd 79 STEP PUSH, at every step change (empty steps too), on the same schedule, while LIVE ON's bit 2 asks for it.
  LIVE STATUS protocol 16. jank must be updated to use the playhead.
- **SRAM round 2 B** (main 070e8834): the Overbridge ring of 12, the LFO state and matrix rows in on-chip SRAM, the
  live tables in mode-keyed homes. On the DN2: −3.2 % of the CPU with no notes, −4.2 to −4.6 % playing.
- **The DSP reply double buffer** (main b19d36a2): the DSP's reply swaps between two buffers instead of a 2,748-byte
  copy a frame. Not measured on the DN2 yet.

## Upstream v0.80 PREVIEW merged as v0.80.1 (2 Dec 2026, TEST build, branch claude/up080)

- **File:** DN2wishes_v0.80.1_12-02_up080_08400706_TEST.syx (SHA-256
  3c1bc9f39f8de06c2d290f74b7ab97c2f9e1d2b26b33619bde9be070c5fb8f3b), from claude/up080 08400706. Not gated, not
  sent, not on the DN2. Relevant steps only, on the sandbox server (its own ui800M-v014 snapshot), PASS: the
  preflight group, rammap, boot, bootpoison, machines, engine, fuzz, jump, popup, readout, autopv, drive, drivenav,
  drivemove, keepsamp, recdialog, question, dialogs, slice's editor (slicefine), samplist, alloc, multisel,
  recorder, link16; unit tests of the settings (usbcfg, live select, load budget, waverider mod) 50 passed. Failing
  on up079's build too (not this merge's): slice's "YES after FUNC + LEFT" fact; two static text checks of jump.c
  in test_devtest_usbcfg / test_live_select (stale since the WSET move of 25 Nov).
- **AUTO-PREVIEW** (upstream's, merged into ours): the browser's action menu has a last row, AUTO-PREVIEW, with a
  tick box (the Digitakt II's), in +DRIVE and PROJECT RAM; it turns the same setting FUNC + YES turns in +DRIVE. The
  setting stays over power-off. Ours kept: a sample plays once the cursor rests on it (no burst of starts or +Drive
  reads while scrolling); from upstream, a held arrow plays nothing until it is let go.
- **SLCE and LEN read-outs** on SLICE and GRID tracks: "Slice Select=7", "Slice Length=1" in the title bar, stock's
  own pop-up.
- **Stock's title-bar pop-ups over our pages**: KB Octave and every "Name=value" read-out (and the page names) show
  over the RECORDER, SLICE and the other pages of ours, as over stock's; not over the browser or the sample list.
- The browser's action menu scrolls past six rows.

## Upstream v0.77 LIGHTER, v0.78 ONEVOICE, v0.79 MOVES merged as v0.79.1 (2 Dec 2026, TEST build, branch claude/up079)

- **File:** DN2wishes_v0.79.1_12-01_up079_841c6ee4_TEST.syx (SHA-256
  8d4418796d4081c3df3df72e4c53524819450cf90f6dd3193c094819d85a012c), from claude/up079 841c6ee4. Not gated, not
  sent, not on the DN2. Relevant steps only, on the Mac bench (4 CPUs, 12 GiB, its own ui800M-v014 snapshot), all
  PASS: the preflight group, rammap, boot, bootpoison, machines, engine, fuzz, paravoice, dronehold, voices1,
  slides, keepsamp, recdialog, dialogs, question, linkfast, recorder, link16 (with the six MOVE checks), flexlag,
  flexlag0, mute; test_libtree.
- **ONEVOICE:** a track switched to PERC, SLICE or a Monomachine machine (any Monomachine host, ours too) starts on VOICES 1 (VOICE SETUP's own
  setter); between those machines, and on a pattern load, VOICES stay.
- **MOVE and MOVE FOLDER** on the +Drive library (link 9 here: commands 77 and 78; upstream's 32 and 33 are our TLM and
  test channel). The manager has no move yet.
- **Lighter frames, the worst case only:** the sample voices found in one scan a frame; MUTE SRC's kit read once; the
  step builder reads every lock kind of ours (SLD, SLEN, REC, ENV2, the inserts, FILTER 2) in one pass over the lock
  records instead of 31. Upstream's idle skips are not taken (the smoother's, MUTE SRC's, the sampler pass's,
  PERFORM's, microtuning's).
- The SMP tag is gone from the sample machines' box (stock's SYN shows).
- Our dialog rule kept (already a superset of upstream's); upstream's check runs as gate step `recdialog`.

## Multitone stage 1 of claude/fmlist cae1dc21: the FIRMWARE list, layout D (2 Dec 2026, TEST flash)

- **DN2multitone_s1_cae1dc21_TEST.syx** (SHA-256 d210882f12fb9a256c02ec439cfb96d684c244a39224b72b8c8b5374a337109c),
  merged to main as c938fc18. Flashed 2 Dec by Claude (flash_cli, YES through the remote UI) on the User's "flash
  now", on its relevant checks before the full gate (the User's decision): preflight, code-fresh, rebuild, coldfire,
  rammap, boot, early:menu, s1:play/play0/play1/play3/play62/playbad, s1:fm_move/fm_pick/fm_stock/fm_no/fm_timeout/
  fm_held/fm_deep/fm_bounce, s1:panelquiet:fm_pick: all PASS (sandbox). Pick 0 + restart, flash, pick 1 + restart:
  the Wishes guest in slot 1 booted, healthy state 5.
- The full stage-1 gate after (`ship_gate.py --profile stage1`, sandbox, main 431fa5ee: layout D + the guest's boot
  bar): **CLEARED TO FLASH**, 114 checks, 7548 s, no known issues; its stage 1 is byte for byte the flashed file (same
  SHA-256). A first run on c938fc18 had stopped at 29 min with no verdict (an SSH drop broke its output pipe).
- The Wishes guest's boot bar (main 431fa5ee, a guest change): it no longer stops at ~67 % after the DSP upload; it
  moves through stock's project load to the UI (emulator: 97-98 % before the UI, 100 at it; guest quick checks PASS).
  Not yet seen on the DN2.
- The FIRMWARE list (PLAY held at power-on), layout D, chosen by the User from four drawn layouts:
  `1.12 + MULTITONE` is slot 0, the first row ("1.12 + multitone should be slot zero"); each row shows the number,
  name, version and the full build date with the year ("date in full ! with the year too please"); the selected
  slot's note is on the bottom line, drawn once the cursor rests 0.3 s, so arrow presses redraw no more than before.
  A two-line selected row was tried first and dropped: it slowed the early menu enough to lose quick taps.

## Multitone stage 1 of main e63d8b32: the slot-header recorder (30 Nov 2026, TEST flash)

- **DN2multitone_s1_e63d8b32_TEST.syx** (SHA-256 bb393c2c18a40256a420d31c7a8872183c12ec6e04de2b290d3242b46a0118e8):
  the full stage-1 gate (`ship_gate.py --profile stage1`, on the sandbox) printed CLEARED TO FLASH (7418 s, every step
  passed, no known issues; the guest's quick checks passed too). Flashed 30 Nov ~16:50 by Claude (flash_cli, YES
  through the remote UI), on the User's "flash": pick 0 + restart (a guest refuses OS upgrades), flash, pick 1 +
  restart (the Wishes guest booted again, healthy state 5; slots 1 and 3 unchanged).
- Adds the slot-header recorder (MTHL, sector 0x4D80E0, `docs/design/multitone/hdrlog.md`): before any receiver
  (stage 1, or Wishes as a guest or as the OS) clears or writes a slot header (BEGIN, BEGIN2, FORGET, REMOVE FIRMWARE,
  END), it stores an entry: the command, the slot, who answered, the stage 1 build, the time since power-on, a boot
  tag, whether the header was valid before. The last 16 are kept. Read with `mt_cli.py hdrlog` (7D 03 command 15 LOG,
  capabilities bit 4). Stage 1's copy lives in its debug chunk (the kernel had 112 bytes free; 16 now).
- Host side: an unanswered END no longer hangs an install. mt_cli and the web manager ask INFO, resend END while the
  receiver still waits, or read the slot's header when it has closed (`test/test_mt_cli_end.py`, `web_mt_check.mjs`).
- On the DN2: stage 1 answers capabilities 31 and LOG reads the recorder (7 entries already, from the Wishes guest).
  The 28 Nov header loss is not reproduced; the recorder is there to name its cause the next time.

## Multitone stage 1 of main ef25210b, gated (30 Nov 2026, TEST flash)

- **DN2multitone_s1_ef25210b_TEST.syx** (SHA-256 5d4c0d1bb0e7c67562c7c14625eb73712923e9175eae597710f4705f3d555551):
  the full stage-1 gate (`ship_gate.py --profile stage1`, on the sandbox) printed CLEARED TO FLASH (7432 s, every
  step passed; the guest's quick checks passed too). Flashed 30 Nov ~10:05 by Claude (flash_cli, YES through the
  remote UI), the User's "flash". The DN2 was on guest slot 3, which refuses OS upgrades by design: Claude set pick 0,
  restarted into the flash, flashed, then set pick 3 back and restarted (it booted the guest again).
- Firmware change from 7a1d1113: only the debug channel's PEEK list. Also on main: the emulator's early:menu check
  follows the keys fix (`60 01` every 20 ms, the level read; 96/96 PASS), test code only.
- Open, not Multitone's stage 1: the CPU load of the Wishes guest (modulation ~34 % of the CPU, measured 29 Nov;
  with the wishes session), the install END hang, the 28 Nov slot header loss, the track-9 buzz.

## Multitone stage 1: the firmware list fixed, slot notes, debug channel (29 Nov 2026, three TEST flashes)

- **DN2multitone_s1_3fd10aa9_TEST.syx** (SHA-256 e7684636ce0ce11f56e6efff9ad43f4e39e3d35169a455f5fba4a5026095ed33),
  flashed ~15:00. Full stage-1 gate: **CLEARED TO FLASH** (104 steps). Adds: the "MADE WITH … / NEW PROJECT?" question
  shown cleanly in 1.12 + MULTITONE (was redrawn every pass without being drawn: a garbled screen, keys looked dead),
  the debug channel in 1.12 + MULTITONE (Wishes' test channel: screen, keys, PEEK), the jump route allowed under it.
  On the DN2: the question clean, page keys work after the answer.
- **DN2multitone_s1_bb55d4af_TEST.syx** (SHA-256 212d640c75a4f8bf8db84f5f889a2d918335c9907769f9ab4c6569c88496345c),
  flashed ~17:00 on its quick checks by the User's decision (gate after). Adds: slot notes (protocol 7: NOTE 14, a note at
  install, one small-font line per slot in the firmware list), a first PLAY-list keys fix. On the DN2: notes shown; the
  list's keys still dead.
- **DN2multitone_s1_7a1d1113_TEST.syx** (SHA-256 3d1b6b7f3f388e1fea69877a6d0336651f35115e3416a3617a7c3719acd5c47a),
  flashed ~18:20 on its quick checks and six list/start emulator steps, by the User's decision. Cause measured on the DN2
  (debug channel): with the panel's change reports (`60 00`) PLAY's release never arrived, so the list stayed in "PLAY
  held" and ignored every key. Fix: the list asks the panel's full key state (`60 01`) every 20 ms and debounces the
  level, as the old list did. Title "MULTITONE FIRMWARES". **On the DN2 (the User): arrows, YES/NO and the title work.**
  Merged into main ea9dff55; main's stage 1 differs only in the debug channel's PEEK list (58bac5bc).
- **Slots now:** 1 = Wishes guest of main 85bdc6fd (SHA-256 4a125db0f5b175ba24c3944a47219fcc9396c624dabc269f499f25a62af250b6,
  quick checks PASS, note "main 85bdc6f", picked); 2 = wishes culte's USB audio test (on hold).
- **Known issues:** the full stage-1 gate on main is running (two earlier runs were cut: a broken gate folder, then the
  sandbox server's reboot); an install from 1.12 + MULTITONE once got no END answer (not reproduced); the 28 Nov loss
  of slot headers is not explained; a track-9 buzz is open.

## Wishes guest v0.76.1 with live control PAGES (29 Nov 2026, TEST build, guest only)

- **File:** DN2wishes_v0.76.1_11-29_lploops_7647746d_TEST.syx (SHA-256
  82e20267dc3f120ded1e030ee57f8643fa93f7afbfa11bd56e710669f85c263d). For a Multitone +Drive slot only (stage 1
  ba801720 in the flash); not for the flash as the OS.
- **Source:** main 7647746d (claude/lp-loops merged: live control PAGES, command 67, the Launchpad's loop selector:
  the played-page set, STEPS' mapped played step and mask byte, LIVE STATUS protocol 9).
- **Checks (emulator, relevant steps only):** emu_live_ctl10, the build and the stock control, twice (before and after
  merging main's wquestion): PASS both times. Guest quick checks on this file: preflight group, ColdFire,
  Overbridge, boot from reset: PASS.
- **Not run:** the full `ship_gate.py` (no CLEARED TO FLASH), the brick-risk set for an OS flash, the stock-fault
  step set. The one full gate runs after the batch of merges.
- **On the DN2:** not tested yet.

## Multitone stage 1 (early decision, nobs2 B2) + Wishes guest, on the DN2 (29 Nov 2026, TEST builds)

- **Files:** DN2multitone_s1_ba801720_TEST.syx (SHA-256
  35458dcbb4dc8cefb04b242da1bc83bb3bd10068152f91dc0b6382cc4e935519, in the flash) and
  DN2wishes_v0.76.1_11-28_le_ba801720_TEST.syx (SHA-256 b43248f8ccb973e16621a51bca5efc9248986aeb21160b0a0b44df913c03b30d,
  Multitone slot 2).
- **Source:** main ba801720. Stage 1: the early decision before stock starts (nobs2 B2, read-only polled drivers,
  hardware put back on every exit), LOCK, the ERASE 12/13 executor, MTID slot identity (name from record byte 32),
  SLOT EMPTY, the boot screens, the format guard, the refusal of a stage-1 image for a slot (IDENT reason 8). Guest:
  everything on main, among them the meter closing on any page key and FX page 1's custom effects.
- **Checks:** stage 1: the full `ship_gate.py --profile stage1 --guest`: **CLEARED TO FLASH** on 2026-11-29 (97
  steps, 0 FAIL, sandbox 125 min). Guest: its quick checks PASS (preflight group, ColdFire, Overbridge, boot from
  reset).
- **On the DN2 (29 Nov):** stage 1 flashed from the OS in the flash (transfer 14 s, the install confirmed by the
  updater's own commit 0x52 01, the call YES makes); stage 1 answers protocol 6. The guest installed over slot 2 (read
  back, identity "w0ts Wishes 0.76.1 2026-11-28"), picked, booted, healthy (pending 0, tries 0). [TEMPO] tapped twice
  opens the meter (DSP 72, CPU 78, RAM 8); FLTR closes it and opens Filter (1/4). Slot 2 survived a power-off and the
  flash. Not checked yet: the boot screens (no camera), LOCK, ERASE at power-on, SLOT EMPTY on the DN2.
- **Known issues:** the 28 Nov evening loss of slot headers 1 and 3 (payloads intact) is not explained; a cold start
  alone did not reproduce it (slot 2 survived 29 Nov's power-off); the open lead is the traffic sent into a running
  guest during a refused OS upgrade.

## Multitone stage 1 + Wishes guest: format guard, boot screen, LOCK, scheduled ERASE, slot identity (28 Nov 2026, TEST builds, gate pending)

- **Files:** not built yet. ONE stage 1 and ONE Wishes guest will be built from `main` once claude/tempo-pause is
  merged, then ONE full `ship_gate.py --profile stage1 --guest` runs on them. Their names, SHA-256s and the gate's
  verdict will be added here.
- **Source:** main 2f12a278 (claude/lock-erase), plus the format guard (415e9e8d), the boot screen (8521cd15) and
  the honest board models (12993980), all already on main.
- **Checks so far (emulator, relevant steps only, on branch builds):**
  - emu_lock: 54 checks.
  - emu_multitone_rx: LOCK end to end, ERASE scheduling, SLOT part 1.
  - rx-checks: the slot identity, and IDENT (12) for a descriptor offset that is wrong.
  - emu_mt_erase: slot, samples, data3 with the cells, resume, changed, refused, inuse, stop, gone.
  - Wishes `--only` erase and slotchk.
- **On the DN2:** not tested yet.

**Changes**

  - **The format guard:** stage 1 asks before stock formats the +Drive or installs its factory content (YES lets
    stock do it; NO or 60 s keeps the +Drive). Every 1.12 guest gets the same guard through the kernel. Its
    FORMAT and factory-call anchors are stored encoded, so no stock call pattern appears in data.
  - **The boot screen:** MULTITONE and its version over the bar, BOOTING SLOT n and the firmware's name under it. A
    Wishes guest carries the bar on from where stage 1 left it. STOP shows RECOVERY MODE.
  - **LOCK** (7D 03 command 11, protocol 5): the web manager locks and unlocks sounds, kits and projects through
    stock 1.12's own protection setters, run in the UI task. Only stock's bitmap sector (0x800) is written.
  - **Scheduled ERASE** (commands 12 and 13, protocol 6). Any receiver schedules or cancels one request; stage 1
    runs it at the next power-on, before anything boots, with a bar.
    - The ops: SAMPLES (the library, its index and folders, and the extents above the ceiling), a firmware's DATA
      (its formats less those another identified slot uses, and the cells holding it alone), a SLOT, EVERYTHING.
    - The plan's id must equal the manager's. Checkpoints let a power cut resume. Three failing power-ons give up.
    - STOP held at power-on leaves the request waiting.
  - **SLOT EMPTY:** after a FORGET of the picked slot, the next power-on shows SLOT EMPTY / PICK WHAT TO BOOT, then
    the firmware list.
  - **The slot identity:** no more free-text slot names. The receiver takes the firmware's own MTFW descriptor at
    install (brand, name, version, build date, registry number), checks it (reason IDENT) and keeps it as the
    slot's MTID record. The boot screens and the list show it; a slot without one shows SLOT n.
  - INFO answers 16 words (capabilities, registry number, the device's sectors, the request pending).
  - **Wishes' ERASE MOD DATA** no longer erases the sample library (it is shared). Only Multitone's SAMPLES erase
    does.
  - **Tests:** honest board models in the emulator (the pin loop, eSDHC card states and polled data, UART8's
    receive), used by the format guard's cases.

## Wishes guest B1 probe: Multitone's early drivers, read only (28 Nov 2026, TEST build, guest only)

- **File:** DN2wishes_v0.76.1_11-27_b1_e3443256_TEST.syx, SHA-256
  6f896a83efa6057a6c62cb3fd556f10c2a7585eee382bdf90a36a95aff5c0906 (a Multitone slot, never flashed as the OS).
- **Source:** claude/nobs2 e3443256 (main 1b6ab4fc + stage B1), not merged to main.
- **Checks:** the guest quick checks PASS on this file (the Mac bench), with the new check that the early +Drive driver
  never writes the card (`scripts/check_early_readonly.py`).
- **What it is:** the guest from 27 Nov plus a read-only probe at its loader-time init. It runs stage 1's three
  early drivers (panel out, keys in, +Drive reads), reads 71 sectors, shows EARLY OK or EARLY ERR for about
  0.5 s, then boots as before. It writes nothing to the +Drive.
- **Known issues:** about 0.5 s longer boot; the emulator cannot run the probe's reads, so the first data comes from
  the DN2.

## Multitone stage 1 + Wishes guest: the guest freeze fixed (27 Nov 2026, TEST builds)

- **Files:** DN2multitone_s1_f2c324b1_TEST.syx (SHA-256 c402bee412d7f5749c869ee9cb82465a6484ebc2ef662943cebe68ff72329adb,
  in the flash) and DN2wishes_v0.76.1-pq_477f9bd9_TEST.syx (SHA-256
  477f9bd9c6cc77081213fb8153e0c296154b6f074c7706e7d6c0fd7b2e04cadc, Multitone slot 1).
- **Source:** main f2c324b1 (the fix, from claude/panel-quiet; notes docs/research/coldfire/guest-hang-2026-11-27.md).
- **Checks:** both files' quick checks PASS (stage 1: preflight, code-fresh, reset-quiet, rebuild, ColdFire, rammap, boot
  from reset; the guest: the guest quick checks). Stage 1 was flashed before its full gate, by the User's decision
  (2026-11-27); the full `ship_gate.py --profile stage1 --guest DN2wishes_v0.76.1-pq_477f9bd9_TEST.syx` ran after it:
  **CLEARED TO FLASH** on 2026-11-28 (57 steps, sandbox 109 min; one earlier run stopped on a test-harness clock
  artefact in s1:panelquiet:fm_pick, fixed in the test, 3d0253c7, with its control fm_cut).
- **On the DN2 (2026-11-27):** 13 restarts from the Mac (RESTART), each back in 9-12 s, healthy, the root's count 0;
  the real display photographed after 10 of them: clean every time; a fallback to 1.12 after two unhealthy boots: clean
  display; all 2,048 preset slots identical (the web manager's list) before and after. Overnight: 50 more restarts, 50
  OK (healthy, count 0); PICK 0 then 1 as designed; presets again all identical.

**Changes**

  - The panel link quiet before every soft reset (stage 1's chain, Wishes' SAFE reset, RESTART, the SAFE question):
    the screen controller was left mid-command (mixed pages, dead keys until a power cycle).
  - SAFE MODE stands down in a firmware Multitone booted: stage 1's root is the only failed-boot counter (a guest had
    restarted itself into SAFE MODE and used both tries in one power-on).
  - The stage-1 gate: a Wishes guest is required (--guest), new steps s1:guest2x and s1:panelquiet, the reset-quiet check.

## Multitone stage 1: the no-reset route withdrawn, RESTART (27 Nov 2026, TEST build)

- **File:** DN2multitone_s1_a1d1937d.syx, SHA-256 452de302363ea3784f98630200abee58cd89fb8fd078f731d6b85156389f3f92
  (stage 1 = stock 1.12 + the Multitone kernel, written to the flash).
- **Source:** main e11c7ccc (the fix) and a1d1937d (the stage-1 gate's ColdFire check scans the code only).
- **Checks on this file:** the full `ship_gate.py --profile stage1`, 47 steps, CLEARED TO FLASH (sandbox, 76 min).
  On the DN2: not yet flashed.

**Changes**

  - **Fixes the +Drive wipe:** stage 1 always resets the DN2 before a guest; the route without the reset is no longer
    built, and ROUTE 1 is refused (Wishes and stage 1). Proven on the DN2 before the fix: one guest boot on that route
    and the next stock boot reformatted the +Drive (`docs/research/storage/drive-wipe-2026-11-27.md`).
  - RESTART (7D 03 command 10, `mt_cli restart`): the DN2 restarts as at power-on, only with Wishes' REMOTE CONTROL
    ON; for debugging from the Mac, offered by no page.

## v0.76.1-f2 (27 Nov 2026, TEST build): upstream v0.76 FLOW + FILTER 2

- **File:** DN2wishes_v0.76.1-f2_5a02b95e_TEST.syx, SHA-256 5a02b95e32d26214d6365e859e317704580c31fa2bdce09d7b3ae7c57af826af
- **Source:** claude/up76 (upstream v0.76 merged into main 0e1ce3a7), merged into main as a43ffa1d.
- **Checks on this file:** the crash tests (preflight group, boot from reset, safeboot, engine, rammap, linkfast,
  machines, fuzz, paravoice, drumamp, dronehold) PASS; flexlag, flexcore, perform, performrec, thres PASS (upstream's
  flexlag and PERFORM-record checks ported to OS 1.12). Not a release clearing. On the DN2: not yet tried.

**Changes**

  - Upstream v0.76 FLOW: FLEX takes start on their step (were a sixth of a step late); PERFORM macros glide.
  - Everything of v0.75.1-f2 (FILTER 2 = filter 1 + OFF).
  - **Known, DATA LOSS:** never boot a guest with Multitone's no-reset route (`mt_cli route nobs`): measured on the DN2
    (2026-11-27, claude/drive-wipe e92a7709), the guest fails its +Drive start-up and the next STOP-held stock boot
    installs factory content (the +Drive wiped). Keep the reset route. Booted on the DN2 from Multitone slot 1.

## Multitone stage 1 and Wishes guests (26 Nov 2026)

- **Status:** TEST builds, installed on the User's DN2 on 26 Nov 2026. Not released.
- **Based on:** main 060f60f3 (Multitone into main), 9bf22998 (the rename), 1b62302d (the guest's bar, names).

**Stage 1 (written to the flash; each passed the full `ship_gate.py --profile stage1`)**

  - `DN2multitone_s1_fastmenu` (sha256 4de4a0f2…): the fast PLAY menu and the progress bar. On the DN2: the menu
    worked.
  - `DN2multitone_s1rx_d85c9ac7` (1be06c49…): stage 1's own USB receiver. On the DN2: it answered and installed a guest.
  - `DN2multitone_s1shared_b26e9980` (54227a2e…, 49/49): the above plus the no-reset route and shared data (stamps,
    the power-on check with UNSAVED, OPEN READ-ONLY slots, 1.12 + Multitone as a member). On the DN2: Wishes 0.72.1
    booted from a slot and reported healthy.
  - `DN2multitone_s1name_a19e069d` (f9ba76a3…, 54/54): the same, the flash firmware named "1.12 + MULTITONE".
    On the DN2: guests booted from slots 3, 5 and 6; the no-reset route taken (the guest starts about 488 ms after
    the decision point, no restart, no logo).

**Wishes guests (installed into +Drive slots; the guest quick checks passed on each file)**

  - `DN2wishes_v0.72.1-mt_5dff8d49` (slot 3): booted, healthy. Under the older fast-menu stage 1 it restarted to
    stock (an untested pairing; fine under 54227a2e).
  - `DN2wishes_v0.75.1-mtN_9bf22998` (00f42e9c…, slot 4).
  - `DN2wishes_v0.75.1-lwd3_31892ded` (slot 5, the link-wd branch): booted, healthy; its USB receiver stayed busy
    (status 4) for over a minute after boot (open).
  - `DN2wishes_v0.75.1_11-26_mtlogo_9d48aa48` (b02430c9…, slot 6): the bar advances through the guest's boot; the
    build names itself "WISHES 0.75.1 11-26".

**Known on hardware:** an OS upgrade is refused while a guest runs (by design: power on with STOP held, then send;
`flash_cli.py` now says so). Not yet tried on the DN2: the power-on and slot questions, ERASE ALL, REMOVE FIRMWARE.

## v0.75.1 (26 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main c5f65b65 with upstream v0.75 merged (and v0.74, v0.73-t1): branch claude/v075-merge
- **File:** DN2wishes_v0.75.1_888b3d7a_TEST.syx (source 883d0083)
- **SHA-256:** 888b3d7a257df4d3df296a301ee9d9ae6b699f11c79c70691d3732856a87b495
- **Hardware:** Not installed yet.

**Changes (from upstream)**

  - Live recording (upstream v0.74, LIVEREC): recording a key clears the step's locks in one pass over the lock
    records instead of one pass per lock kind. Ours has 31 kinds (slides, ENV2, the inserts, FILTER 2), so this was
    31 passes per recorded key; the sequencer should no longer drag when several keys are played into a pattern.
  - FLEX takes follow the source track's LEVEL (upstream v0.75): before, a take of a track was recorded before its
    LEVEL (measured on our runner: the same take at LEVEL 20, 64, 100 and 127). Now it is scaled by (LEVEL / 100)^2,
    as stock scales the track itself. At LEVEL 100 a take is as loud as before.
  - Not taken: upstream's P-I drum speed-up (ours already had it, further) and upstream's OS 1.12 port tools.

**Checks on this file**

  - The brick-risk steps on the sandbox server (sandbox_crash.sh, the file's own snapshot, wall 1693 s): preflight
    group (21 checks), linkfast, RAM map, boot, machines, engine, UI fuzz, SAFE MODE, PARA as one voice, DRONE HOLD,
    AMP ON/OFF: all pass.
  - The lock clear: slides, f2seq (FILTER 2 p-locks under the sequencer) and erase pass on the same snapshot.
  - FLEX LEVEL (SHARC runner, step flexlevel, 15/15): before the port, a take was the same at LEVEL 20, 64, 100
    and 127; now LEVEL 100's take is frame for frame as before, LEVEL 20's x 0.04 and 127's x 1.613 frame for frame,
    as much as the track's own routed block moves; the RECORDER ignores the LEVEL bits.
  - Not checked on the DN2 yet.

## v0.75.1-f2 (26 Nov 2026, TEST build): FILTER 2 = filter 1 + OFF

- **File:** DN2wishes_v0.75.1-f2_50e393dc_TEST.syx, SHA-256 50e393dc7164a5104316f6fe4dbbfc19672f1cebfa0d891a7996351f35ff50be
- **Source:** claude/f2open f1724242 (main 76d28b86 + FILTER 2), merged into main as 4937e6a4.
- **Checks on this file:** the crash tests (preflight group, boot from reset, safeboot, engine, rammap, linkfast,
  machines, fuzz, wsguard, paravoice, dronehold) PASS; the relevant steps (f2stock incl. the base-width band against
  filter 1, f2dsp, f2env, f2page incl. the title icon, msel, sharc: mnm-ma+frame, decode+map+voice+guard, a2f,
  stockout, fdn8, xdly, jsend) PASS. Not a release clearing. On the DN2: not yet tried.

**Changes** (`docs/design/effects/filter2.md`)

  - FILTER 2's TYPE is OFF or any of filter 1's 11 filter types (FILTER 2 SEL and the FLT2 list: OFF then filter 1's
    types, names, icons and order). Each runs Elektron's own filter code (or our ANALOG machine's) a second time per
    voice with FILTER 2's own settings and state: bit for bit filter 1's in the SHARC runner.
  - FLTR 3/4 and 4/4 are filter 1's FLTR 1/2 and 2/2 for FILTER 2's type, knob for knob (envelope drawing, the type's
    curve, BASE / WDTH / BW.RT / RSET); FILTER 2's own: MIX on 4/4 B (push: SER / PAR), DRIV on 4/4 C. The title icon
    shows FILTER 2's type. The base-width band runs before or after FILTER 2's filter by its own BW.RT.
  - G (the type's third knob) is lockable and routable (old MODE locks and routes now move G). BASE, WDTH, BW.RT: no
    locks, no routes.
  - **Old projects:** a FILTER 2 saved by an earlier build is converted once: its ANALOG model becomes filter 1's
    ANALOG machine of that model (**the sound changes**), KEY.T above 1x is **clamped** to 1x, ENV rescaled.
  - DSP upload: 784 B freed bit-exact (fdn8 / xdly / jsend register restores, FILTER 2's shared input and mix); 201 B
    free.
  - Known: on the one block a voice changes FILTER 2 type its output may differ from filter 1's.

## v0.72.1-t9g, -lwd, v0.75.1-lwd2 (26 Nov 2026, TEST builds, entries added late on 28 Nov)

- **`DN2wishes_v0.72.1-t9g_df20049f`** (SHA-256 df20049fad675773963b89612c6a817cec17dff045d446bc6b35963d8820054a,
  claude/drum-t9c ae1163d7, merged into main as 012990a0): the track 9 guard. The bug (lp7, 25 Nov): track 9's DRUM KICK
  buzzed until a power cycle; stock 1.12 skips the ColdFire's SPI frame push while DSPI SR bit 28 (EOQF) stays clear, with
  no timeout, so the SHARC copied the same frame every block and our voices started a hit every block. The DSP guard
  (dnfw.perc.fresh) gives our slots no note-on from a frame copy equal to the last block's: a frozen frame hits once, then
  decays (~300 DSP instructions a block). The ColdFire records the push counters (`scripts/link_capture.py` reads them).
  Brick-risk steps run on the file; why the transfer stops is still unknown.
- **`DN2wishes_v0.72.1-lwd_79bbff88`** (SHA-256 79bbff88916ac97b49b311abe741ce949c283bdd6e5e6a91251a22e429a10926) and
  **`DN2wishes_v0.75.1-lwd2_6db685f1`** (claude/link-wd, not merged): the link watchdog (16 skipped pushes re-arm the link,
  the rest of a half-sent frame is finished), a frame counter in the frame's bytes 42..43 (a repeated counter = a frame
  already played; 32 ms without a new one fades our voices out), and the DSP's guard counters sent back on the TDM link.
  Both were superseded by `v0.75.1-lwd3_31892ded` (see the Multitone entry of 26 Nov).

## v0.72.1-usb1 (26 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main d47ce04e (v0.72.1-lp9b's code), with the USB stall work (branch claude/usb-stall, not merged)
- **File:** DN2wishes_v0.72.1-usb1_075af89e_TEST.syx (source b1c811b2, branch claude/usb-stall)
- **SHA-256:** 075af89ebde33e269d462d10be96a6b02bb548443fbe1eeea8a2b585ef8ef3de
- **Hardware:** Not installed yet.

**Changes** (`docs/research/coldfire/usb-stall.md`)

  - The USB black box: hold [TEMPO] (the big meter), keep holding 5 s more: seven lines that say where the USB MIDI
    path stands (state, transfer descriptors, SysEx blocks and message count, what waits and for how long, the last
    message in, our replies). Over USB: 39 USBBOX, read by `scripts/usb_snapshot.py`. Read only.
  - Live control's pushes and the test channel's replies are no longer sent when stock's USB sender would spin or
    wait (a host that has stopped reading); counted instead.
  - **A change to stock's behaviour (its own commit, the User decides):** stock's USB MIDI receive path no longer
    keeps a cut SysEx's memory, no longer sends the previous message again on a lone F7, and no longer waits inside
    the USB interrupt when 128 messages are already waiting (measured in the emulator: with every block leaked, that
    wait never ends: USB receive dead, the port still listed).

**Checks on this file:** the brick-risk steps (sandbox, its own snapshot): preflight (21), rammap, linkfast, boot,
safeboot, machines, engine, fuzz 3/3, paravoice, dronehold, drumamp: PASS. usbstall (new), livectl (stages 1-9),
dialogs, saver, meter, wishes, link16, link16-dead, linkread: PASS (the Mac). unit: the same ColdFire-side failures as
main d47ce04e in this bench (pre-existing). Not installed: nothing verified on the DN2 yet.

## v0.72.1-lp9b (26 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main 7dfde5af (v0.72.1-lp9's code, live control stages 1-9), with stage 9b (branch claude/live-ctl9b,
  not merged)
- **File:** DN2wishes_v0.72.1-lp9b_570b6287_TEST.syx (source 23a82ddf, branch claude/live-ctl9b)
- **SHA-256:** 570b6287c9f4970e98e20cc9af684cd003d6e73fa0c404b9f33af3c8ae0beb48
- **Hardware:** Not installed yet.

**Changes**

  - JANK page (`docs/design/live-control/live-control.md`, 62 JANK PAGE): each line can be drawn centred, or split "as jank's own screen"
    (the User): the part before its first double space at the left, the part after it at the right edge. A line too
    long for both loses the left part's last characters, never the value at the right. Set by bits 6 and 7 of the
    line's length byte (no new bytes; bit 5, or bits 6 and 7 together, are refused).
  - The cursor (jank's TEXT editor): on the selected line only the cursor's character cell is inverted, the line is
    not (with no cursor the selected line is inverted as before). On a split line the cell follows the character where
    it is drawn.

**Checks on this file**

  - The brick-risk steps on the sandbox server (sandbox_crash.sh, the file's own snapshot, wall 1378 s): preflight
    group (21 checks), linkfast, RAM map, boot, machines, engine, UI fuzz, SAFE MODE (in parallel parts), PARA as one
    voice, DRONE HOLD, AMP ON/OFF: all pass.
  - On the Mac: livectl PASS (1859 s, stages 1-9; stage 9b: centred and split lines where the font's widths put them,
    the right parts ending at x 126, the long line's left part cut, the refusals, every cursor case pixel for pixel),
    dialogs PASS (1972 s), saver PASS (58 s).
  - Not checked on the DN2 yet. A cursor past the end of a split line, or on a character not drawn, shows no cell.

## v0.72.1-lp9 (25 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file (safeboot in its new split form, see below); the full release check was not run.
- **Based on:** main 5c45329d (v0.72.1-vb2's code: FILTER 2, SPREAD, PARA + UNISON, live control stages 1-8), with live
  control stage 9 (source claude/live-ctl9, not merged)
- **File:** DN2wishes_v0.72.1-lp9_e1d0cff1_TEST.syx (source 324263f6, branch claude/live-ctl9)
- **SHA-256:** e1d0cff10ac71a0cf834e64f22231d6227e11777e730121ce8d4b58a0852db13
- **Hardware:** Not installed yet.

**Changes**

  - Live control, stage 9 (`docs/design/live-control/live-control.md`), JANK MENU: a JANK row in SETTINGS, below SYSTEM. YES on it opens a
    page that jank draws (7 lines, a title, the selected line inverted, a cursor) and drives with the DN2's keys: the
    arrows, YES, NO, FUNC, the encoder pushes and turns go to jank; the [TRIG] keys, KEYBOARD and the transport keys stay
    the DN2's; a page key (or TEMPO, TRK, PTN, ...) closes it and does its own job. Without jank: "JANK NOT CONNECTED",
    NO goes back. A DN2 dialog or the screen saver closes it.
  - LINK MODE: while jank turns it on, [PLAY] and [STOP] ask jank (Ableton Link) instead of starting / stopping: PLAY
    when stopped or paused asks a start on the bar (the PLAY LED blinks green, "LINK: START AT BAR"), RECORD + PLAY asks
    a recording start, PLAY or STOP while playing asks a stop. Live recording's punch-out, FUNC and RECORD combinations,
    STOP when stopped stay the DN2's own. Off when jank goes away.
  - LIVE STATUS protocol 8 (116 bytes): the JANK page's and LINK MODE's state.

**Checks on this file**

  - The brick-risk steps on the sandbox server (sandbox_crash.sh, the file's own snapshot, 30 min wall): preflight
    group (21 checks), RAM map, boot, SAFE MODE (in parallel parts), machines, engine, UI fuzz, PARA as one voice,
    DRONE HOLD, AMP ON/OFF: all pass. On the Mac, the same file, one step at a time: preflight group, RAM map, boot,
    machines, engine, UI fuzz, PARA as one voice, DRONE HOLD, AMP ON/OFF pass (SAFE MODE not run there to the end).
  - livectl PASS (1790 s, stages 1-9; stage 9: the SETTINGS walk as the DN2's own with JANK last, the page drawn,
    every key and push in order, the closings, the 14 LINK MODE rows against link mode off), dialogs PASS (1878 s),
    saver PASS (56 s).
  - Not checked on the DN2 yet. The DN2's [RECORD] press itself turns GRID RECORDING on: with link mode, RECORD + PLAY
    leaves it on until jank's RECORD 58 turns it off. The PLAY LED's blink is ours (the DN2 does not blink an LED by its
    mode).

## v0.72.1-vb2 (25 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main b86d4da4 (upstream v0.72.1 + ours; it also carries live control stage 8, v0.72.1-lp8 below: one build from main for both)
- **File:** DN2wishes_v0.72.1-vb2_7af7c25d_TEST.syx
- **SHA-256:** 7af7c25d66ceab7dfeddc0d23261898754aaa929ea510b6f43ae010bd5b3e7d6
- **Hardware:** Installed 25 Nov 2026, 22:29 (BUILDINFO 0.72.1, code CRC 1a2f3b51, booted to the normal UI); not tested on the DN2 yet.

**Changes**

  - FILTER 2 like filter 1: FILTER 2 SEL in MACHINE SEL (FUNC + SYN, right twice), FLTR 3/4 and 4/4 pages, its own
    envelope (the DN2's own, bit for bit); filter 2's type knob removed.
  - SPREAD as a modulation destination: with UNISON on, a push of H in the VOICE menu opens the "VOICE SPREAD" routes
    popup; with UNISON off the push opens nothing. With no route the sound is the DN2's own, bit for bit.
  - PARA + UNISON: every unison copy plays the whole PARA chord (each with its own DSP shadows, a 32-block pool in two
    banks; when it is full, VOICE BUDGET's steal rule); VOICE BUDGET prices UNISON × the chord.

**Checks on this file**

  - The brick-risk steps, one container on the Mac, the file's own snapshot: preflight group, RAM map, boot, SAFE
    MODE, machines, engine, UI fuzz (3/3), PARA as one voice (30/30), DRONE HOLD (22/22), AMP ON/OFF: all pass.
  - Before each merge, on the feature's own file: PARA + UNISON (paravoice, load budget 26/26, paravmenu, voiceled,
    paralive, kbhold, parachord, paraunison, ournote, the SHARC PARA parts); SPREAD (spreadmod, destpop, setuprows,
    modulation, matrix); FILTER 2 (msel, livesel, f2page, f2seq, f2env, f2dsp, matrix).
  - Not checked on the DN2 yet. SPREAD's stereo width must be heard (the emulator does not pan the DN2's own unison
    copies apart either).

## v0.72.1-lp8 (25 Nov 2026)

- **Status:** TEST build. Not released: the full release check was not run. Live control stage 8 ships in the shared test file from main, v0.72.1-vb2 above (with PARA + UNISON); its brick-risk steps passed there.
- **Based on:** main b86d4da4 (live control stage 8 merged as 4d8d7533, then PARA + UNISON)
- **File:** DN2wishes_v0.72.1-vb2_7af7c25d_TEST.syx (the shared test file from main; see its own entry for PARA + UNISON)
- **SHA-256:** 7af7c25d66ceab7dfeddc0d23261898754aaa929ea510b6f43ae010bd5b3e7d6
- **Hardware:** Not installed yet.

**Changes**

  - Live control, stage 8 (`docs/design/live-control/live-control.md`): a USB host (jank) can make chains (CHAIN, 59: set, clear, read),
    change the pattern at the end of the playing one or at the next step (PATTERN, 60: cue, jump, read) and run the
    transport (TRANSPORT, 61: stop, play, pause, read), each through the DN2's own code: a chain as PTN + TRIGs makes
    it ("Playing Chain!" included), CLEAR as PTN + TRIG on the playing pattern, PATTERN as a program change in (without
    PROG CH RECEIVE), the jump as DIRECT JUMP's whatever its setting, STOP as [STOP], PLAY as [PLAY] when stopped or
    paused, PAUSE as [PLAY] while playing.
  - LIVE STATUS protocol 7 (89 bytes): transport state, playing and next pattern, mode, chain count and position, the
    writes applied and refused.

**Checks on this file**

  - The brick-risk steps: passed on this file (v0.72.1-vb2 above).
  - dialogs PASS (2017 s): nothing of ours over the DN2's own dialogs.
  - livectl PASS (1568 s, stages 1-8; stages 1, 2, 4..7 as before; stage 8 against the DN2's own PTN gestures, [PLAY], [STOP] and program
    change making the same moves: the chain queue, mode, patterns, transport, record state, notice, LEDs and every
    pattern switch the same in all 28 states; PATTERN's jump against DIRECT JUMP's PTN + TRIG the same switch).
  - Not checked on the DN2 yet. PAUSE while live recording ends live recording (the sequencer keeps playing), as [PLAY]
    does; a second PAUSE pauses. TRANSPORT STOP never makes the DN2's double [STOP].

## v0.71.1-lp7 (25 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main (live control stages 2, 4, 5 and 6), with live control stage 7 (source claude/live-ctl7)
- **File:** DN2wishes_v0.71.1-lp7_048f53c9_TEST.syx
- **SHA-256:** 048f53c923279c55a42ec591a083d510db8869c492e3fab0eb39fd4422a53e3b
- **Hardware:** Not installed yet.

**Changes**

  - Live control, stage 7 (`docs/design/live-control/live-control.md`): a USB host (jank with a Launchpad) can turn the DN2's own live
    recording on and off (RECORD, 58), and LIVE STATUS reports it (protocol 6, one more byte: armed, recording,
    quantised, GRID RECORDING, STEP RECORDING).
  - RECORD on does what the DN2's [RECORD] + [PLAY] does (GRID and STEP RECORDING off, live recording on, the KEYBOARD
    given back when GRID RECORDING took it), also from GRID or STEP RECORDING, but never starts the sequencer: while
    stopped it only arms, and the host's MIDI START starts the recording. RECORD off does what [PLAY] does while live
    recording (the sequencer keeps playing).
  - The notes the host plays (PLAY, 53) while live recording are recorded by the DN2 itself, on the track they are sent
    to.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), run one by one on the Mac; dialogs (nothing of ours over the DN2's own dialogs).
  - Live control (stages 1, 2, 4, 5 and 6 as before; stage 7 against the DN2's own keys making the same moves: the record
    state, the LEDs, the KEYBOARD and the pattern recorded the same after every step, from GRID and STEP RECORDING too;
    the host's notes recorded after RECORD from GRID RECORDING; live recording left on when live control ends).
  - Not checked on the DN2 yet. A MIDI STOP leaves the DN2 armed (the DN2's [STOP] key disarms); the DN2's "Live Rec"
    notice is not shown for RECORD.

## v0.71.1-vb1 (25 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main (live control stage 6, v0.71.1-lp6), with the VOICE BUDGET room fix (source main bb9405fb)
- **File:** DN2wishes_v0.71.1-vb1_8fe4a21a_TEST.syx
- **SHA-256:** 8fe4a21a6d74bc8f33530a1fed4182975dff5d733d15ccd68f37fe380ea684fe
- **Hardware:** Installed 25 Nov (Claude, flash_cli + YES through the remote UI; it booted to the project screen). Chords, UNISON and PARA not yet tried on the DN2.

**Changes**

  - Chords, UNISON and PARA on JUNO and ANALOG play all their voices again (`docs/design/dsp-load/load-budget.md`). With nothing else
    playing, VOICE BUDGET let only the first note of our engines through and made the others steal it, on some tracks
    (only our engines are budgeted). It compared the DSP guard's minimum for a voice with the wrong part of the frame
    (the bus effects' room instead of the voices' own); since v0.69.1.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), run one by one on the Mac; parachord, paralive, ournote and kbhold.
  - The budget's own check (24 of 24, two new: a 3-note chord at the DN2's idle rooms gets 3 voices; without the
    voices' room, as before) and runs of both processors at the DN2's idle 67 %: a JUNO chord 3 voices (lp6: 1),
    UNISON 3 nine voices (lp6: 3), no voice dropped by the DSP.
  - Not checked on the DN2 yet. "PARA plays one note" did not happen in the emulator on lp6 either.

## v0.71.1-lp6 (24 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main (live control stages 2, 4 and 5), with live control stage 6 (source claude/live-ctl6 47b90ca7)
- **File:** DN2wishes_v0.71.1-lp6_7da737c7_TEST.syx
- **SHA-256:** 7da737c78a1519d0e0dd827352b3755b05a0afb508c5a011554d5953f2f06d81
- **Hardware:** Installed 24 Nov (code CRC f7be88f3); LIVE STATUS answered protocol 5 (read by jank). STEPS' "playing",
  SCALE SET, MIXER SET and MUTE SET not tried on the DN2 yet.

**Changes**

  - Live control, stage 6 (`docs/design/live-control/live-control.md`): a USB host (jank with a Launchpad) can set the scale, the mixer and
    the mutes, through the DN2's own setters (the screen, the sound and the LEDs follow, as when the knobs and keys are
    used).
  - SCALE SET: a track's scale and root, where the DN2 keeps them (the track's, or the pattern's, as KEYBOARD SETUP
    says). The root's octave is kept.
  - MIXER SET: VOL, PAN, the three sends and LEVEL of a track. It never records a parameter lock and sends nothing to
    MIDI out.
  - MUTE SET: the mute or solo of all 16 tracks at once.
  - SCALE now also answers the root (0..11) and the key mode (none, Folded, Ch.Root, Ch.Center, Ch.Spread, Chord
    Memory); the names start two bytes later.
  - STEPS' "playing" uses the DN2's own test of whether the sequencer plays.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), run one by one on the Mac; dialogs (nothing of ours over the DN2's own dialogs).
  - Live control (stages 1, 2, 4 and 5 as before; stage 6 against the DN2's own pages doing the same edits (KEYBOARD
    SETUP, AMP, FX, LEVEL, FUNC + TRIG): the pattern, the kit, the sound parameters handed to the DSP and the mute
    masks the same after every one of 19 steps; STEPS' "playing" the same as the DN2's own test).
  - Not checked on the DN2 yet; STEPS' "playing" read 0 on the DN2 while it played (lp4) and is not reproduced in the emulator, so
    the fix needs a check on the DN2.

## v0.71.1-lp5 (24 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main (live control stages 2 and 4), with live control stage 5 (source claude/live-ctl5 d0fce558)
- **File:** DN2wishes_v0.71.1-lp5_1a1bf1e2_TEST.syx
- **SHA-256:** 1a1bf1e2b98a4c616590094945622a5619d8f9b935c47f71d950f12aae7190fd
- **Hardware:** Installed 24 Nov; LIVE STATUS answered protocol 4, TRACK with no argument answered the active track.

**Changes**

  - Live control, stage 5 (`docs/design/live-control/live-control.md`): a USB host (jank with a Launchpad) can play the DN2.
  - PLAY: notes on a track, played the way the DN2's own keyboard plays them (note on, note off, the track's own
    note, all off). Every note it holds ends when live control ends (LIVE OFF, the host gone for 10 s, REMOTE CONTROL
    OFF, USB unplugged).
  - MESSAGE: a short text (up to 20 characters) shown over the screen for a moment; it changes nothing.
  - TRACK with no argument answers which track is active.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), run one by one on the Mac; live control (stages 1, 2 and 4 as before; stage 5: PLAY's notes
    the same as the DN2's keyboard playing them, every held note ended, MESSAGE drawn and the page back after);
    dialogs (nothing of ours over the DN2's own dialogs).

## v0.71.1-lp4 (24 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** main (live control stage 2), with live control stage 4 (source claude/live-ctl4 17a5a55b)
- **File:** DN2wishes_v0.71.1-lp4_9fbcec61_TEST.syx
- **SHA-256:** 9fbcec61f46e638d9f150deb6c3a807f264530fe7d6cfd71158b53322b82e0ad
- **Hardware:** Installed 24 Nov; LIVE STATUS answered protocol 3; with 4 trigs on the playing pattern, 11 of 11 notes
  pushed to the host (an empty pattern pushes none, as it should). STEPS' "playing" read 0 while playing (fixed in lp6).

**Changes**

  - Live control, stage 4 (`docs/design/live-control/live-control.md`): more for a USB host (jank with a Launchpad) to read, only when
    it asks.
  - MIXER now reports each track's LEVEL.
  - SCALE: the scale a track plays and the DN2's own list of scale names.
  - PATTERNS: which patterns hold trigs.
  - SONG: a song's rows (pattern, repeats, label, tempo, mutes, length) and where song mode is in it.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), run one by one on the Mac; live control (stages 1 and 2 as before; stage 4: each reply equal to
    the DN2's own state, a song played in song mode row by row).

## v0.71.1-lp2 (24 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.71.1-all, with live control stage 2 (source claude/live-ctl2 54fd4a62)
- **File:** DN2wishes_v0.71.1-lp2_b6ce3f3e_TEST.syx
- **SHA-256:** b6ce3f3e494dfb3fd9c2b136f3c8c510d0800d9644dd1caa3e7554575374b3a7
- **Hardware:** Installed 24 Nov; LIVE STATUS answered protocol 2.

**Changes**

  - Live control, stage 2 (`docs/design/live-control/live-control.md`): a USB host (jank with a Launchpad) can now edit the sequencer
    while live control is on.
  - ERASE per track: a step is deleted just before it plays, so it never sounds; stock's own trig removal then frees
    it, as when the trig is removed by hand.
  - STEP: set or clear a trig, and set its note, velocity and length, through stock's own trig toggle.
  - TRACK: select the active track, as [TRK] + [TRIG] does.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), run one by one on the Mac; live control (stage 1 notes exactly as planned and the sequencer's
    work as stock's; stage 2 STEP / TRACK / ERASE leave the pattern exactly as stock's own edits).

**Known issues**

  - Not checked on the DN2 yet (stage 1 nor stage 2).
  - ERASE does not delete the first step after PLAY (it is played from the record made at STOP); the next pass does.
  - Live control: MIDI tracks' notes read from the code only; track LEVEL reported as unknown (255).

## v0.71.1-all (24 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.71.1, with FILTER 2 (v0.70.1-f2b) and live control stage 1 (v0.70.1-lp1) (source claude/combined-71 4266382b)
- **File:** DN2wishes_v0.71.1-all_51230f39_TEST.syx
- **SHA-256:** 51230f39f0a1b51af044b01d8d3dacbd478b557415a39d947eaf02aff1d553f8
- **Hardware:** Not installed.

**Changes**

  - Everything in v0.71.1, v0.70.1-f2b (FILTER 2) and v0.70.1-lp1 (live control, stage 1) in one file.
  - PARA on a track transposed by degrees (in-key transpose): each note of a PARA chord now moves by degrees of the
    track's scale, as the first note does. C4 E4 G4 at +2 degrees plays E4 G4 B4 (it played E4 G#4 B4); at 0 degrees
    still C4 E4 G4.
  - The DSP program's copy on the +Drive (it saves decoding it at each power-on) is kept again: with FILTER 2 the
    program had grown past the size the copy took, so every power-on decoded it and the copy never moved to its new
    place. Any program up to the upload limit now fits.
  - FILTER 2's DSP code is 914 bytes smaller (code that never ran removed); it sounds bit for bit the same.
  - Our FLEX take levels stay at +24 (upstream v0.71's lower numbers not taken).

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz, PARA as one voice, DRONE
    HOLD, AMP ON/OFF), in-key transpose with PARA, FILTER 2 (page, sequencer, DSP, stock output bit for bit, A2
    filters, AMP), live control.

**Known issues**

  - Not checked on the DN2 yet.
  - FILTER 2: not in an LFO's DEST list yet; trig copy / paste does not carry its locks; holding [FLTR] on FLTR 2/3
    does not show stock's values while held.
  - Live control: MIDI tracks' notes read from the code only; track LEVEL reported as unknown (255).

## v0.71.1 (23 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.70.1, with upstream v0.71 (LEVELS) merged (source claude/main-next-70 06e2989e)
- **File:** DN2wishes_v0.71.1_697cbd0b_TEST.syx
- **SHA-256:** 697cbd0be3cb06a6d9b1bb14e1592626d4ba4b0bd65ecaa1ee1cf1a4371e0355
- **Hardware:** Not installed.

**Changes**

  - Everything in v0.70.1.
  - Upstream v0.71 lowers FLEX take levels (a track's take +6 dB, MAIN/IN +4 dB). Not taken here: our takes stay
    at +24 dB until the User decides, so FLEX sounds as in v0.70.1.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz and the rest), and the
    FLEX steps (flexcore, the SHARC runner's flexlevel and trkbuf).

**Known issues**

  - Everything listed for v0.70.1.
  - FLEX levels: upstream's new numbers wait for the User's decision.

## v0.70.1-lp1 (23 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.70.1 (claude/main-next-70 1c4416b3), live control stage 1 (branch claude/live-ctl)
- **File:** DN2wishes_v0.70.1-lp1_47b491cf_TEST.syx
- **SHA-256:** 47b491cfaaac39a08a8073cdc2762397ba308a5ae3983f3102f0f8ce7ee84446
- **Hardware:** Not installed.

**Changes**

  - Live control, stage 1 (docs/design/live-control/live-control.md): a USB host (the User's jank, for a Launchpad X) can follow the
    sequencer. Once the host asks (LIVE ON, kept on by a request at least every 10 s), the DN2 sends it the notes the
    sequencer plays (track, step, note, velocity, length), at most one message a screen pass. The host can also ask
    for the mixer (mute, solo, VOL, PAN, sends) and a track's 16-step page (trigs, notes, the playing step).
  - Read only: nothing in the pattern, the kit or the settings changes. With no host asking, nothing is sent.
  - Needs REMOTE CONTROL ON (SETTINGS > SYSTEM > USB CONFIG), as the test channel.

**Checks on this file**

  - The brick-risk steps and the new livectl step (see the build's .txt); livectl: every note the sequencer played
    in the emulator pushed exactly once, in order, with PLAY's first step; nothing sent when not asked; the
    sequencer's work identical to stock's.

**Known issues**

  - Not checked on the DN2 yet. MIDI tracks' notes are read from the code only. Track LEVEL is reported as unknown (255).

## v0.70.1-f2b (23 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.70.1-f2 (never flashed), with FILTER 2's DSP code moved (the User, 2026-11-23)
- **File:** DN2wishes_v0.70.1-f2b_93d88603_TEST.syx
- **SHA-256:** 93d88603c6b8f9e035bbc07446c91e01d684530884cf5367e08a545681d56288
- **Hardware:** Not installed.

**Changes**

  - Everything in v0.70.1-f2 (FILTER 2 on v0.70.1, voice rotation and p-lock fixes; the User accepted the rotation
    fix).
  - FILTER 2's DSP code moved out of the DSP's L1 block 2 (the block that holds its PM data cache) into L2. This is
    the fix tried for the DSP stop seen with v0.69.2-f2 soon after FILTER 2 was first turned ON. Its data stays in
    block 2. The sound is the same: the code differs only in its addresses.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, machines, engine, UI fuzz and the rest), PARA one voice, DRONE
    HOLD, AMP ON/OFF; FILTER 2's page, FILTER 2 under the sequencer, the SHARC runner's f2dsp, stockout, a2f and
    ampdsp; slides, the matrix. The SHARC runner's output before and after the move: bit-identical. Unit tests: 1506
    passed, 2 failed (the same 2 fail on v0.70.1's own tree: line redraw, apopt).

**Known issues**

  - The DSP stop is not reproduced in any emulator, so whether the move fixes it is known only from the DN2 (check b
    in the build's notes).
  - Not checked on the DN2: p-locks and voice rotation with FILTER 2 ON (checked in the emulator only).
  - FILTER 2's knobs are not in an LFO's DEST list yet; trig copy / paste does not carry FILTER 2's locks.

## v0.70.1-f2 (23 Nov 2026)

- **Status:** TEST build, replaced by v0.70.1-f2b before any flash (the User, 2026-11-23). Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.70.1 (claude/main-next-70 1c4416b3: upstream v0.70 merged into our main), with FILTER 2
- **File:** DN2wishes_v0.70.1-f2_4945da6c_TEST.syx
- **SHA-256:** 4945da6c185e3bd62da69f7c1652919b970b305af90868a10bcce3b450b8691b
- **Hardware:** Not installed.

**Changes**

  - FILTER 2 (as v0.69.2-f2), on v0.70.1.
  - Fixed: with FILTER 2 ON on a stock machine, every trig played on the same voice slot. A stock machine's notes
    take stock's voice rotation again, FILTER 2 ON or not (VOICE BUDGET no longer checks them; FILTER 2's cost is
    still counted for every other note).
  - Fixed: a FILTER 2 p-lock did not play. A trig's locks now reach its voice. A step with no locks no longer plays
    an earlier step's locks: this also fixes the same leak for ENV2's and the inserts' p-locks.
  - FILTER 2's DSP code is 240 bytes smaller (the same sound, bit for bit), so the build fits the DSP's upload.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, machines, engine, UI fuzz and the rest), PARA one voice, DRONE
    HOLD, AMP ON/OFF; FILTER 2's page, FILTER 2 under the sequencer (new: p-locks per voice, stock's rotation), the
    SHARC runner's f2dsp and stockout; slides, the matrix. Unit tests: 1506 passed, 2 failed (the same 2 fail on
    v0.70.1's own tree: line redraw, apopt).

**Known issues**

  - **The DSP stop seen on the DN2 with v0.69.2-f2 is not fixed** (D frozen, no sound, soon after FILTER 2 was first
    turned ON). It does not happen in the emulators. The leading suspect is where FILTER 2's DSP code sits (L1 block 2,
    the block holding the DSP's PM cache; nothing else of ours runs code there); moving it waits for the User's
    decision on where. Do not turn FILTER 2 ON on the DN2 with this build unless that is the test.
  - Not checked on the DN2: p-locks and voice rotation with FILTER 2 ON (checked in the emulator only).
  - FILTER 2's knobs are not in an LFO's DEST list yet; trig copy / paste does not carry FILTER 2's locks.

## v0.70.1 (23 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2-all, with upstream v0.70 (INKEY) merged (source claude/main-next-70 1c4416b3)
- **File:** DN2wishes_v0.70.1_a9c41156_TEST.syx
- **SHA-256:** a9c41156aaf6568df17b226e3aaf3b04bcfd54a64dda2de97ba13389314232b1
- **Hardware:** Not installed.

**Changes**

  - Everything in v0.69.2-all.
  - ARP OFS IN SCALE (SETTINGS > PERSONALIZE, off by default): each arp step's offset counts degrees of the
    track's KB SETUP scale. [UP] on an active step in the ARPEGGIATOR menu keeps that step in semitones.
  - In-key transpose: [KEYBOARD] + [FUNC] + [+]/[-] moves the active track by degrees of its scale (-7..+7),
    kept per track in each pattern, MIDI tracks too.
  - PERFORM: a macro moves every voice playing its track.
  - Both in-key features are w-winter's mods from upstream, moved to OS 1.12 here.

**Checks on this file**

  - Passed: the brick-risk steps (preflight, RAM map, boot, SAFE MODE, machines, engine, UI fuzz and the rest),
    the in-key arp and degree checks, PERFORM's two steps, the MIDI arp, KEYBOARD HOLD, microtuning, the PARA chord
    through both processors (after a fix to its test).
  - Failed: a PARA chord on a track moved +2 degrees plays C E G as E G# B, not E G B (see Known issues).
  - Unit tests: 1509 passed, 25 skipped, 5 failed; the same 5 fail on the main build.

**Known issues**

  - PARA and in-key transpose: a chord's joined notes move in parallel with its first note, not in key.
  - Not checked on the DN2 yet.

## v0.69.2-f2 (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2
- **File:** DN2wishes_v0.69.2-f2_76d1fcee_TEST.syx
- **SHA-256:** 76d1fcee5bbc2bd0c670120d150661040a4d83f3e285168b3dc1fe48629f7025
- **Hardware:** Not installed.

**Changes**

  - FILTER 2: a second filter on every machine, after stock's filters. [FLTR] now has three pages: FLTR 1/3 and 2/3
    are stock's, FLTR 3/3 is FILTER 2 (MODL MODE DRIV KEY.T / FREQ RES ENV MIX).
      - MODL: OFF (the default, every old sound), SVF, LADR, OTA, DIOD, MS20 (ANALOG 2's filters). MODE: LP12, LP24,
        BP, HP, NTCH.
      - ENV moves the cutoff by stock's own FILTER envelope (FLTR 1/3's ATK DEC SUS REL); 64 is none.
      - H turned is MIX; H pushed switches SER (after filter 1) and PAR (beside filter 1).
      - Every knob but H opens its routes popup on a push; a trig held + a knob turned is a p-lock.
      - Saved with the sound. Stock firmware and older builds play the sound with filter 1 only.
  - VOICE BUDGET counts FILTER 2 in a voice's cost, and checks a stock machine's note when its track has FILTER 2 ON.

**Known issues**

  - Checked in the emulator and the DSP runner only, not yet on the unit.
  - FILTER 2's knobs are not in an LFO's DEST list yet (routes from FLTR 3/3's popup only); no moving lines under them.
  - Trig copy / paste does not carry FILTER 2's locks.
  - Holding [FLTR] on FLTR 2/3 no longer shows stock's values while held (the FLTR overview still comes after a second).

## v0.69.2-all (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2-fdn8lite2, with v0.69.2-fdn8hw and v0.69.2-dualboot combined (source 50f84725, now on main)
- **File:** DN2wishes_v0.69.2-all_43117209_TEST.syx
- **SHA-256:** 43117209a2a2114ff254cd4085c694ea566e687ee493cd8c3b3a6b3d245f19ad
- **Hardware:** Not installed. Offered on the Wishes builder as the hidden TEST entry (Shift+click on Build).

**Changes**

  - Everything in v0.69.2-fdn8hw (FDN8 as hardware loops) and v0.69.2-dualboot (SAFE MODE with the stock sound).
  - MACHINE SEL: each DT2 sample machine has its own icon.
  - The system meter's bottom line counts NOTE / CUT / FX: notes, voices and inserts the guard left out since power-on.
  - None of our screens (meter, overview, scope) draws over stock's dialogs or the OS upgrade screen.

**Checks on this file (all passed)**

  - The brick-risk steps (preflight, RAM map, boot, machines, engine, UI fuzz and the rest), SAFE MODE's steps, the
    moves, the erase, meter, mix overview, line redraw, long keys, dialogs; the SHARC runner's fdn8, insbus, stockout,
    ghost and delay steps; the unit tests (65 passed, 4 skipped).

**Known issues**

  - Not checked on the DN2 yet: SAFE MODE with the stock copy, the FDN8 saving, the meter line.

## v0.69.2-fdn8hw (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2-fdn8lite2 (B side of an A/B; A is v0.69.2-fdn8lite2)
- **File:** DN2wishes_v0.69.2-fdn8hw_91275dca_TEST.syx
- **SHA-256:** 91275dca4431790bd90cbb786aab99ad0e1a21f4de7a4fdc041c7a11767c6a57
- **Hardware:** Not installed.

**Changes**

  - FDN8 (the bus inserts and the send reverb) runs its sample loops as the DSP's hardware loops: the
    loop's count and jump back cost nothing a pass. The sound is unchanged, bit for bit.
  - In the emulator's count, one playing bus FDN8 costs about 4 % less (15,006 -> 14,424 a block) and the
    send reverb about 1.4 % less (17,618 -> 17,365). VOICE BUDGET's table carries the new costs.

**Known issues**

  - The saving on the unit is not measured yet (the FDN8 ladder against v0.69.2-fdn8lite2).

## v0.69.2-dualboot (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2
- **File:** DN2wishes_v0.69.2-dualboot_9f6a387d_TEST.syx
- **SHA-256:** 9f6a387d80e4b545a8e8af6fd18aa38e6bd3b750504ce9d77fe33289d0eba0a7
- **Hardware:** Not installed.

**Changes**

  - SAFE MODE can start Elektron's stock sound engine. The +Drive can hold stock 1.12's DSP program (sent once
    over USB, from the builder page after a flash from the page, or with `scripts/stock7_cli.py`). The firmware
    accepts only that exact program, checks every sector, and writes its header last, so a half-sent copy is never used.
  - With the copy there, SAFE MODE (STOP held at start, or after a failed start) plays with the stock sound. With no
    copy or a damaged one, SAFE MODE is silent, as before. A second SAFE MODE start in a row is always the silent one.
  - SAFE MODE still writes nothing to the +Drive. ERASE MOD DATA also erases the copy.

**Known issues**

  - Not checked on the DN2 yet: sending the copy, and SAFE MODE with the stock sound.

## v0.69.2-fdn8lite2 (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2-fdn8lite
- **File:** DN2wishes_v0.69.2-fdn8lite2_76e48431_TEST.syx
- **SHA-256:** 76e48431743345f174f916181a0587e559f92cf5c5b69e506c772bd4364fa1c6
- **Hardware:** Not installed.

**Changes**

  - The insert guard charges a bus FDN8 18,500 a block, its cost measured on the unit (about 17.8-18.4k,
    v0.69.2-fdn8lite's ladder) plus a small margin; it charged 15,200, the emulator's figure. The guard
    admits a bus FDN8 only when that cost still fits before the deadline. The sound is unchanged.

**Known issues**

  - With many bus FDN8 playing, fewer may be admitted at once than on v0.69.2-fdn8lite (not yet measured
    on the unit).

## v0.69.2-fdn8lite (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.2
- **File:** DN2wishes_v0.69.2-fdn8lite_0cd88167_TEST.syx
- **SHA-256:** 0cd88167c301725269bb13850a6fe14ac34d164817ba7462b64b1e5ea2a4163c
- **Hardware:** Installed on the unit 22 Nov 2026. The FDN8 ladder (INSERT 1 = FDN8 MIX 100 on T1..T8, chords
  waking the stock voices, the system meter's D per rung): D 75.1 % with none playing, 77.8 / 80.4 / 83.1 % with
  1 / 2 / 3, then 84.4 % and 4 insert skips a block from 4 to 8: one playing bus FDN8 costs about 17.8-18.4k cycles a
  block (was about 22-24k), and 4 run at once (was 2-3).

**Changes**

  - The FDN8 INSERT on a track's bus runs HALF, the User's pick from the A/B: the reverb's tank at 24 kHz,
    two input diffusers instead of four, the same eight lines, delay times and decay time. The wet's top is
    about 9 kHz (the first second of the tail a little darker on bright hits).
  - The SEND reverb (TYPE FDN8 / LONG on the Reverb page) is unchanged, bit for bit as v0.69.2.
  - XDLY's code moved to another place in the DSP's memory; it plays as before.

**Known issues**

  - The insert guard still charges a bus FDN8 15,200 (the emulator's figure), under its cost on the unit
    measured above; fixed in v0.69.2-fdn8lite2.
  - The sound at the DN2's levels: no listening check recorded on this file.

## v0.69.2 (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.69.1
- **File:** DN2wishes_v0.69.2_bcb44e39_TEST.syx
- **SHA-256:** bcb44e3945cb0cc79bb1e56f73240ca11d10d199cdfb676acc6a23c45de39397
- **Hardware:** Not installed.

**Changes**

  - Our data on the +Drive moves out of the places upstream's firmware uses, and upstream's own
    features go back to upstream's places. The first power-on copies each one once; nothing is lost
    and the old places are only read:
      - the tunings to upstream's tunings place (projects' tunings are now where upstream keeps them);
      - the bank lists B..D back to upstream's places;
      - the wishes record to a bigger table: 92,160 records (was 59,392);
      - SAFE MODE's record and the DSP program's copy to places of ours (at the first boot itself).
  - None of this changes a sound or a page.

**Known issues**

  - The first power-on after flashing does the copies: a few seconds more before the bank lists
    and the tunings are read (not measured on the unit).
  - Checked in the emulator only, not yet on the unit.

## v0.69.1 (22 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.5, moved onto upstream v0.68 (ICONS) and v0.69 (PERFORM)
- **File:** DN2wishes_v0.69.1_440085e4_TEST.syx
- **SHA-256:** 440085e4a4826fb3e11184c9871125922fcdcd0b9823ac2c14987c4c8c39eec5
- **Hardware:** Not installed.

**Changes**

  - From upstream v0.69: PERFORM. Hold [MOD] and press [FX]: eight macros A-H, each moving up to five
    parameters on any tracks by its own depth, added on top of the sound, its LFOs and p-locks. Push a
    knob for MODULATION SETUP; FUNC + YES is PERF MUTE; saved with the project.
  - From upstream v0.68: MACHINE SEL icons. Upstream's machines show the owner's icons, drawn small for our
    two-column MACHINE SEL: MACHINEDRUM, MONOMACHINE, FM+ STAT, PAR and DYN, the six sample machines and
    BOUNCE. Our own machines and the stock machines keep their icons.
  - From upstream v0.68: FLEX takes 12 dB louder. A take of a track at GAIN 0 plays +24 dB over the old
    unity (was +12), a take of MAIN or IN +24 dB (was +12). A track's take is still stored 18 dB lower
    until it plays, so a loud track has 18 dB more room before its take clips than on upstream's
    firmware (on the SHARC runner, the loudest test sound's take peaks 9 dB under the clip).
  - The inserts of every project move to another place on the +Drive, so they no longer sit where
    PERFORM keeps its macros. The first power-on copies them once; old projects keep their inserts.
  - Not taken from upstream v0.69: the DSP limit in MACHINE SEL. VOICE BUDGET stays: it prices every
    note, and knows our machines, the filters, the inserts and PARA.
  - VOICE BUDGET prices the A2 filter types (SVF, LADR, OTA, DIOD, MS20) per filtered voice (they were
    priced about 4 times too low).

**Known issues**

  - A MAIN or IN take saved as a sample plays 24 dB quieter than it did live (as upstream).
  - The FLEX levels are measured on the SHARC runner only, not yet on the unit.
  - PERFORM, the inserts' move and the icons are checked in the emulator only, not yet on the unit.
  - ERASE PROJECT does not clear the macros (as upstream).
  - Turning a macro is not recorded into patterns yet (as upstream).
  - The gate's flexplay check (a FLEX buffer played by a ONESHOT note, both processors) fails its pitch check, as
    the known feature issue it has been since v0.56 (not blocking).

## v0.67.5 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.4-outs
- **File:** DN2wishes_v0.67.5_06aa7488_TEST.syx
- **SHA-256:** 06aa7488ca79e60ee72cd960d200ad5d570de76776dd689b86acf7cc05ee36ec
- **Hardware:** Installed on the unit. The User's checks (22 Nov 2026): the inserts TAPE, FOLD, HARM and RING, the Machinedrum track effects and ANALOG 2 (DIOD and SVF LP24, DRV high) sound as on v0.67.4-outs, and the DSP load on a heavy pattern is lower: all work.

**Changes**

  - Nothing new to hear or see. The DSP spends less time on the changes below; each gives the same
    output and memory words as before (the model and the SHARC runner).
  - Inserts, 32 slots, worst of 5 knob settings: TAPE -9.7 %, FOLD -22.2 %, RING -24.5 %, HARM -10.5 %.
  - Machinedrum track effects (AM, EQ, HP, LP, all four on, any MD machine): 4,937 -> 2,598
    instructions a voice-block (-47 %).
  - ANALOG 2 at its worst (LP24, WAV2 SIN synced): DIOD 16,849 -> 16,254, SVF 16,625 -> 16,030.
  - EFM-CY at its worst: 20,033 -> 17,378.
  - Room: the DSP program has 5,587 bytes left of the 1 MiB upload.

**Known issues**

  - The costs are the model's figures; the unit's FUNC meter has not measured each one.
  - EFM-CY's change is proved in the model only; no runner step plays EFM-CY itself.
  - sharc:drum fails "every DRUM run sounds" on crash-reverse and crash-random (peak 0.0004 in its
    16 ms window; the DSP is bit-exact to the model). The same since DRUM stage 4 (v0.66.1's source).
  - SAFE MODE's Transfer is not measured on the unit. The MIDI arp is not tested on our unit.

## v0.67.4-outs (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.3
- **File:** DN2wishes_v0.67.4-outs_7ca78321_TEST.syx
- **SHA-256:** 7ca783216d3e598b495fabc8b7b83f2d4aab9a16b67b6b28ade3eb71a895a9a0
- **Hardware:** Installed on the unit. The User's checks (22 Nov 2026): the OUTPUTS overview in Overbridge, USB audio and USB MIDI modes, a track's and the analog output's clip marks, the REC and IN bars while recording: all work.

**Changes**

  - The MIXER overview is replaced by the OUTPUTS overview (FUNC + hold [MOD] 1 s, the same keys). It
    shows only the places where audio can really clip (the fixed-point outputs): 25 bars, each 48 dB
    with its top at that output's own full scale, and a peak tick for the last 3 s. TRK 1-16 (each
    track's Overbridge / USB channel), FX D R C (the send returns' channels), OB L R (Overbridge / USB
    main), OUT L R (the analog outputs and headphones), IN (the input) and REC (the recorder, while it
    records).
  - A dotted bar: that output is not in use (the tracks, returns and OB live in Overbridge mode; in USB
    audio mode only the USB OUT pair; REC only while recording; OUT and IN always).
  - A block above a bar: that output clipped while in use (it stays until the overview has been up
    2 s); its group name turns white on black and the title names it, e.g. "CLIP 5 R OUT".
  - A voice's own clips (engines, inserts, XDLY) are not on this page. The CLIP title label and the
    MIXER pages' "!" are unchanged.
  - DSP: the recorder's level is sent to the ColdFire (our code only; no stock DSP code changed).

**Known issues**

  - One clip mark per pair (a track's L and R, the main's, the analog outputs', the input's): a mark
    cannot say which side.
  - The input's Overbridge channels use the input converter's clip test, not a test of the Overbridge
    words (the same if the input reaches Overbridge at unity: inferred, not measured).
  - As v0.67.3: SAFE MODE's Transfer not measured on the unit; MIDI arp not tested on our unit;
    sharc:drum's crash-reverse / crash-random window fails.

## v0.67.3 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.2
- **File:** DN2wishes_v0.67.3_b9705c59_TEST.syx
- **SHA-256:** b9705c5911cbaf1afa21cdb5a00b88ce3da36487a4b0c261464440bdc7bc4257
- **Hardware:** Installed on the unit. The User's checks (22 Nov 2026): the MIXER overview, [TEMPO] and [PRESET] held a second, and FM+, VO-6, DPRO-DENS / DDRW, SOPHIE and PLAITS-STRG sounding as on v0.67.2: all work.

**Changes**

  - Engines faster, bit-exact (each engine's output and state words identical over its sweep), in
    instructions a voice-block at their worst: FM+ PAR 19,344 -> 15,888 (-18 %), FM+ STAT 13,498 ->
    11,434, FM+ DYN 13,540 -> 11,476; VO-6 25,518 -> 22,544 (-11.7 %); DPRO-DENS 19,904 -> 19,454,
    DPRO-DDRW 12,136 -> 11,956; SOPHIE KICK 16,057 -> 15,577; PLAITS STRG 19,051 -> 18,827. The
    VOICE BUDGET's cost table is regenerated with them.
  - MIXER overview: FUNC + hold [MOD] 1 s shows all 16 tracks, the 3 send returns and the main L R,
    live (10 times a second, 48 dB); let go: the screen you were on. A tap still opens stock's MIXER,
    on the release.
  - [TEMPO] held 1 s: the big CPU / RAM meter while held (a tap: stock's TEMPO). [PRESET] held 1 s:
    the sample browser for the active track (browse only on a track with no sample machine; a tap:
    stock's). The old FUNC tap-then-hold gesture for the meter is gone: FUNC is stock's again.

**Known issues**

  - SAFE MODE's Transfer is not measured on the unit.
  - The MIDI arp is not tested on our unit; HOLD with the arp on a MIDI track untried.
  - sharc:drum fails on crash-reverse and crash-random (see v0.67.1).

## v0.67.2 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.1
- **File:** DN2wishes_v0.67.2_623fb5bb_TEST.syx
- **SHA-256:** 623fb5bb8b0459713a746a5275b6b1b1bb19a18526402d6b0e454454b798db6f
- **Hardware:** Not recorded.

**Changes**

  - SAFE MODE: if the firmware stops the DN2 from starting (a crash or freeze
    before the UI has run 30 s), the next start comes up in SAFE MODE: stock OS 1.12's own ColdFire
    code, byte for byte, no DSP program (no sound), an empty project. A fixed firmware can then be
    sent with Elektron Transfer over USB (about 1 min) instead of the Early Start-up Menu over DIN MIDI
    (about 12 min, still the last resort).
  - STOP held alone for 1 s within the first ~3 s after power-on also enters it; a STOP tap does
    nothing special; FUNC + STOP (stock's maintenance combination) does not enter it. The question
    is on stock's own window: LAST START FAILED (or STOP HELD AT START), START SAFE MODE? Y/N. YES:
    SAFE MODE stays. NO: one normal start.
  - Power cycles while starts keep failing come back to SAFE MODE until 2 tries are spent, then a
    normal start. A newly flashed build starts from a fresh record. Nothing is written to the +Drive
    in SAFE MODE.
  - The route probe is taken out (its job is done); routes are 12 bytes, as v0.67.1 A.

**Known issues**

  - SAFE MODE's Transfer is not measured on the unit (the emulator's update chunks pass; the whole
    file and the "UPGRADE OS NOW?" question after the last chunk are not).
  - An earlier v0.67.2 build (7a1031fc) entered SAFE MODE on a single STOP tap. It was withdrawn
    before delivery; this file needs the 1 s hold.
  - The MIDI arp is not tested on our unit; HOLD with the arp on a MIDI track untried.

## v0.67.1-route8 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.1 (variant B of a CPU A/B)
- **File:** DN2wishes_v0.67.1-route8_c7f8ee21_TEST.syx
- **SHA-256:** c7f8ee218fcb857763c19b8d558d44455e38559582a200315dd6d51286a7c57e
- **Hardware:** Installed on the unit 21 Nov 2026. CPU profile on the unit (the same pattern playing, read only): the route evaluation (mx_probe + mx_eval) 12.59 -> 10.41 % of the CPU (-2.18) against v0.67.1 A, but the whole meter +0.61 % of the CPU, from audio_isr (cause not measured). A ran on the LFO page, B on the compressor page.

**Changes**

  - v0.67.1 with 8-byte routes: a route in 8 bytes instead of 12 (a voice's table 220 bytes, 14
    cache lines instead of 20; 4 more instructions a route). The emulator proves every frame
    byte-identical to the 12-byte build.

**Known issues**

  - The A/B ran on two different pages, so the net result is not settled. v0.67.2 keeps the 12-byte
    routes.
  - Only the route-table feature steps ran on this file; the SHARC steps ran on v0.67.1 A.

## v0.67.1-keys (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.1 without the route probe
- **File:** DN2wishes_v0.67.1-keys_0f8c8533_TEST.syx
- **SHA-256:** 0f8c8533e98523112e4a35d6b391a1037a94353657c515a6ea8cebb5ac94530c
- **Hardware:** Not recorded.

**Changes**

  - The MIXER overview of v0.67.1-mixovw.
  - [TEMPO] held 1 s: the big system meter (DSP, CPU, RAM) while held; a tap still opens the TEMPO
    screen; FUNC + [TEMPO] is still tap tempo. The old "tap FUNC then hold it" gesture shows nothing
    now.
  - [PRESET] held 1 s: the sample browser for the active track; it stays up after the release. On a
    track with no sample machine it only browses (no LOAD TO TRK). A tap is still the PRESET / KIT
    menu; FUNC + [PRESET] is still PERFORM KIT.

**Known issues**

  - Supersedes v0.67.1-mixovw. Its keys are in v0.67.3.
  - The overviews step fails at its VOICE part; the base build fails the same check (not this
    change).

## v0.67.1-mixovw (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.1 without the route probe
- **File:** DN2wishes_v0.67.1-mixovw_81b7e522_TEST.syx
- **SHA-256:** 81b7e522cca54f7a62bf14e4ef3d0a58b85935aa0ff34c50617d679085af76ce
- **Hardware:** Not recorded.

**Changes**

  - MIXER overview: FUNC + hold [MOD] 1 s shows every channel's live level at once (tracks 1-16, the
    send returns D R C, the main L R; bars of 38 px over 48 dB, a peak tick of the last 3 s, a clip
    block above a bar until seen 2 s, CLIP in the title while a clip is recent). 10 updates a second.
    Let go: the screen you were on.
  - A short FUNC + [MOD] still opens or steps stock's MIXER, on the release (stock: on the press).
    Stock's value view while FUNC + [MOD] is held is gone.
  - Measured in the emulator: +0.56 % of the CPU while the overview is up with every bar moving;
    nothing when it is closed.

**Known issues**

  - Superseded by v0.67.1-keys.
  - The overviews step fails at its VOICE part; the base build fails the same check (not this
    change).

## v0.67.1-fdn8dma (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.1 without the route probe (B side of the FDN8 DMA A/B; A is v0.67.1-fdn8off)
- **File:** DN2wishes_v0.67.1-fdn8dma_88835a74_TEST.syx
- **SHA-256:** 88835a7407d64592b6f9211b068f510c483989d199e63edd8f9adcf11c7cafdf
- **Hardware:** Installed on the unit 22 Nov 2026, after A. The DSP load measured on the unit was 2.5 to 3 % of the DSP higher than A's, so the pilot is dropped. PLAITS MDAL (its mode pairs on the DSP's second processing element) played on the chip on this file; its sound is not yet checked by ear.

**Changes**

  - A pilot: FDN8 (the send reverb and the 8 bus FDN8 instances) reads its 8 delay lines' windows from
    L1 instead of DDR. Every block, MDMA0 (a memory-to-memory DMA that stock 1.12 never programs,
    measured with v0.66.2-mdmaprobe) copies the 264 words the lines read in that block from the
    instance's DDR ring to L1. If the copy is not complete when it is read, the block reads the ring
    as before. The output is the same either way.
  - The FDN8 rings are made write-through ranges of the DSP's data cache, so every DSP write to a
    ring reaches DDR before the DMA reads it.

**Known issues**

  - Dropped: slower on the unit, as measured above. The emulator's estimate (about 2 to 2.5 % of the
    DSP saved) could not include the write-through ranges' cost (the emulator has no cache); why the
    unit is slower is not measured.

## v0.67.1-fdn8off (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.67.1 without the route probe (A side of the FDN8 DMA A/B)
- **File:** DN2wishes_v0.67.1-fdn8off_ce8c74b5_TEST.syx
- **SHA-256:** ce8c74b5c6bbb3f2539173e088843fdb38ecfd06e852a4543fbe909573e07b5e
- **Hardware:** Installed on the unit 22 Nov 2026 for the FDN8 DMA A/B (see v0.67.1-fdn8dma).

**Changes**

  - The v0.67.1 source with every build switch off (no route probe): the FDN8 DMA pilot's code is not
    placed. Byte-identical to that source's own build.

**Known issues**

  - None of its own.

## v0.67.1 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.66.1, moved onto upstream v0.67 (MIDIARP) (variant A of a CPU A/B; B is v0.67.1-route8)
- **File:** DN2wishes_v0.67.1_9cd23a57_TEST.syx
- **SHA-256:** 9cd23a577186d924b9982cf63e7643b46987310180908004c51b4e2f0be80a9e
- **Hardware:** Installed on the unit 21 Nov 2026; CPU profile on the unit for the A/B (see v0.67.1-route8).

**Changes**

  - From upstream v0.67: the ARPEGGIATOR menu opens on a MIDI track. With the arp on, the track's
    notes (keys and sequencer trigs) go through the arp and out over MIDI, one note per arp step, its
    length N.LEN (INF sent as the longest finite length). Arp off: stock MIDI. Synth tracks unchanged.
    (Angel Linares's work.)
  - ANALOG 2 sounds different, by the User's picks: SQR from one BLEP, DRV a one-sided tanh of degree
    4, the WDTH side through a linear SVF at 0.97 of its level, trimmed at low RES (LADR, OTA, DIOD).
    On the full peak grid never louder than before.
  - MOD SETUP rows editable: in the routes popup, VEL MW PB AT BC KEY edit stock's own MOD SETUP
    entries (turn = depth, YES adds or unmutes, NO mutes, NO held or FUNC + NO deletes; NOT IN SETUP
    where stock's list does not offer the knob; /V per voice, /T per track).
  - DIST's onset from the block's own peak, with no fade-in.
  - The FX title icon stays while the page name is up.
  - Matrix: a conversion goes live with its track's table in one step; a copy, carry or clear that
    finds the wishes table locked is queued, never dropped.
  - PARA's costs measured as one voice; the VOICE BUDGET prices a chord's slot by its notes.
  - Faster, the same sound (bit-exact): PERC's constants read from a pool (-6,424 bytes of DSP
    program), the MD / PERC voice resampler, ANALOG 2 / JUNO / the A2 filters, our FX at their worst
    frame (FDN8, the inserts, XDLY, JSEND; the bus FDN8's diffusers moved to L2), and the ColdFire's
    hot paths in assembly.
  - A route probe (this file only): it reads each voice's route table once before the matrix runs, so
    the CPU profile shows what the table's cache-line fills cost. It costs about 767 instructions a
    frame and exists only to measure.

**Known issues**

  - SAFE MODE is not in this file (the User: "leave it for later"); it comes in v0.67.2.
  - The MIDI arp is not tested on our unit (upstream's only); HOLD with the arp on a MIDI track
    untried.
  - sharc:drum (a feature step) fails "every DRUM run sounds" on crash-reverse and crash-random: a
    crash with a slow attack has not swelled yet in the step's 16 ms. The DSP is bit-exact to the
    model; the same on v0.66.1's source.
  - Unit test test_apopt fails: the committed apopt.wasm is not rebuilt byte for byte by any clang
    here. Not firmware.

## v0.66.2-mdmaprobe (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.66.1
- **File:** DN2wishes_v0.66.2-mdmaprobe_e074bd70_TEST.syx
- **SHA-256:** e074bd7023418caee8f2e66ba91554a3b5d3ee457a253518c7c0d9042cd8e919
- **Hardware:** Installed on the unit 21 Nov 2026. Read on the unit (a 6-minute and a more than 1-hour reading): stock 1.12 never programs MDMA0 and MDMA1, so they are free for our use.

**Changes**

  - v0.66.1 plus a read-only probe that shows which DSP DMA channels stock 1.12 uses while the DN2
    plays. Every 16th idle packet on the link to the ColdFire carries the registers of one pair of
    channels (12 pairs: SPORTs, SPIs, link ports, MDMA0-3); the DSP only reads them. Sound
    bit-identical to stock (sharc:stockout passed).
  - Claude reads it through the test channel.

**Known issues**

  - The ColdFire's play positions, DSP load and insert telemetry come 1/16 less often.
  - SPI0 and SPORT5-7 are not probed.

## v0.66.1 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.65.1 with every feature merged since, moved onto upstream v0.66 (NXT)
- **File:** DN2wishes_v0.66.1_934b798b_TEST.syx
- **SHA-256:** 934b798b9c94bc66e813d888e4c4b7c7d2ce655f8af5a154b8d60654b0f494b6
- **Hardware:** Installed on the unit 21 Nov 2026.

**Changes**

  - From upstream v0.66: a slide lasts until the track's next trig (NXT, SLEN's first choice and
    what a slide trig gets with no SLEN). Slide trigs with no SLEN used to last 1 step: projects with
    plain slide trigs sound different. FM+ DYN: FUNC + turn on 1FRQ and 2FRQ jumps to whole ratios.
    FLEX takes of MAIN and IN are recorded as they come in and played back 12 dB up.
  - FLEX level: a take of a single track now plays at upstream v0.65's level (the User's choice),
    5.86 dB under v0.65.1's.
  - The combined v0.66 file, with everything of v0.65.1 and: ENV2 routes; the MIXER CPU work; the
    ghost-audit fixes; a plain knob push opens the routes popup; CLIP for the engines' own clips; the
    moving line on p-locks; note-start knobs live (SOPHIE DCAY, TB-303 DEC, JUNO RES, DRONE GLID and
    GLTY).
  - No limiter, levels instead: DRONE's and ANALOG 2's output knees are gone; TB-303 -4.5 dB, ANALOG 2
    -4.0, JUNO -3.0, DRONE -2.0; DPRO-DDRW's MIX gain 1.5 (its level made up after the machine).
  - DRUM: balance knobs (KICK CLIK, SNARE / TOM / hats NOIS, CLAP TAIL, cymbal BELL), CURV on KICK, no
    type reaches the soft clip's flat top, and every coefficient knob follows modulation and p-locks
    while a hit rings.
  - AMP ON/OFF on DRUM, MACHINEDRUM, SOPHIE and PLAITS' BD / SD / HH: on stock's AMP page, H is AMP
    ON/OFF, OFF by default (the drum's own decays are the hit). Stored per sound; old sounds read OFF.
  - Insert p-locks and modulation: each track's 14 insert knobs can be p-locked and are matrix
    destinations (all tracks updated 187.5 times a second).
  - INSERT SEL (push A on an INSERT page) with the FX icons; the item's icon in the title bar. The
    icon art is a placeholder.
  - CPU and DSP savings, nothing you hear changes; the VOICE BUDGET reads the right cost for every
    machine (JUNO read a MACHINEDRUM cost, the DRUM types read 0).

**Known issues**

  - Upstream v0.66's own: a MAIN or IN take saved as a sample plays 12 dB quieter than it did live;
    micro timing and trig conditions are not counted for NXT.
  - The first build (dc5839c6) failed the DSP hardware rules (AMP ON/OFF's hook stored a DAG register
    through its own DAG) and was never delivered; fixed in this file.
  - DSP program room: 553 bytes left of the 1 MiB upload. USB upgrade: 75,738 bytes free.
  - v0.65.1's known issues stand.

## v0.65.1 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.64.1 with ENV2 routes, moved onto upstream v0.65 (BANKS)
- **File:** DN2wishes_v0.65.1_9b89e2b9_TEST.syx
- **SHA-256:** 9b89e2b956855019a9f48fce8bbc5b8797ceeb77f5aa5b668d361248199d87c2
- **Hardware:** Not recorded.

**Changes**

  - From upstream v0.65: PROJECT RAM in four banks A-D (508 slots, then the FLEX buffers). Turn SAMP
    past A127 to go on to B001; FUNC + UP / DOWN in the sample list jumps a bank; SAMP's box and the
    list show the bank letter; LOAD TO PROJECT fills the first empty slot from the track's bank on;
    p-locks, sounds and kits keep the bank. Old projects are bank A.
  - The firmware is packed tighter: the USB upgrade has 85,737 bytes free (v0.64.1: 14,229).
  - FLEX level: ours kept (GAIN 0 plays a track's take at its source's level); upstream's new number
    is not taken.
  - The bank lists are kept at other +Drive sectors and RAM addresses than upstream's, because
    upstream's are ours.

**Known issues**

  - Bank lists made by upstream's v0.65 firmware are not read by Wishes; bank A is the same on both.
  - The recorder records into bank A only (upstream's).
  - None of the features from the other branches is in this file (they are merged next).

## v0.64.3 (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.64.1
- **File:** DN2wishes_v0.64.3_9e190d03_TEST.syx
- **SHA-256:** 9e190d03890d2395df828fbdf435f4aae84a5c4d3512242ede07b04397854895
- **Hardware:** Not recorded.

**Changes**

  - The combined v0.64 file: v0.64.1 plus ENV2 routes, the MIXER CPU work (v0.62.7-mixcpu), the
    ghost-audit fixes (v0.62.7-ghost), the plain knob push, and CLIP for the engines' own clips
    (v0.62.7-clip).
  - The DSP's sample-machine code is 966 bytes smaller (the recorder's ARM start was three copies of
    the same code).

**Known issues**

  - DPRO-DDRW lights CLIP at its defaults.
  - The ghost delay's cause is not found.
  - Feature steps were not run to the end.

## v0.64.1-liveknobs (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.64.1 with ENV2 routes
- **File:** DN2wishes_v0.64.1-liveknobs_9771ba9d_TEST.syx
- **SHA-256:** 9771ba9d1d5651df008708226b67bdeddf0aa15e2a59b8e12f9864fba4739b71
- **Hardware:** Not recorded.

**Changes**

  - Knobs that were read only when a note starts now follow LFOs, routes, p-locks and hand turns
    while the note rings: SOPHIE DCAY, TB-303 DEC, JUNO RES with every wave off, DRONE GLID and
    GLTY. Each voice re-reads them every 10.7 ms. Knobs not moved: bit-identical to v0.64.1.

**Known issues**

  - DRUM's knobs are a separate build that does not fit the DSP upload yet.
  - Not verified on the unit.

## v0.64.1-line-locks (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.64.1 with ENV2 routes
- **File:** DN2wishes_v0.64.1-line-locks_7c1be370_TEST.syx
- **SHA-256:** 7c1be3702a1fa6a315ac6f17847353678b2f6ebdc177e3b02e3648d3c92b1949
- **Hardware:** Not recorded.

**Changes**

  - P-locks show with the moving line: a step with a p-lock draws the line at the locked value while
    the knob and its number stay at the sound's value. Also for parameter slides and sound locks.
  - PER NOTE in the routes popup's header on controls read only when a note starts (TB-303 ACC and
    SLID, DRONE HOLD, DRUM's TYPE, a sample machine's SAMP and BUF, ...).
  - ENV2's MODE, RSET and H are destinations of routes; ENV2's HOLD can be p-locked.

**Known issues**

  - Not verified on the unit.

## v0.64.1 (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.6, moved onto upstream v0.63 and v0.64
- **File:** DN2wishes_v0.64.1_4d89996b_TEST.syx
- **SHA-256:** 4d89996b0edb513860dc616c16a590aeb88e2f44c883eb32f158e697ed26a03f
- **Hardware:** Not recorded.

**Changes**

  - From upstream v0.64: keyboard HOLD. PTN + KEYBOARD turns HOLD on or off (the screen says KB HOLD
    ON / OFF while PTN is held). It is stock's sustain pedal on all 16 tracks. Works with trig keys,
    MIDI in, chords, the arp and microtuning.
  - A note held by HOLD (or a MIDI sustain pedal) is never taken by another track's note nor stolen
    by the VOICE BUDGET (ours, same rule as DRONE HOLD).
  - From upstream v0.63: saving a FLEX buffer never normalises; a saved take carries our headroom
    mark so its slot plays at the buffer's level.
  - FLEX level: ours kept (GAIN 0 plays a track's take at its source's level); upstream's +24 dB is
    not taken.

**Known issues**

  - PTN + KEYBOARD no longer switches KEYBOARD mode (upstream's choice).
  - Only the checks that guard against bricking had finished when this file was made.

## v0.62.7-mixcpu (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.6
- **File:** DN2wishes_v0.62.7-mixcpu_aacf178c_TEST.syx
- **SHA-256:** aacf178cded438f7965258fdca1291c3e507be50f9312c93ccd2bc6994ea8ef5
- **Hardware:** Not recorded.

**Changes**

  - MIXER pages use less CPU (on the unit: 68 % on a SYN page, 75 % on Internal Mixer 2/5): the
    meters are drawn a column at a time (34,000 -> 5,200 instructions a draw), stock's full redraws
    of the MIXER pages are held to 10 a second, and Overbridge / USB main's peaks are measured by
    the DSP (that was 1.56 % of the CPU in Overbridge mode).

**Known issues**

  - The release check's SHARC test for the Overbridge peak code failed on a status flag (fixed on
    the branch, not in this file).
  - Superseded by v0.64.3.

## v0.62.7-ghost (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.6
- **File:** DN2wishes_v0.62.7-ghost_c8ee5265_TEST.syx
- **SHA-256:** c8ee526552b151e5184e08c8bbfd5976571865976a4fbb43d66e0e397f725824
- **Hardware:** Not recorded.

**Changes**

  - The sample link refuses packets aimed below the sample pool (such a packet wrote 124 words where
    stock's reverb and delay and our bus delays live). Nothing you can hear changes.
  - New checks that every DSP memory area is listed, and that output is the same with garbage in the
    delay areas.

**Known issues**

  - The cause of the delay that comes back long after playing is not found; one possible path is
    closed.

## v0.62.7-clip (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.6
- **File:** DN2wishes_v0.62.7-clip_145984a7_TEST.syx
- **SHA-256:** 145984a7b5aa0969f13252294422dbdfe288f5d31485af3da707f805c1a81093
- **Hardware:** Not recorded.

**Changes**

  - Every flat ceiling or protective limiter inside a voice, an insert or the send delay lights CLIP
    and the track's ! on the mixer pages (DRONE and ANALOG 2 knee, PLAITS, DRUM's drive, the
    Machinedrum and Monomachine limiter, PERC, the A2 filter models, the inserts, XDLY). Nothing you
    hear changes: it only reports.

**Known issues**

  - DPRO-DDRW lights CLIP at its defaults (it really sits on its limiter).

## v0.62.6 (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.5
- **File:** DN2wishes_v0.62.6_9d72c027_TEST.syx
- **SHA-256:** 9d72c02752a0f75e3b5ba976da761e7fa01ee99bc0574a0d8b766fa79f71416c
- **Hardware:** Not recorded.

**Changes**

  - One file for DRUM, the mixer meters and UP / DOWN pages (v0.62.5-drum, -mixmeter, -mixbang,
    -updown), plus three fixes.
  - DRUM: 55 presets (DRM 01..55) in the repo's presets folder (they need this firmware).
  - Clips count only where they matter: the analog outputs, the input, the recorder while recording;
    Overbridge's main in Overbridge mode; the USB OUT pair in USB audio mode. A track's own
    Overbridge channel never lights CLIP.
  - DSP and CLIP stay unlit while the unit starts (at boot they said !CLIP and !DSP).
  - MACHINE SEL without the divider lines: 24 machines on two screens.

**Known issues**

  - Not heard or seen on the unit: DRUM's sound and levels, the meters with real audio, the DAC fix,
    CLIP on a real clip.

## v0.62.5-plainpush (21 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.4 (before v0.62.6: no DRUM, no UP/DOWN pages)
- **File:** DN2wishes_v0.62.5-plainpush_3e5f8bd2_TEST.syx
- **SHA-256:** 3e5f8bd213707c6a895fa822a0f8760e03cfb33d4539cf0996978d7dd2c08608
- **Hardware:** Not recorded.

**Changes**

  - A plain push on a knob opens the routes popup on every machine's SYN pages, including FM TONE
    and all of ours (they found no parameter before).
  - The pushed knob may wobble: under 4 counts of its own turn while held are ignored; from 4 counts
    it is stock's push + turn.

**Known issues**

  - A project with DRUM tracks will not play them on this file.
  - Not verified on the unit.

## v0.62.5-drum (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.5
- **File:** DN2wishes_v0.62.5-drum_821fff7e_TEST.syx
- **SHA-256:** 821fff7eb33c3e01ee32a955a8c0c9bbf8307e43730e2b6f97dca3adab2106d7
- **Hardware:** Not recorded.

**Changes**

  - DRUM stage 3: TOM added (TUNE, DCAY, SWEP, TONE, SNAP, NOIS, DRIV; SWTM, MODE, SHAP, RNGE LOW /
    MID / HI, VEL). KICK: SWHD (sweep hold), SIGH follows the hit's level. SNAR: WCHR (909 band ..
    808 high-pass wires). Hats: TOP, DRFT, the 808's VCA, long OPEN hats wash from DCAY 80.
  - Picking Drum opens the track's AMP fully (also MACHINEDRUM, SOPHIE and PLAITS on BD/SD/HH).

**Known issues**

  - Sound, levels and CPU figures not checked on the unit.
  - DSP upload room: 2,457 bytes left.

## v0.62.5-updown (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.5
- **File:** DN2wishes_v0.62.5-updown_a2cd582b_TEST.syx
- **SHA-256:** a2cd582b6ba3a69804855141e8a6a22444cbbfd8006f4f9766ade3321c80d0b8
- **Hardware:** Not recorded.

**Changes**

  - UP and DOWN step pages on our AMP and FX pages as on stock's own pages: AMP ENV1/AMP <-> ENV2,
    FX 1/3 -> 2/3 -> 3/3. On a page 2 they step only among the page 2s.
  - Fix: the inserts' FUNC tap (page 2) is cancelled only by a key, push or turn.

**Known issues**

  - KEYBOARD and REC still close ENV2's page and the INSERT pages.

## v0.62.5-mixbang (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.5-mixmeter
- **File:** DN2wishes_v0.62.5-mixbang_7767a145_TEST.syx
- **SHA-256:** 7767a1458970151dada31a8985dd69bb750762a4b07586b60eedeba65be83ab8
- **Hardware:** Not recorded.

**Changes**

  - OUT meter in Overbridge mode: with Overbridge connected stock keeps the internal sound off the
    analog main, so the analog peaks were truly 0; OUT now shows Overbridge's main.
  - The clip latch is a ! in each track's left tick column on the mixer pages.

**Known issues**

  - OUT moving with Overbridge connected is not verified on the unit.

## v0.62.5-mixmeter (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.5
- **File:** DN2wishes_v0.62.5-mixmeter_b07394da_TEST.syx
- **SHA-256:** b07394da3d376a2af6f79c4ff38bc9bfadb9fd5e44eaf55bd6dc7b90d471982b
- **Hardware:** Not recorded.

**Changes**

  - Mixer meters (FUNC + MOD): each track's right tick column on Internal Mixer 2/5 and 3/5 is its
    meter (3 dB a row, a 3 s peak tick); meters beside DEL, REV, CHR and OUT on FX Mixer 4/5; IN LR
    on External Mixer 5/5.
  - CLIP in the title bar, lit 3 s after any real clip of an output in use.
  - The analog outputs' overs: stock turned every main-mix sample at or over full scale into about 0
    at the DAC (crackle, not clipping). Now a clean clip. Only those samples change.

**Known issues**

  - Not heard or seen with real audio (the emulator has none).

## v0.62.5 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.4
- **File:** DN2wishes_v0.62.5_dabd3360_TEST.syx
- **SHA-256:** dabd3360e90a3ca4d9a6a7fdc533503afa2129afecf8d663e25235099a160d5a
- **Hardware:** Not recorded.

**Changes**

  - Knob notches: every value with a centre (PAN, BAL, filter ENV, EQ GAIN, LFO SPD/FADE/DEP, TUNE,
    ...) has a virtual notch at its centre: a slow turn stops there, three more small moves go past
    it, a fast turn goes straight through. p-locks too. CC, NRPN, Overbridge, loads and the
    sequencer are never notched.
  - Our popups turn finer when slow and coarser when fast; a depth can always be turned back to
    exactly 0.
  - VOICE held a second: the voice overview. AUTO off on distortions, FUNC + long push resets an
    insert knob.
  - DRONE HOLD: a held voice is never stolen.
  - The screen shows the version as 0.62.5.

## v0.62.4-drum (20 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.4
- **File:** DN2wishes_v0.62.4-drum_58819132_TEST.syx
- **SHA-256:** 58819132676c81343d5e6e291fc69393c783a24863ef258fbe6732608c84bc09
- **Hardware:** Not recorded.

**Changes**

  - New machine DRUM (type 56, MACHINE SEL, below JUNO): one synth drum engine with a TYPE per drum
    (page 1 knob H, p-lockable): KICK, SNAR, CLHH, OPHH, TOM. Each has its own pages and start
    values. CLOSED hats choke OPEN hats of the same track.
  - KICK: TUNE, DCAY, SWEP, SWTM, SNAP, CLKT, DRIV; SHAP, HOLD, SIGH, CLKL, NOIS, VEL. SNAR: TUNE,
    DCAY, TONE, MODE, SNAP, NOIS, DRIV; WIRE, GLID, BUZZ, WTON, WATK, SIZZ, VEL. Hats: TUNE, DCAY,
    TONE, NOIS, COLR, SNAP, DRIV; HPF, Q, LOWB, VEL.

**Known issues**

  - TOM is not in this file (it plays KICK).
  - Stock's AMP envelope still shapes DRUM: open it by hand to hear the engine's decays.
  - Levels are not yet set against a real 808 / 909 kit.

## v0.62.4-dronehold (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.4
- **File:** DN2wishes_v0.62.4-dronehold_b8a264d2_TEST.syx
- **SHA-256:** b8a264d2512fe398780d6cb93a075e671199da7ef88e6ac8c0852b788a3100e5
- **Hardware:** Not recorded.

**Changes**

  - DRONE HOLD: a held DRONE note's voice is never taken by notes on other tracks (a kick used to
    kill the held drone), nor by the VOICE BUDGET's steals. If every voice another track could use
    is held, that note plays no voice.

**Known issues**

  - Not verified on the unit: the drone surviving a kick.
  - The DSP frame guard can still drop a drone voice when a frame has no room.

## v0.62.4 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.2
- **File:** DN2wishes_v0.62.4_e11da0a9_TEST.syx
- **SHA-256:** e11da0a97d5bfbda7ef42bd8af5c33d00ad24fc62f6ba13ccb337bd1487dc87f
- **Hardware:** Not recorded.

**Changes**

  - Everything of v0.62.3 (plain push, DEST jumps, big meter), the magenta VOICE key, and the RAM
    check fix.

**Known issues**

  - The parachord test (a JUNO level check) fails the same way on the main build (not from this
    build).

## v0.62.3 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.2
- **File:** DN2wishes_v0.62.3_9712cb0f_TEST.syx
- **SHA-256:** 9712cb0fe7344ea9df5e8c5107c84b8417e3eafb98db14af9f12e3d338673fc2
- **Hardware:** Not recorded.

**Changes**

  - A plain push of a sound knob (no FUNC), let go, opens the routes popup at the release, if
    nothing else happened while it was held. Stock's push gestures (value peek, push + NO reset,
    push + turn) are untouched. FUNC + push is stock's again everywhere.
  - DEST popup: FUNC + DOWN / UP jump by sections.
  - Big system meter (FUNC tapped, then pressed again and held).

## v0.62.2-voiceovw (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.2
- **File:** DN2wishes_v0.62.2-voiceovw_2c1c10ab_TEST.syx
- **SHA-256:** 2c1c10abfda79e3b6fb253af85a6b73b34f6db5c4eabbe72e67bf651e680b8e1
- **Hardware:** Not recorded.

**Changes**

  - Hold VOICE for a second: a full screen of the 16 tracks, three rows each: the machine, the voice
    mode (PAR = PARA ON, UNI = UNISON, MON = one fixed voice, PLY) and VOICES. A short press is
    stock's VOICE menu.

## v0.62.2-voiceled (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.2
- **File:** DN2wishes_v0.62.2-voiceled_c1eb3fbb_TEST.syx
- **SHA-256:** c1eb3fbbcf9ad03a7893f006f53bce6803c4591ef81484cca6efd5cdf7827cc4
- **Hardware:** Not recorded.

**Changes**

  - On a track whose PARA is ON, the VOICE key lights magenta (stock: teal with UNISON, grey
    otherwise; white with the VOICE menu open).

**Known issues**

  - Not checked on the unit: how the magenta looks.

## v0.62.2-ramcheck (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.2
- **File:** DN2wishes_v0.62.2-ramcheck_351d166a_TEST.syx
- **SHA-256:** 351d166ab22375ceb619a16e950ddc87c2437c68912486b9c4a81d449521e81b
- **Hardware:** Not recorded.

**Changes**

  - The power-on RAM check really runs now. The single check message was sent before the DSP
    listened, was lost, and every power-on said RAM check FAILED with only the first 128 MB loaded.
    Now the ColdFire sends it again every 0.1 s until the DSP answers.
  - Verdicts: passed (all 400 MB load), failed, or not answered; failed and not answered both keep
    the first 128 MB.

## v0.62.2-autooff (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.2 (main without v0.62.3 and v0.62.4)
- **File:** DN2wishes_v0.62.2-autooff_df227d9c_TEST.syx
- **SHA-256:** df227d9c86739b169bb099235313822f98b9200cb1696439ca4063a114cfc0a1
- **Hardware:** Not recorded.

**Changes**

  - AUTO is off whenever a distortion (DIST, FOLD, HARM, FUZZ, TAPE) is picked in an insert's M.SEL.
    Before, a slot remembered each type's AUTO. A saved project keeps its own AUTO.
  - On an INSERT page, FUNC + a knob B..G held 0.6 s resets that knob to its default (M.SEL and MIX
    are left alone). A quick FUNC + push no longer switches FUZZ's or TAPE's page.

## v0.62.2 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.62.1
- **File:** DN2wishes_v0.62.2_3d36aa1b_TEST.syx
- **SHA-256:** 3d36aa1b61569577844e8212fe8bbe630edaffd5468f9e494a70aa17ab5875e9
- **Hardware:** Not recorded.

**Changes**

  - v0.62.1 plus the DEP attenuverter of v0.60.5.

**Known issues**

  - Slides fail by 2 pixels in the emulator test since v0.60.1 (not a sound problem).
  - On the unit the power-on RAM check said FAILED every time (fixed in v0.62.2-ramcheck).

## v0.62.1 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.4, moved onto upstream v0.61 and v0.62
- **File:** DN2wishes_v0.62.1_13c04d98_TEST.syx
- **SHA-256:** 13c04d98d585797a5bf45aca7437bce84e73ae255bb512cdc4c6a14b17aed9fe
- **Hardware:** Not recorded.

**Changes**

  - From upstream v0.61: MICROTUNING. KB SETUP's H is TUNE; one tuning per project (12-TET, JUST
    MAJOR, JUST MINOR, PYTHAGOREAN, MEANTONE 1/4, WERCKMEISTER3, KIRNBERGER3, VALLOTTI, ARABIC RAST,
    POOLE ROD12, POOLE12 MIN, and USER 1..8), switched on per track. TUNING page (push H) and EDIT
    page (YES on a USER tuning). Saved with the project. Off unless chosen.
  - From upstream v0.62: the slice editor. Edits play at once, playing a slice selects it, zoom to
    128 frames, FUNC + E / FUNC + H snap to zero crossings; CREATE SLICE GRID FUNC + E jumps
    2/4/8/16/32/64.
  - The tunings' record sits in other +Drive sectors than upstream's, because upstream's are where
    our inserts are saved.
  - Cost: no tuning chosen about 0.03 % of the CPU; all 16 tracks tuned about 1.5 %.

**Known issues**

  - PARA chords take the first note's tuning offset for every note.
  - The DEP attenuverter (v0.60.5) is not in this file.
  - Upstream's own: the same note again on the same voice does not re-select its slice.

## v0.60.6-meterbig (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.4
- **File:** DN2wishes_v0.60.6-meterbig_09e11dfe_TEST.syx
- **SHA-256:** 09e11dfe57fe3b7624adfd90c69d56ca57ab128527e4eb5adf135cbecaa8dacf
- **Hardware:** Not recorded.

**Changes**

  - The system meter is bigger and appears only on a click and a half: tap FUNC, then within 0.35 s
    press FUNC again and hold it. A black box under the title bar shows D (DSP), C (ColdFire) and M
    (memory) with a large figure and a 90 px bar (a tick marks the peak of the last 3 s).
  - A plain FUNC hold now shows nothing (the old corner meter is gone). With the meter up, any other
    key, push or turn closes it and works as FUNC + that input.

**Known issues**

  - The DEP attenuverter (v0.60.5) is not in this file.

## v0.60.5 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.4
- **File:** DN2wishes_v0.60.5_f7cb1d4a_TEST.syx
- **SHA-256:** f7cb1d4a19032a92b07bbd167e9e3e30563dd19032acd28f5633f0c487a620c0
- **Hardware:** Not recorded.

**Changes**

  - LFO DEP is each LFO's attenuverter: every route of that LFO is heard at its own depth x DEP. DEP
    -64..+63 = -100..+100 % (negative inverts); +63 and above is exactly 100 %. FUNC + long push on
    DEP resets it to 100 %.
  - Old projects: an LFO's old DEP moves into its first route's depth when the sound loads, so a
    project whose DEP was not locked or modulated sounds exactly as before.
  - ENV2's page: G = DEST (pushing it opens the DEST popup for ENV2's routes, 4 at most), H = DEP
    (ENV2's attenuverter, 100 % by default, p-lockable).
  - Costs about 0.84 % of the CPU every frame.

**Known issues**

  - Where DEP was locked or modulated in an old project, that now scales all of the LFO's routes.

## v0.60.4 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.3
- **File:** DN2wishes_v0.60.4_3c0ef6a8_TEST.syx
- **SHA-256:** 3c0ef6a824fe4a08ab0e086b9ee9f845866f74c9e522dc380e4ccd3a28985b34
- **Hardware:** On the unit when v0.60.5 was made.

**Changes**

  - The !CPU label: every blink is drawn alone, with no full page redraw (about 1.7 -> 0.1 % of the
    CPU while it is lit).
  - Everything else as v0.60.3.

## v0.60.3 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.2-lfohalf
- **File:** DN2wishes_v0.60.3_91c8a9d3_TEST.syx
- **SHA-256:** 91c8a9d390d4ecb2c9b603a210b00dde8e9a7ddc99d212eb38ad5506c6293159
- **Hardware:** Not recorded.

**Changes**

  - Half-rate LFOs on by default, LFO4 off (the User's decision, 19 Nov).
  - PARA: a voice on ANALOG 2 or JUNO with no chord playing costs far less every frame (about 2.8 %
    of the CPU, estimate).
  - The !CPU label: while it blinks, half the full-screen redraws.
  - Routes popup: FUNC + DOWN / UP jump by sections.
  - Oscilloscope: hold [TRIG] for 1 s (stock's trig values show first); it stays until another page
    key, TRK, NO or a [TRIG] tap. [AMP] steps ENV1/AMP -> ENV2 -> ENV1/AMP (2 pages); the scope is
    no longer an AMP page.

**Known issues**

  - The release steps were still running when this file was made.

## v0.60.2-lfohalf (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.1
- **File:** DN2wishes_v0.60.2-lfohalf_febf3b68_TEST.syx
- **SHA-256:** febf3b6809c4548cfbccceb64631c9db9a27c722231727f3688f8bc454b92768
- **Hardware:** On the unit when v0.60.3 was made.

**Changes**

  - Everything in v0.60.2, and half-rate LFOs: LFO1-3 of each voice are computed every other frame
    (1.3 ms instead of 0.67 ms), half the voices each frame. Envelopes, the matrix and the smoother
    stay every frame.
  - About 10.5 % of the CPU at rest (emulator counts), about 1.4 % more than v0.60.2.

**Known issues**

  - Any roughness or stepping in fast LFOs was still to be judged by ear.

## v0.60.2 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.1
- **File:** DN2wishes_v0.60.2_0a5c88e0_TEST.syx
- **SHA-256:** 0a5c88e047e3cd3c564e97ded46443914218f095b8abdfe7658b44db0d8e9b00
- **Hardware:** Not recorded.

**Changes**

  - LFO4 is off (a project with LFO4 routes still loads; those routes do nothing and LFO4's DEST
    shows ERR, the saved data keeps them).
  - The LFOs and MOD SETUP passes are faster with the same output. About 9 % of the CPU at rest, the
    worst frame (16 note-ons) about 12 % fewer instructions (emulator counts).

**Known issues**

  - The CPU saving was not yet measured on the unit.
  - This file and v0.60.2-lfohalf are twins for comparing by ear.

## v0.60.1-routesjump (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.60.1
- **File:** DN2wishes_v0.60.1-routesjump_514ae10d_TEST.syx
- **SHA-256:** 514ae10d111b6d46f60f3c8fc3e13158d92909739c05321767975f373c500a0d
- **Hardware:** Not recorded.

**Changes**

  - Routes popup: FUNC + DOWN jumps the lit row to the first row of the next section (LFO rows, ENV
    rows, MOD SETUP rows), FUNC + UP to the first row of its own or the previous section. Stops at
    the ends; held, it keeps jumping.

## v0.60.1 (19 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.59.3, moved onto upstream v0.60 (FIXES)
- **File:** DN2wishes_v0.60.1_388264b8_TEST.syx
- **SHA-256:** 388264b8f15bf5269cbeea6a016d1aac24b8746b0d171145d0d3d5e930e57753
- **Hardware:** Not recorded.

**Changes**

  - From upstream v0.60: FM+ STAT and PAR show their frequencies (1FRQ, 2FRQ, 3FRQ) as ratios, FM+
    DYN as x.x and x.xx, as the Monomachine does. GRID's ALLOCATE SLICE: NO now leaves the menu and
    keeps the locks it made. The version on screen is 0.60.
  - ENV2's knobs ATK, HOLD, DEC, SUS, REL can be modulated: FUNC + push opens the routes popup on
    them. ENV2 cannot move its own knobs (its row says NOT ITSELF).
  - The envelope clone's HOLD (AHD mode) holds as long as stock's AMP envelope for every knob 1..126
    (HOLD 64 about 1.8 s); before, any HOLD under 127 held until the note-off.
  - The matrix's work each frame is cheaper (same results).

**Known issues**

  - The other steps were still running when this file was made.

## v0.59.3 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.59.2
- **File:** DN2wishes_v0.59.3_8359bfe9_TEST.syx
- **SHA-256:** 8359bfe995b425ecc94768dcc1336c3a503612613337ae3eaa60d25e6023f75f
- **Hardware:** Not recorded.

**Changes**

  - PARA: a chord's extra notes no longer use up the DSP's shared pool. Before, every chord kept its
    extra notes' slots after it ended, so after about 5 chords chords played only their first note.
    The slots now come back when the chord's voice has gone silent (24 chords in a row, every note
    sounds).

**Known issues**

  - The other steps were still running when this file was made.

## v0.59.2 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.59.1
- **File:** DN2wishes_v0.59.2_fccd9cd3_TEST.syx
- **SHA-256:** fccd9cd33a618694d63badbf592ecefd7893f7ab7ef34d80fe05274c610ea854
- **Hardware:** Not recorded.

**Changes**

  - PARA: chords end when their keys are up (they used to stay live and cost 5-10 % of the CPU);
    lifting one key releases that note; every held note of a chord is kept.
  - Overbridge streaming: its audio copies done straight, about 3 % of the CPU less while streaming.
  - LFO DEST: every way of opening DEST on an LFO page opens our popup. A trig held + D no longer
    sets a DEST p-lock (it edits the routes); existing DEST p-locks still play.
  - Oscilloscope: AUTO is the default gain; gain and time span are remembered after power-off.
  - Moving lines no longer freeze after a restart; ENV1's copy follows LFO routes into the AMP
    envelope.

**Known issues**

  - After about 5 chords the PARA pool could run empty (fixed in v0.59.3).
  - The feature steps were still running when this file was made.

## v0.59.1 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.12, moved onto upstream v0.59 (FMPLUS)
- **File:** DN2wishes_v0.59.1_f724e786_TEST.syx
- **SHA-256:** f724e786ea4ba86d4062c92a4f4a8303a819ebe6718f85cb8600062d199052ad
- **Hardware:** Not recorded.

**Changes**

  - From upstream v0.59: FM+ STAT, FM+ PAR and FM+ DYN (MACHINE SEL, after the Monomachine
    machines); MON on the RECORDER (knob C: hear the input while armed and recording).
  - Our machines have new numbers: JUNO 50, ANALOG 2 51, DRONE 52, SOPHIE 53, TB-303 54, PLAITS 55
    (FM+ uses 18-20).
  - Routes popup and LFO DEST popup: holding NO deletes the route (a tap still mutes). FUNC + long
    push resets the parameter again; push-and-turn held no longer closes the popup.
  - While turning knobs the page is redrawn at most about 25 times a second; the screen no longer
    keeps catching up after you stop (was 0.4-0.9 s). List popups drawn faster.
  - Less CPU: stock's DSP link, send-buffer clear, USB audio out and a reply copy do the same work
    with fewer instructions. About 7.6 % of the CPU less at rest, about 10 % while a computer
    streams USB audio (estimate).

**Known issues**

  - Projects saved with older builds: PLAITS, TB-303 and SOPHIE tracks (old numbers 18-20) now load
    as FM+; DRONE, ANALOG 2 and JUNO tracks (old 21-23) load silent. Re-pick the machine on those
    tracks.
  - During a fast knob turn stock pages update about 9-12 times a second instead of 16-22.
  - ENV2: modulation and its moving line sometimes work, sometimes not.
  - FM+ is checked against its model, not against upstream's 240 recorded cases.

## v0.57.12 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.11
- **File:** DN2wishes_v0.57.12_95dfbda0_TEST.syx
- **SHA-256:** 95dfbda000f448cd9482f515db558be01d3e1b2ae11cb39b840cf8b36b5d3f72
- **Hardware:** Not recorded.

**Changes**

  - ColdFire CPU cuts, every one identical in sound and parameter values: the DSP link receive loop
    rewritten, the audio interrupt's memory copies done as straight copies, slides and stock's
    smoother cheaper, PARA's note hooks written out.
  - Audio interrupt at idle 52,402 -> 48,339 instructions a frame (-7.8 %); the frame where 16
    tracks start a note -18 %. About 3-5 % of the CPU at rest (estimate).

**Known issues**

  - The saving is the emulator's count, not measured on the unit.

## v0.57.11 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.10
- **File:** DN2wishes_v0.57.11_5bdc1318_TEST.syx
- **SHA-256:** 5bdc1318212424558aa64df333de190fd8bb350ade90a2f8b55043c080e36579
- **Hardware:** Not recorded.

**Changes**

  - New LFO DEST popup (push D on an LFO page): this LFO's routes on top with depth and moving bar,
    then the destination list, pool count top right. D turns the lit route's depth (0 removes it),
    YES unmutes or adds, NO mutes, NO held deletes, FUNC + NO deletes all of this LFO's routes.
  - The list is built once at the open (stock rebuilt it 16 times): the open is about 37 % cheaper.
  - Each LFO's first route is stock's DEST and DEP, so stock firmware still plays it; the other
    routes are in our record. Unmodified projects sound exactly as before.

## v0.57.10 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.9
- **File:** DN2wishes_v0.57.10_f4faca86_TEST.syx
- **SHA-256:** f4faca86b58e4d22b998f1c92a86b09d63092f8152f7fb4db86c00ab85452b83
- **Hardware:** Not recorded.

**Changes**

  - Routes popup (FUNC + push on a knob) much cheaper: the moving bars are drawn alone, 15 a second
    (UI cost with the popup up 1.25 M instructions a second, was 3.31 M).
  - Routes popup: YES on an empty row adds a route at +32; FULL shows when all 16 routes are used.
  - Scope: the AUTO label says AUTO whatever gain it picked.
  - FX and AMP keys open page 1 on the press from another page, as stock (140 ms, was 240 ms).

**Known issues**

  - The LFO DEST list (push D on an LFO page) is still stock's and still lights !CPU while it opens.

## v0.57.9 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.8
- **File:** DN2wishes_v0.57.9_71e2169e_TEST.syx
- **SHA-256:** 71e2169e6eb43e59d8a0f37f2c2427bea8d31bf6a3e7018dfef71410f698fc94
- **Hardware:** Not recorded.

**Changes**

  - LFO4's DEST list opens filtered to LFO4's destinations with the highlight on DEST's value; the
    header says MOD4.
  - Modulation matrix about 29 % faster (identical results). Saved routes survive a layout change.
  - Overviews on a long hold of SYN, FLTR, LFO and AMP.

**Known issues**

  - The routes popup and the LFO DEST popup still light !CPU.
  - The AMP and FX page switch is slower than other pages.

## v0.57.8 (18 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.7
- **File:** DN2wishes_v0.57.8_0ecf4027_TEST.syx
- **SHA-256:** 0ecf40277d689d864bc876c8427ad67bb4eeda6c4537ed2ba311029ce42b1b32
- **Hardware:** Not recorded.

**Changes**

  - Oscilloscope: encoder G steps x1/8, x1/4, x1/2, x1 to x16 and AUTO. AUTO picks the largest gain
    that keeps the signal off the top and bottom rows, zooms out at once and back in only after 8
    frames that fit.

**Known issues**

  - LFO4's DEST list: wrong highlight when it opens and no MOD4 header.
  - A push-turn of 2 detents on a DEST also turns its value (stock does the same on LFO1).

## v0.57.7 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.6
- **File:** DN2wishes_v0.57.7_49df7194_TEST.syx
- **SHA-256:** 49df71947794f5c436be592e363de611f754a88bfbde8ad14dd204a0c5d8aef2
- **Hardware:** Not recorded.

**Changes**

  - Less CPU: stock's LFO evaluator runs as one inlined routine, with identical results (modulation
    about 2,700 instructions a frame less; audio interrupt about 2,300 less).
  - Oscilloscope at 15 frames a second (was 25), drawn alone, and skipped while the panel link is
    backed up, so the UI no longer waits behind it.
  - Moving-control lines are updated alone, without a full page redraw, where possible.

**Known issues**

  - The CPU figures are emulator counts, not measured on the unit.
  - LFO4's DEST list: wrong highlight when it opens, no MOD4 header, wrong-DEST risk.

## v0.57.6 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.5
- **File:** DN2wishes_v0.57.6_1a2ebd30_TEST.syx
- **SHA-256:** 1a2ebd3013e5f11003d2ada369be321171ea4441a6d19a10fd42f0cef8b1b27d
- **Hardware:** Not recorded.

**Changes**

  - LFO4's state moved out of the memory that stock 1.12's +Drive file work overwrites. Every LFO4
    build from v0.56.2 to v0.57.5 had its LFO state overwritten when a project was created,
    initialised or loaded (measured: 756,480 writes).
  - The release check now compares every mod's memory against what stock 1.12 writes.

**Known issues**

  - LFO4's DEST list: wrong highlight when it opens, no MOD4 header, wrong-DEST risk.
  - Loading and saving a project with an LFO4 destination set was not driven in the emulator.

## v0.57.5 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.4
- **File:** DN2wishes_v0.57.5_85ddd8e2_TEST.syx
- **SHA-256:** 85ddd8e257fe1dd71a082276680cb13ccef68e981bc2acad225f035555927356
- **Hardware:** Not recorded.

**Changes**

  - Matrix routes popup: routes sorted, mute YES/NO, a long NO deletes, FUNC + NO deletes all, a
    route turned to depth 0 is freed at once.
  - FX and AMP count a press as held from the key's first repeat, as stock's MOD does: a half-second
    hold no longer steps the page on release.

**Known issues**

  - LFO4's DEST list: wrong highlight when it opens, no MOD4 header, wrong-DEST risk.

## v0.57.4 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.3
- **File:** DN2wishes_v0.57.4_9d152ff2_TEST.syx
- **SHA-256:** 9d152ff2710fb216327fe7480bd2d6b39fa2601135a88706ecd0441df0440d22
- **Hardware:** Not recorded.

**Changes**

  - PARA plays the whole chord: the chord's pitches ride in the voice's own frame words, so every
    note sounds on ANALOG 2 and JUNO (before, only the lowest one did).

**Known issues**

  - LFO4's DEST list: wrong highlight when it opens, no MOD4 header, wrong-DEST risk.

## v0.57.3 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.2
- **File:** DN2wishes_v0.57.3_e8ef7481_TEST.syx
- **SHA-256:** e8ef74810f3a519d8c80ff57dfc1febb8690381f0d190c8ee8521e746ca53f5a
- **Hardware:** Not recorded.

**Changes**

  - The ColdFire does the same work every frame, faster: the modulation matrix (all routes every
    frame) and LFO4 always runs and costs the same whether used or not.
  - Stock's parameter smoother and MOD SETUP pass recoded, proven identical to stock.
  - Idle audio interrupt about 54,700 instructions a frame at every use (v0.57.1: 53,103 idle, but
    it grew with use).

**Known issues**

  - PARA ON plays only the lowest note (fixed in v0.57.4).
  - LFO4's DEST list still has the wrong highlight, no MOD4 header, and the wrong-DEST risk.

## v0.57.2 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.1
- **File:** DN2_v0.57.2_3af2e4a2_TEST.syx
- **SHA-256:** 3af2e4a2b727f979a34130b74f7a564654ce6d5e1d437e3accb6cad491d53b39
- **Hardware:** Not recorded.

**Changes**

  - FX on its release, and the inserts overview (from v0.57.1-fxhold).
  - New project and INIT NEW no longer show the !CPU box (stock's file worker counts as idle in the
    meter).
  - Upstream pull request #2's fix keeping OS 1.11 builds working beside 1.12.

**Known issues**

  - PARA ON plays only the lowest note (fixed in v0.57.4).
  - LFO4's DEST list: the highlight is on the wrong row when it opens, the header lacks MOD4, and a
    quick push-turn then YES can store a wrong DEST.
  - Not run on this file: the full release check.

## v0.57.1-fxhold (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.57.1
- **File:** DN2_v0.57.1-fxhold_9d8c8f61_TEST.syx
- **SHA-256:** 9d8c8f61e919cbf0c834ec91d11477691d311e5a4998da79d9a58d27e6594204
- **Hardware:** Not recorded.

**Changes**

  - FX and AMP change page when the key is let go, and only if it was let go within a second; a long
    hold never changes the page.
  - While FX or AMP is held, the page shows its values instead of the names, as stock does.
  - FX held for a second: the inserts overview, with every track's two insert slots on one screen
    (title bar INSERTS n/32 and DSP nn %). White box = runs on the DSP, plain name = MIX 0, blinking
    FUL = FDN8 or XDLY with no free instance, dot = OFF.

**Known issues**

  - Not run on this file: the full release check.

## v0.57.1 (17 Nov 2026)

- **Status:** TEST build. Not released: the checks that guard against bricking the unit passed on this file; the full release check was not run.
- **Based on:** v0.56.2b
- **File:** DN2_v0.57.1_a8fbf921_TEST.syx
- **SHA-256:** a8fbf9211c07245cc8507792dd847466e3b75d853098471f0ba8d2361755f0cc
- **Hardware:** Not recorded.

**Changes**

  - From upstream v0.57 (FLEXMUTE): FLEX MUTE SRC mutes its source only while the FLEX track plays
    its take (0.2 s hold after the note), so no more tracks stuck muted.
  - REC 1 and REC 2 are gone from the sample list; F is the bank letter of a FLEX buffer on SAMP.
  - Upstream pull requests #2 (OS 1.12 support), #3 (PERC and Monomachine speed-ups) and #4 (sample
    machines' tables, PERC room) rebased on v0.57.
  - Everything from the unreleased v0.56.3 test: inserts start at MIX 0 and an insert at MIX 0 is
    sent as OFF; CHOR feedback up to 0.97; FDN8 SIZE curve changed; PARA works as one voice (joined
    notes take no slot); the P-I delay lines moved to faster memory (same sound).

**Known issues**

  - The full release check was still open on the FLEX mute test and two other steps.
  - Not run on this file: the other feature steps and the full release check.

## v0.56.2b (16 Nov 2026)

- **Status:** Cleared by the full release check. Not published.
- **Based on:** v0.56.1
- **File:** DN2_v0.56.2b_6ebfb8fb_CLEARED.syx
- **SHA-256:** 6ebfb8fb663384d3d78690e7ccc6ffc88c1d909f03dce95d6f01432ea4108f69
- **Hardware:** Not recorded.

**Changes**

  - LFO4 is on by default.
  - Carries everything of v0.56.1.

**Known issues**

  - Passed the full release check (all steps) on 17 Nov 2026 at 00:58; not yet published.

## v0.56.1 (16 Nov 2026)

- **Status:** Not released. Not cleared by the full test suite (listed below). Flashed by the User at his own risk.
- **Based on:** v0.55, moved onto upstream v0.56 (DDRW)
- **File:** DN2wishes_v0.56.1.syx
- **SHA-256:** starts bc9018e3 (the file is not kept)
- **Hardware:** Installed on the unit 16 Nov 2026.

**Changes**

  - From upstream v0.56 (DDRW): TIME glides between waves (up to about 2 s); BR1 and BR2 are heard
    across the whole knob.
  - Paraphonic ON plays up to 8 notes (was 4).
  - When the chord is full, a new key plays and the oldest held note stops.
  - FLEX: a take recorded from a very loud track no longer clips (the take is stored 18 dB lower and
    brought back up on playback; GAIN 0 still plays it at the source's level).

**Known issues**

  - Not cleared: upstream's FLEX play test (a ONESHOT track playing FLEX buffer B1) fails in the
    emulator.
  - STRETCH plays 1.92 dB under ONESHOT (not found why).

## v0.54.2 (16 Nov 2026)

- **Status:** Not released: testing stopped (moved to v0.56); 78 of 79 steps passed when run one at a time (LFO4 does not apply), the complete run was stopped before its verdict. Do not install.
- **Based on:** v0.54.1
- **File:** DN2wishes_v0.54.2.syx
- **SHA-256:** e357af71f8f09d78b3a417f54645d0522d6a760fb34c4a86b3943250ba48eb64
- **Hardware:** Not yet tested on hardware.

**Changes**

  - FLEX: a take recorded from a track at GAIN 0 plays at its source's level (it was about
    18 dB quieter on the unit).
  - Paraphonic: VOICE menu knob B is PARA OFF / ON (ON plays a chord of up to 4 notes); the
    chord's extra notes skip the sample-rate conversion, so a chord uses less DSP time.
  - The DSP load check uses newly measured costs (every engine slightly higher).

**Known issues**

  - FLEX: a take recorded from a very loud track clips (GAIN 0 with VOL, LEVEL and SUS at 127:
    1.8 % of ONESHOT frames, 7.7 % of WaveTone frames). Fixed in the next build.
  - Tests: the xdly and flexlevel tests now pass. 78 of 79 steps passed when run alone (one did not
    apply); the complete run that clears a build was stopped before its verdict.

## v0.54.1 (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.13, moved onto upstream v0.54 (NAME)
- **File:** DN2wishes_v0.54.1.syx
- **SHA-256:** aac18059d063cf069ea25a80b763ac6302b57127a8a732fb0c315fc474688aa5
- **Hardware:** Not yet tested on hardware.

**Changes**

  - From upstream v0.54: FILE NAME (after TRIM), RENAME and CREATE FOLDER open the Digitone's own
    NAME screen (35 characters, random name, copy and paste). The recorder's own name page is used
    only if that screen cannot open.
  - Paraphonic chords: the chord's extra notes no longer run their own insert effects. The first
    note's inserts process the whole chord, as before.
  - The DSP load check uses newly measured costs (each insert effect slightly higher).

**Known issues**

  - Test failures: xdly and flexlevel, the same two as in v0.53.13, with the same results
    (fixes in v0.54.2). All other tests pass, including upstream's new NAME screen test
    and the recorder test, both on OS 1.12.

## v0.53.13 (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.12
- **File:** DN2wishes_v0.53.13.syx
- **SHA-256:** dfc09c4ad6a0769898ad3f6f95d2e7f811ebe8111e130440e561c7f10fceea25
- **Hardware:** Not yet tested on hardware.

**Changes**

  - Paraphonic mode on JUNO: VOICE menu knob B sets PARA to OFF, 2, 3 or 4 notes, as on ANALOG 2.
    A 4-note JUNO chord uses about a third less DSP time than 4 voices.
  - The DSP load check uses newly measured costs (JUNO slightly higher).

**Known issues**

  - Test failures: xdly (its stock delay test is too short to hear the first repeat; fixed in the
    test for v0.54.2), flexlevel (a take's level against its source).
    All other tests pass, including the paraphonic menu test.

## v0.53.12 (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.11
- **File:** DN2wishes_v0.53.12.syx
- **SHA-256:** 7892a8d15b6c365c562e93eadcfaa3986b9282b5208e424930616a62819aa80b
- **Hardware:** Installed on the unit 15 Nov 2026 (evening). Tested on the unit: paraphonic chords on ANALOG 2 (2-4 notes, a 4-note chord uses 18 % less DSP time), 16 held TB-303 voices (DSP peak 83 %, no voice dropped), ghost-delay test: all pass.

**Changes**

  - Paraphonic mode on ANALOG 2: VOICE menu knob B sets PARA to OFF, 2, 3 or 4 notes.
  - The DSP load check uses newly measured costs for every engine and effect.

**Known issues**

  - Test failures: xdly (test emulator), flexlevel (a take's level against its source: the
    emulator measures 4.0 dB under at the track's chain, 4.4 dB under at the amp).
    All other tests pass, including the new paraphonic menu test.

## v0.53.11 (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.10
- **File:** DN2wishes_v0.53.11.syx
- **SHA-256:** d452fbc00615a07c9e9c3386d73b36d1ac90aef84f22d0c9868bb82472e54d73
- **Hardware:** Was installed 15 Nov 2026 (afternoon). FLEX takes from a track have sound again, but play back about 15 dB under their source (being investigated).

**Changes**

  - FLEX takes from a track work again: a take recorded from any track now holds that track's
    sound (it was silent in v0.53.9b and v0.53.10).

**Known issues**

  - Test failures: xdly (test emulator), flexlevel (a take's level against its source).
    All other tests pass, including the new track-buffer test and the slice test.

## v0.53.10 (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.9b
- **File:** DN2wishes_v0.53.10.syx
- **SHA-256:** 64893205968fc503f1a0f19211a1a10e9b78b785b6acc351c0121dfcebdf2596
- **Hardware:** Not yet tested on hardware.

**Changes**

  - VO-6 retriggers like the Monomachine: a new note on a sounding voice starts with a short
    fade from its current level; a voice that has rested starts its next note at once.

**Known issues**

  - Test failures: xdly (test emulator), flexlevel, slice (fixed in the test).
  - Found on hardware in v0.53.9b, not fixed in this build: FLEX takes recorded from a track are
    silent (any track tried); MAIN works.

## v0.53.9b (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.8c
- **File:** DN2wishes_v0.53.9b.syx
- **SHA-256:** a3856bc1c6f1fea7f852f653f2c6f78d24005f960ebf6b7eaee385a16c03c926
- **Hardware:** Was installed 15 Nov 2026 (morning to afternoon). Ghost-delay test passed on hardware (XDLY and FDN8 switched off while ringing, back on: silence).

**Changes**

  - Stock chorus: no leftover sound when switching the chorus from JUNO back to STOCK.

**Known issues**

  - Test failures: thres, slice, sharc:smp, flexlevel, xdly, VO-6 retrigger (2 tests),
    inserts/ping (1 test; the test was out of date, fixed for the next build).
  - Found on hardware: FLEX takes recorded from a track are silent (any track tried); MAIN works.

## v0.53.9 (15 Nov 2026)

- **Status:** Withdrawn. Do not install.
- **Based on:** v0.53.8c
- **File:** autobuild-rebase/out/v0.53-r9/ours-1.12.syx
- **SHA-256:** b60a734ddffa077572c0b7a9a963f2d2ed4587b4a9a01412a0e5bc351fc083a9
- **Hardware:** Not yet tested on hardware.

**Changes**

  - Stock chorus leftover-sound fix (first attempt).

**Known issues**

  - The fix also erased the stock chorus's own settings. Replaced by v0.53.9b.

## v0.53.8c (15 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.53.7
- **File:** DN2wishes_v0.53.8c.syx
- **SHA-256:** 8e37f0b7b9769cfec37b51940beddb6be3a24a6c3b98181908463532736b020a
- **Hardware:** Not yet tested on hardware.

**Changes**

  - Seven new LFO waveforms.
  - LFO4 added, switched off.
  - Inserts and send effects no longer replay old delay or reverb tails when switched back on
    (the stock chorus is fixed in v0.53.9b).
  - CHOR, WIDE and JUNO inserts use less DSP time, with identical sound.

**Known issues**

  - Test failures: recorder, slice, thres, sharc:smp, VO-6 retrigger (2 tests), inserts/ping (1 test).

## v0.53.7 (14 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.52.5
- **File:** DN2wishes_v0.53.7.syx
- **SHA-256:** 5394163b367afa4c806da0ed77fff2e23fb119032e3f873a7c7ea296d86be38e
- **Hardware:** Not yet tested on hardware.

**Changes**

  - Based on upstream v0.53 (PAGES).
  - FLEX: the SYN page knobs now work.
  - Our machines now respond to note velocity (previously every note played at 100).
  - JUNO is 4 dB quieter, level with WaveTone.
  - The !CPU warning no longer lights while the unit loads or receives an OS update.
  - AMP page 1/3 is titled ENV1/AMP.
  - LIVE SELECT applies after 250 ms instead of 1.24 s.
  - PLAITS, Machinedrum and insert effects use less DSP time, with identical sound.

**Known issues**

  - Test failures: recorder, slice, thres, sharc:smp, VO-6 retrigger (2 tests),
    LFO4 (7 tests), inserts/ping (1 test).

## v0.52.5 (14 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.52.4
- **File:** DN2wishes_v0.52.5.syx
- **SHA-256:** 5d11f700cf436bae78fe0fd3acbc1182a77cf22aa4b8a3d14377d29538b3e92f
- **Hardware:** Was installed 14-15 Nov 2026.

**Changes**

  - Voice allocation keeps DSP headroom free for the safety guard.
  - Notes in their release phase are stolen sooner when voices run out.

**Known issues**

  - Test failures: 16 steps and 26 unit tests (same as v0.52.4).
  - Found on hardware: Machinedrum and Monomachine notes ignore velocity (fixed in v0.53.7).
  - Found on hardware: FLEX SYN page knobs have no effect (fixed in v0.53.7).
  - Found on hardware: JUNO 4-note chords clip the main output.
  - Found on hardware: DRONE plays about 7-12 dB below the rest of the pattern.

## v0.52.4 (13 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.48.14b
- **File:** DN2wishes_v0.52.4.syx
- **SHA-256:** f4b4a247c93a413ece64ad8b65c9da6dc485c1124d683b81b226de4906b22af3
- **Hardware:** Not yet tested on hardware.

**Changes**

  - Based on upstream v0.49 to v0.52 (FLEX replaces BOUNCE).
  - JUNO no longer piles up voices on long releases.
  - TB-303 2x oversampling on.

**Known issues**

  - Test failures: 16 steps and 26 unit tests.

## v0.52.3 (13 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.48.14b
- **File:** DN2wishes_v0.52.3.syx
- **SHA-256:** 65e28be70c0ac449c35045cfa761f5fa255333a046672fda9bc16e9953fc7641
- **Hardware:** Never installed.

**Changes**

  - Superseded by v0.52.4.

## v0.48.14b (13 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.48.14
- **File:** DN2wishes_v0.48.14b.syx
- **SHA-256:** a83f09df17358600b659e384f099f043d49a40c517a34a18df329199a54f411c
- **Hardware:** Installed 13-14 Nov 2026.

**Changes**

  - v0.48.14 with the stock effect memory move switched off.

**Known issues**

  - Found on hardware: JUNO piles up to 12 voices; every other voice glitches (fixed in v0.52.4).

## v0.48.14 (13 Nov 2026)

- **Status:** Withdrawn. Do not install.
- **Based on:** v0.48.13
- **File:** DN2wishes_v0.48.14.syx
- **SHA-256:** aa5dbd2ff76bc61c25f136df11f3b99f00eab92de2ac463c68ce4b7e36a6f0a9
- **Hardware:** Installed 13 Nov 2026: silent.

**Changes**

  - Stock effect memory move.

**Known issues**

  - No sound at all on hardware.

## v0.48.13 (13 Nov 2026)

- **Status:** Withdrawn. Do not install.
- **Based on:** v0.48.12
- **File:** DN2wishes_v0.48.13.syx
- **SHA-256:** bc14136189be297c62673c31cff76dcd9bcd2c59327cce9ad02e4b451063d06b
- **Hardware:** Never installed.

**Changes**

  - Contains the same stock effect memory move as v0.48.14.

**Known issues**

  - Same fault as v0.48.14.

## v0.48.12 (12 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.48.11f
- **File:** DN2wishes_v0.48.12.syx
- **SHA-256:** 78f8580d57af36b54cfd9d9ed3cf260173bd61082cf3645b17bba29f26851ca4
- **Hardware:** Never installed.

**Changes**

  - Superseded by v0.48.14b.

## v0.48.11f (12 Nov 2026)

- **Status:** Not released. The automated test suite reports failures (listed below). Do not install.
- **Based on:** v0.48
- **File:** DN2wishes_v0.48.11f.syx
- **SHA-256:** bfbee9b8bf698f9d407719484f889c14cf9d55cb53643a125ef921d2e08c14dd
- **Hardware:** Installed 12-13 Nov 2026.

**Changes**

  - Superseded by v0.48.14b.
