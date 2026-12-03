# Preset to track: "Load in current track" from the Multitone manager (design, stage 1, 2026-11-30)

The User's request: in the manager's Presets tab, a button "Load in current track" puts the selected +Drive preset into the
DN2's active track; Keep or Discard follows. Discard is "just like when we browse presets on the DN2 and press NO". A banner
with YES / NO (Keep / Discard) sits at the top of the manager over every tab while a preview is pending.

Design only: nothing built, flashed, gated; no DN2 used. Facts are marked **[R]** read in the stock 1.12 disassembly
(`scratch/sec112/section_3_MAIN_OS.bin`, ColdFire objdump in the `dn2mk2-bench` image, base 0x40000400), **[M]** measured
(none new here), **[I]** inferred.

## 0. Corrections to the brief

- **68 and 69 are not free.** Live control stage 11 built 68 LOOP and 69 LENGTH (`live-control.md`, "68 LOOP, 69 LENGTH");
  67 is PAGES. Free: **72** and up (70 / 71 are Multitone's). This design uses **72**.
- **Not found: stock's browse preview.** See 1.3. The design below does not depend on it (it restores from its own
  snapshot), but stage 2 must not start before a short trace (stage 1b) settles what stock's NO restores.

## 1. What stock does (OS 1.12)

### 1.1 The library and its loader [R]

- Library singleton: getter `0x4018e0a8` (returns `*0x44648940`); class vtable `0x40208ea4` (`engine-filter.md`).
- Vtable +48 = `0x4012f422` **load preset (index d4 <= 2047; larger: empty result)**. It allocates a 364-byte stored buffer
  and a 1,163-byte live object (`0x16c`, `0x48b`), reads the preset's sector, and calls **`0x400dd34e(live, stored)`**
  (the stored-to-live loader: the Wishes record hook site, `wishes-record.md` "any load"). It returns a shared pointer to the
  new live sound; nothing in this routine touches a track.
- Vtable +64 = `0x4012f530`, the writer side (SAVE). +28 = `0x4012d1cc`, the index's machine byte (`engine-filter.md`).
- Index mapping bank + slot to the library index: `Received PRESET %c:%03d` is bank letter + 3 digits
  (`device-model.md`); library index = `bank * 256 + slot - 1` **[I]** (the 2,048-entry table at `lib + 3628` is in that order;
  stage 1b checks it against one known preset).

### 1.2 PRESET > LOAD: the YES action [R]

The preset view's constructor is `0x400ac62c` (`engine-filter.md`); its key switch is `0x400b009a` (key code minus 7, 42 cases);
YES (physical 12, `0x400b0280`) falls into the action lambda **`0x400b05a4`** (a std::function invoker, view in `a3`):

1. The active track's machine type: `0x4003134e(track, ...)`. **Type 4 (MIDI) or -1: no load**; a popup (string
   `0x4021a18c`) and return. This is stock's refusal; a host command must make the same one.
2. The selected library index: `view+1424` object, vtable +76.
3. The 1,163-byte copy: `0x40134770(dst, src, 0x48b)` (`0x400b0768`), with `dst` = the track's live sound from
   `0x40030e66(0x4003e41a(...), track)` at vtable +40 (`0x400b075e`), `src` = the loaded object. In a Wishes build every
   reference to stock's memcpy goes through `wish_memcpy_stub`, so the record follows with the copy (`wishes-record.md`,
   "a preset into a track ... every caller's memcpy"). `0x40134770` being the memcpy is **[I]** (its callers' shape, a
   `(dst, src, n)` call right after a size push); stage 1b confirms.
4. When `view+18116 >= 0` the lambda takes another branch (`0x40043f5e(...)`, a different target) that this design does not
   use **[I]**.

So the live sound is overwritten by a memcpy of the whole 1,163 bytes **[R]**. The machine-id clamp, the FX / insert state
and the Wishes record are whatever `0x400dd34e` (the loader inside 1.1) and the memcpy stub do, both the same code a host
command would reach if it calls 1.1 then 1.2's copy.

### 1.3 The preview and the NO restore: not located [R: absent from what was read]

I read the preset view's code (`0x400a8000..0x400b2000`, 13,282 lines) and the load lambda. The only 1,163-byte copy into a
track there is the YES lambda. The cursor movement code (`0x400ac10e`, `0x400ac280`) tells the object at `view+1428` (a
selection-change notification, its vtable +84 / +88) and nothing in the view's own range copies a sound. Two readings:

- (a) stock previews through that `view+1428` listener (outside the range read), and NO restores through a copy kept there;
- (b) stock's browse does not change the track until YES, and the User's description is of another view (for example the
  MACHINE SEL list, which does preview and revert: `live-select.md`).

**I have not verified which.** Neither changes the proposal in section 2, because Discard is defined as "restore the sound
the track had when the preview began, bit for bit" (own snapshot). Stage 1b (section 6) decides whether stock's NO also
restores anything else (a unit's edit baseline, a kit mirror) that Discard must restore too.

## 2. The command: 72 PRESET

Framing: the live-control channel (`F0 00 20 3C 7D 01 ...`, USB only, `docs/guides/tools/remote-ui-protocol.md`), big-endian,
the manager's `WishesLink` already speaks it (Samples tab). Same rules as live-control stages 2 to 11: live control on
(REMOTE CONTROL ON and the 10 s lease), else status 4; REMOTE CONTROL OFF status 7; bad arguments 2. LIVE STATUS reports
the new protocol (13) so the manager knows the command exists (a build without it answers 72 with status 2).

| op | args | reply data |
|---|---|---|
| 0 LOAD | `u8 0, u8 bank (0..7 = A..H), u16 slot (1..256, as the manager lists: A001), u8 track (255 = the active track)` | `u8 state (1 pending), u8 track, u8 machine, name[16]` |
| 1 KEEP | `u8 1` | `u8 state (0)`, `u8 was` |
| 2 DISCARD | `u8 2` | `u8 state (0)`, `u8 was` |
| 3 STATE | `u8 3` | `u8 state, u8 track, u16 seconds pending, u8 how it last ended` |

`state`: 0 nothing pending, 1 pending. `how it last ended`: 0 none, 1 kept by host, 2 discarded by host, 3 kept on the DN2 (YES),
4 discarded on the DN2 (NO), 5 dropped (project, kit or pattern changed under it: nothing to restore).
`was`: the state before the call; KEEP or DISCARD with nothing pending is **status 0** with `was` = 0 (idempotent, so a
double press or a DN2 answer first never shows an error).

Status codes: 0 ok; 2 bad arguments (bank above 7, slot 0 or above 256, track above 15 and not 255); **3 the slot is empty or
unreadable** (the library's loader returned empty, 1.1); 4 live control not on; 5 busy (16 writes waiting, as the other write
commands); **6 not now** (a refusal that is not an error: see below); 7 REMOTE CONTROL OFF. 6 is free in live control (it uses
2, 4, 5, 7) **[R, by the status list in `live-control.md`]**.

**Status 6, "only when it is safe":** refused, nothing written, counted in LIVE STATUS' refused word, when any of these holds:

- a stock view or question that holds the track is up: the PRESET views (LOAD, SAVE, MANAGE), a stock question, a popup, the
  JANK page. Same test as the jank and message popups (`smp_ui_pop`, "a stock question not up") **[I: the predicate's exact set
  is stage 1b]**;
- the target track's machine is MIDI (type 4) or unreadable (-1): stock's own refusal (1.2 step 1);
- a sample recording, an ERASE MOD DATA, or a stage 1 hold is running;
- a **different** track holds a pending preview (one preview at a time; a second LOAD on the **same** track while pending is
  allowed and re-previews: the snapshot of the first stays, so DISCARD still returns the original, as browsing in stock);
- the UI pattern or kit is not the one the snapshot belongs to.

**Where it runs.** The MIDI task validates the arguments and queues; the UI task applies at its next pass (as stages 6 and 8:
stock's own loaders run in that task). Apply, in order:

1. **First LOAD only:** snapshot the track's live sound (1,163 B) into a static buffer of ours with stock's memcpy (the Wishes
   stub makes the record's entry follow); remember the track, kit and pattern.
2. Stock's loader: library singleton, vtable +48 with the index (1.1): the same call a LOAD view makes.
3. The same machine test and the same 1,163-byte copy as 1.2 steps 1 and 3, then whatever stock runs after the copy (to be read
   in stage 1b: the lambda's tail at `0x400b0776`, `0x400b097e`).
4. Open the DN2-side modal (below).

**DISCARD** runs the same apply path with the snapshot as the source (not a raw memcpy), so a machine change is undone through
the same code that did it; the buffer's record entry is then dropped by a memset through the stub. **KEEP** drops the buffer
and the modal; the previewed sound is already the track's, exactly as after a YES.

**Source: the bytes stay on the +Drive; the message carries the slot.** Why:

- the firmware's own loader reads and validates the sector, so the machine clamp, the Wishes record (`0x400dd34e`'s hook),
  the FX / insert state and the DN1-body refusals are stock's; bytes from a host would be a second parser to keep in step;
- the message is 7 bytes, not about 420 packed, and the manager needs no extra read (it already lists the slot);
- nothing the host sends is trusted: a bad slot is status 3, never a bad sound.
- Cost: a preset only on the computer cannot be previewed before it is sent to the DN2. The manager's list is of the DN2's
  presets, so this does not arise in the Presets tab. A rename or overwrite between listing and LOAD is caught by the reply's
  `name[16]`: the manager compares it with its row and sends DISCARD if it differs.

**The DN2 side while pending.** A small modal, built on the jank page's mechanism (`jank.c`, keys caught in `jk_pop` from
`rec.c smp_ui_pop` only while it is up), reads `PREVIEW: TRACK n  <name>   YES keep  NO discard`. YES = KEEP, NO = DISCARD,
stock's meaning of both keys; every other key is left to stock **[I: the key set is stage 1b]**. No new patch into stock's key
code is needed **[I]**.

**If the DN2 answers first** (YES or NO pressed on the unit): the state goes to 0 with `how it last ended` = 3 or 4. The
manager polls STATE once a second while pending (these requests also keep the lease alive, `live-control.md` "When it is
on"), sees 0 and the code, hides the banner and shows nothing else (it is not an error); a later KEEP / DISCARD from the
page is status 0, `was` 0 (idempotent).

**If the link drops while pending** (USB unplugged, the lease runs out, REMOTE CONTROL turned OFF): live control ends as in
`live-control.md` "Failure behaviour", and **the preview stays pending with the modal up**. The unit's own YES / NO answers
it; nothing is applied or restored by a timer (stock's browse has no timeout, and a sound that changes by itself after the
User walked away is worse than one that waits for a key). When the host comes back, STATE says pending and the banner returns.
Recommendation only: see the open questions.

**Persistence risk [R from `wishes-record.md`]:** stock's unsaved-edit mirror and the project SAVE write the live sound, so a
project saved or a power cut while a preview is pending keeps the previewed sound. This is the same as the User editing a
sound and saving; the modal being up on the DN2 is what makes it visible.

## 3. Build line, brick risk, relevant gate steps

- **Wishes, `csrc/livectl/`** (a new `preset.c`; dispatch from `csrc/sampler/link.c smp_rx` like 67..69; applied from
  `lc_poll` in `wr_poll`; the modal beside `jank.c`). Not Multitone's 7d03: that protocol has no REMOTE CONTROL lease, and
  the receiver also lives in **stage 1** in the flash (`protocol-7d03.md` 1.1); a command there changes the flashed stage 1
  and so its whole gate. A guest build of Wishes gets it free (live control is Wishes' code).
- **Brick risk: low.** No MAIN OS patch bytes are added **[I]** (it calls stock routines and rides the existing UI-pass and
  pop-up hooks). It writes the live sound of one track through stock's own memcpy, as a YES does; it does not touch the RAM
  guard's placed chunks, the wishes table's layout, the +Drive, or stage 1. New RAM: a 1,163-byte buffer plus a few words in
  our chunk's data (the ColdFire C chunk had 18,436 B free in the last measured build, `wishes-record.md` "Cost": re-measure).
  What can go wrong is a half-applied sound (the DISCARD must be the same apply path; the `presettrack` check compares it) and
  a wild write, which the RAM guard in every emulator step already traps.
- **Relevant steps (rule 1, merge: no full gate; rule 2 later for the one flashed build):**
  `--only preflight,code-fresh,rebuild,dsp-identity,hwrules,symbols,coldfire,overbridge` (about 190 s by `gate_times.json`),
  `boot` (44 s), `wishes` (18 s), `livesel` (25 s), `livectl` (about 1,000 s, extended with 72's argument and status checks),
  and a new step **`presettrack`**: from one snapshot, run A = stock keys PRESET > LOAD > YES on preset X; run B = command
  72 LOAD + KEEP: the track's 1,163 bytes, the kit, the record entry and the DSP-bound parameter words equal; run C = 72 LOAD +
  DISCARD against an untouched run: the sound equal to the original byte for byte; plus MIDI track refused, DN2 YES / NO
  first, link drop, re-LOAD keeps the first snapshot. About 15 minutes **[I: sized from `livesel` 25 s, `livectl` 1,000 s]**.
  The one flashed test build then needs rule 2's brick steps, once, with the batch (`test-suite-once`): not per feature.

## 4. The manager (`~/GitHub/multitone/site/manager`)

The User's rules (memory `web-manager.md`): icons not text buttons; one progress bar at the top of every tab; the top line
(`#mgrState`) shows errors and warnings only; a row click selects.

- **The button:** an icon in the Presets tab's toolbar beside the trash and lock buttons (`library.js`, the toolbar that
  holds the tick box, the bank, ↻, trash; the existing `iconButton(name, label, onclick)` in `ui.js`), label "Load in current
  track". Not a row icon (the User's rule: no row icons except rename). Enabled when exactly one occupied preset is selected,
  the link is up (`ctx.link()?.dev`) and LIVE STATUS reports protocol 13 or more; otherwise greyed with the reason as its
  title. Not shown on the Kits tab.
- **The call:** `ctx.link()` sends 72 LOAD with `bank` from `ABCDEFGH.indexOf(bank.bank)` and `e.index`. Because the lease needs
  a live request every 10 s, a small `previewLive` helper (in a new `preview.js`, mounted from `main.js`) turns live control on
  when the first LOAD is sent (LIVE ON with `what` 0: no note push) and sends STATE once a second while pending.
- **Progress and errors:** LOAD is one request answered within a UI pass: a job (`ctx.job`) with the moving bar for its
  duration only, no pause dialog (one preset: the User's rule, 2026-11-28). Status 3 / 4 / 5 / 6 / 7 go to the top line as
  errors in plain words ("The DN2 has no preset in A012", "Turn REMOTE CONTROL on in SETTINGS > SYSTEM > USB CONFIG",
  "Close the PRESET view on the DN2 first", "That track is a MIDI track"), through `ctx.say(text, "bad")`.
- **The banner (the User's addition):** YES / NO (Keep / Discard) shown at the top of the manager over every tab until
  answered. **This conflicts with "the top line shows errors only"**, so it is its own row: `#mgrPreview`, a separate element
  placed between `#mgrState` and the progress bar in `multitone-manager.js` (the shell that builds `#mgrState`), outside the
  tabs, so every tab shows it. It never uses `ctx.say`, so the top line's rule stays whole. Content: `Previewing <name> (A012) in
  track 3: [YES icon] Keep  [NO icon] Discard`, two icon buttons (the DN2's own YES / NO glyphs, tooltips "Keep (YES)",
  "Discard (NO)"). A click sends KEEP / DISCARD, the row hides on status 0. While the link is down the row stays, buttons
  greyed, text "The link is lost: answer YES or NO on the DN2". When STATE reads 0 after the DN2 answered, the row hides with no
  message. On page load or reconnect the helper reads STATE once; pending shows the banner again.
- **Browsing:** a click on another preset while pending does not change the track (LOAD is a button, not the selection); a
  second LOAD while pending re-previews and the banner's name updates; Discard returns the original.
- **Checks:** `node scripts/web_mt_check.mjs` gets cases for the button's enabling, the banner's two exits, the DN2-first
  and link-lost texts; layout measured headless (`scripts/web_cdp.mjs`) as the User's rules require.
- **Fits the shared code:** the manager lives in Multitone and Wishes takes it through `third_party/multitone`: the manager
  change is a Multitone commit and a submodule bump, after the firmware command exists (the page checks protocol 13, so an
  older firmware simply greys the button).

## 5. Cost estimate, wall-clock (from comparable steps, not relayed)

Comparables: live control PAGES (67) went from first commit 09:17 to the feature commit 13:25 on 2026-11-29 (about 4 h);
LOOP / LENGTH and stage 12 about 3.5 h each (git log, 2026-11-30); gate steps from `scripts/gate_times.json` (section 3).

| part | wall-clock |
|---|---|
| stage 1b: emulator trace of PRESET > LOAD (what YES and NO write, the tail after the copy, the safe-state predicate, the index mapping); one process, `nice -n 19` | about 1.5 h |
| firmware: `preset.c`, dispatch, modal, snapshot / apply, `presettrack` step (larger than 67: calls into stock's library and a two-run compare) | about 5 to 6 h |
| its relevant steps, run alone (190 + 44 + 18 + 25 + 1,000 + about 900 s) | about 0.7 h |
| manager: button, `preview.js`, banner, checks, headless layout | about 2.5 h |
| **total, stage 1b to merged on both lines** | **about 9.5 to 11 h** |

Not included: the one flashed test build's brick steps (rule 2; shared with whatever else is in that build) and any DN2 time.

## 6. Stage 1b (before stage 2): what the trace must settle

One emulator process from the build's own snapshot (the `livectl` / `emu_live_ctl*` harness style), a write watch on the track's
1,163-byte live sound and the kit, keys driven through the test channel:

1. PRESET > LOAD, cursor moved over three presets, then NO: does the track change at all while browsing (a) or (b) of 1.3?
2. Then YES: the list of every call and write after the 1,163-byte copy (the lambda's tail), so 2.3 replicates all of it.
3. The index mapping (1.1) against one known preset; that `0x40134770` is the memcpy.
4. The exact set of states a stock view holds the track (for status 6).

## Open questions for the User

1. **Link lost while a preview is pending:** the preview stays and the DN2's modal waits for YES / NO (recommended: nothing
   changes by itself); or the unit discards after a time (say 60 s) so a forgotten preview never stays.
2. **Tracks:** the button always loads into the DN2's *active* track as asked; should the command also let the manager pick
   another track (the argument exists; the button would need a track chooser)?
3. **Stage 1b first:** agree to the short trace before the build (about 1.5 h), since stock's browse-and-NO could not be found
   statically (1.3).
4. **A project or kit change while pending** drops the preview with nothing restored (state 5); acceptable, or refuse those
   changes while pending?

## Firmware built (2026-11-30): what was measured and what changed against this design

Built as live control stage 14 (`docs/design/live-control/live-control.md` "Stage 14", `csrc/livectl/preset.c`, gate step `presettrack`).
The User's decisions (final): command 72, ops LOAD / KEEP / DISCARD / STATE, the active track only in the manager (the track byte stays
in the protocol, 255 = active), a link drop leaves the preview pending until YES / NO on the unit with no timer, stage 1b not run so
DISCARD restores the track's own snapshot through the same apply path, a project or kit change while pending is not allowed to restore
anything, a small DN2 modal where YES keeps and NO discards.

- **1.2 is wrong, measured.** The lambda `0x400b05a4` is not the LOAD's YES: its only 1,163-byte copy is `memcpy(new object, track's
  sound)`, through `0x40043f5e` (a copy of the track's sound out, with its 16-byte name and 101 parameters), and its MIDI refusal is
  the refusal of a save. The load into a track is the SysEx "Received PRESET" path `0x400d64c4`: library loader `0x4012f422` (result
  through `%a0`, arguments library and index on the stack), then the kit's set-sound `0x40031ba4(app + 244, live sound, track)`. It does the
  copy, the machine and filter notices and the view notice. This is what the firmware calls; no PRESET view code is involved.
- **1.3 (the browse preview) is not needed:** DISCARD is the snapshot through the same set-sound.
- **Protocol 13**, not a second bump: LIVE STATUS has no new bytes. 12 is another branch's.
- **Replies:** LOAD answers status 0 "queued" and the outcome (empty slot, refused, applied, with the name and machine) is STATE's: the
  library and the views are used in the UI task. Status 6 at once only for a LOAD on a different track while pending. STATE needs live
  control on (status 4 otherwise); the name is NUL padded; the track byte is 0-based.
- **Not made refuse in stock:** a project or kit load while a preview is pending is only detected (state 5, nothing restored); making stock's
  load paths refuse needs a patch into them. The manager greys its own loads while pending.
- **Not done / not verified:** the index mapping `bank x 256 + slot - 1` and the machine byte at + 222 are [I]; no real library read;
  whether the wishes table tracks a copy into the snapshot buffer (so a DISCARD returns the sound's record) is not measured; the PRESET,
  SAVE and MANAGE views are not detected as "a stock view is up".
