# DN2 WISHES — CHANGELOG — Digitone II (all builds are based on OS 1.12)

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
  AMP fix, Multitone stage 1's read-only question (releases/v1.0.md).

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
- **ONEVOICE:** a track switched to PERC, SLICE or a Monomachine machine starts on VOICES 1 (VOICE SETUP's own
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
