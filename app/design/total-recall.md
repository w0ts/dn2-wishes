# Total Recall: the DN2's project inside the Live song (design, 2026-12-18, revision 6)

Status: **works with our plugin in Live 12 and from the command line on a Wishes 2.0 test build (2026-12-18); on by default
with Wishes 2.0, off on stock and Wishes 1.1.x [U]** (2026-12-19, "What is built" below); **on with stock too since
2026-12-21, a copy made on Wishes never loads on stock [U]**. A full project and samples: passed from the command line (2026-12-19). Not tried: another DN2, Windows, stock or Wishes 1.1.x. Elektron's own plugin was recorded doing one copy and one recall on stock 1.12
(`capture-recall-results.md`). Other facts come from `total-recall-facts.md` and wishes' review of revision 1: read from the
code, not proven on the unit. **[U]** = the User's decision, **[C]** = Claude's
proposal, **[?]** = unknown, must be measured.

Revision 2: **stock's own recall in both directions [U]** ("totalrecall is a function from the stock firmware. so i dont
think we should have to do much"). The new Wishes load command is dropped. `50 0c` is dropped: it is not needed and it
opens a view that swallows every key but NO.

Revision 3: **a recall brings back everything of ours [U, relayed by wishes].** Wishes plans to carry its outside records
inside the image, in the settings bytes 558..1,023 that stock leaves at zero (dn2-wishes worktree `recallrec`,
`docs/design/system/recall-records.md`; a design, not built).

Revision 4 **[U, relayed by wishes]**: our data travels as a trailer blob on the recall transfer itself, and a recall must
work on **another DN2 with nothing needed from its +Drive**. Wishes' firmware would add the blob to the GET `20 1d` answer
and take it back at SET `10 1d`. This is now the main design to examine; revision 3's settings bytes are the older idea.
Place and format are **not decided: no code against either**. Our own bundle (cells by hash, GET 13 / PUT 12) already
meets the ruling for our plugin and stays.
The trailer becomes part of the **Multitone protocol [U, relayed by wishes]**: one container, a section per firmware. The
app carries sections it does not know unchanged. First candidate for its place: an LZ4 skippable frame, being examined by
wishes in the emulator.

Revision 6, after the capture and wishes' emulator runs:
- **The trailer goes in the inner LZ4 layer, behind the image's frame**, as a skippable frame. Elektron's plugin repacks the
  outer layer and returns the inner one byte-identical (measured). Whether it takes the extra bytes is for wishes' test build.
- Stock refuses a recall with a trailer silently and stays in state 11 (emulator). So our plugin **cuts the trailer off** for
  every DN2 without the capability bit (BUILDINFO, u32 at offset 8, bit 15).
- **Only state 2 means the recall worked.** Stock's SET has no answer. While the DN2 shows its question the plugin says
  "waiting for the DN2", without a time limit.

## What it must do

- **[U]** "It should be fully automatic. It should feel like a software VST!" No SYNC button, no question on opening.
- **[U]** Samples are not stored. The plugin names the missing or changed ones.
- **[U]** The app has the same thing as snapshots.
- **[C]** Before any recall replaces the DN2's project, the app keeps a snapshot of it, silently, on the Mac, until the
  recall has been compared and is right. **No snapshot = no recall.**

## The two stock messages

| | message | read from the code |
|---|---|---|
| copy | GET `20 1d`, alone, no session command | returns the live mirror, songs included; draws nothing, changes no session state |
| restore | `50 0b` (state 11), then SET `10 1d` | loads from memory, ends in state 2, writes no numbered slot; playback stops |
| cleanup | `50 03` | only if a session is left open |

Never sent: `50 0c` (blocks the keys), `50 07` (opens the recall menu).
`obclient::send` stays an allow-list by value.

**Measured:** Elektron's plugin does send `50 04`, `50 0c` and `50 07` around these (order and times: `capture-recall-results.md`).
Whether the two messages work without them is read from the code only, so stage 1 must show it. With them: copy 2.2 to 2.3 s,
recall 4.9 s, for a nearly empty project. Elektron's plugin copies only at a Live save (Live waits for it) and **asks** on
reopening when song and DN2 differ. Ours stays automatic **[U]**.

### Traps of the copy
- The answer is an LZ4 frame that the sender compresses again: unpack twice.
- It can be cut short and still report success (about 50 ms without USB progress drops the rest), and it can be torn (no
  lock on the mirror). So: check length, checksum, LZ4 end, size 12,890,116, magic and trailer, and take **two equal
  copies**.
- Image bytes +24..+27 are a random id renewed at every load: left out of every hash and compare. The first load may also
  normalise records: compare after one round trip **[?]**.
- **The image is stored and returned byte for byte.** The app never rebuilds it, and never drops or zeroes bytes that stock
  leaves empty: Wishes' records will be in there (settings bytes 558..1,023). Those bytes are part of every compare.
- **Side effect: it clears two clipboard / undo slots**, so it probably costs the User the undo of the last paste or
  clear. Its memory allocations are unchecked. The screen may wait while it sends **[?]**.

- **Size rule:** exactly 12,890,116 unpacked, for every firmware that does not announce a trailer. For one that does, it
  may become "12,890,116 plus a known, checked trailer". Never just "at least".

### Traps of the restore
SET checks neither its 12.9 MB allocation nor the unpacked size, and ignores the load's result. So the app checks
everything first: LZ4 complete, size exactly 12,890,116, magic, trailer, storage version, every song's row count <= 99 (a
higher count overwrites the DN2's RAM, on stock too). In four emulator snapshots the 16 MB half of the heap it needs was
free. A full project with samples went through on the DN2 (2026-12-19, below); not after hours of use **[?]**.

## What is stored: the bundle (song and snapshots alike)

| part | source |
|---|---|
| the project image, packed (a stored project packs to about 90 KB by a DNX note **[?]**) | GET `20 1d` |
| the Wishes cells it links to, by content hash (FILTER 2, ENV2, the matrix...) | GET 13; back with PUT 12 **before** the SET |
| sample list: name + hash | pool list |
| header: format, OS + Wishes version, DN2 UID, project name, original slot, image hash, time | |

Outside the image today, by slot number: inserts, send page 2, sample list, tuning, PERFORM. **wishes puts them into the
image** (revision 3), so Elektron's plugin would carry them too. The linked cells are not in the image: the same DN2 still
has them (a cell is never freed), another DN2 gets them from the bundle.

### Known issue: recall on Wishes 1.1.0 and 1.1.1 (and 2.0 until the fix)
- The recall leaves the **previous** project's inserts, send page 2, tuning and sample list.
- **A SAVE afterwards over the project's own slot overwrites that project's own ones.**
- Shown in the emulator on a 2.0 build; the same by reading the code on 1.1.x, not run there.
- So our plugin asks first on these versions (the popup under "Recall").

## When it copies (automatic, but not on a timer)

Because of the lost undo, the copy runs at moments, not periodically **[C]**:

0. **Every host save** (2026-12-18). The DN2 reports only what is turned on the DN2 itself: our own knobs, Wishes values and pattern
   edits stay unreported, so "nothing changed" cannot be known. Live asks for the state only when it saves (measured: mixer,
   undo, play and stop cause no copy).
1. The transport stops and something changed since the last copy. Stock's modified flag does not see an insert or tuning
   edit; the 91 push sees inserts, nothing known sees tuning **[?]**.

**Saving must not wait for the DN2.** The plugin returns the latest complete bundle at once with a revision id; dn2d files
a copy that finishes later under the same revision on this Mac, and opening the song here uses it. On another Mac the
song has the bundle inside, at most one copy behind. The plugin shows "up to date" or the age.

dn2d does all copying and restoring, so there is one owner, also with two Live songs open.

## Recall (automatic)

On the plugin's **first** state load after it is created, or when the DN2 connects later in that session:

1. Compare with the DN2. **Equal: do nothing.** The usual case.
2. **The image is damaged or of an unknown storage version:** never sent; the plugin says why. No YES for this one.
3. **The song was made with something this firmware does not support:** the popup below. Everything supported loads without
   a question, also on another DN2 than the one it was copied from.
4. Wait while the DN2 plays; the plugin says so.
5. Snapshot the DN2's current project, read back and checked.
6. PUT the missing cells (status 5 = ask again), then `50 0b` + SET `10 1d`.
7. Copy back and compare. Different: say so and offer the snapshot.
8. Name missing samples; show the project's original slot and name.

### The popup for an unsupported song
**[U]** "we should have a similar popup as when we open a project we dont support." That one (stage 1, loading a slot) is
stock's ConfirmWindow: `MADE WITH WISHES 1.0` / `OPEN READ-ONLY? Y/N`; nothing loads before YES, NO changes nothing.

For a recall **[C]**: `MADE WITH <NAME> <VERSION>` / `LOAD IT? Y/N`.
- It comes up when the song needs data or machines this firmware lacks, or when this firmware cannot bring our records back
  (stock, Wishes 1.1.0 and 1.1.1). On those two our plugin no longer refuses; it asks.
- **NO:** nothing is sent or loaded; the DN2 keeps its project and the song keeps its own state. **Automatic copying then
  stops for this song**, else the DN2's other project would replace the stored one at the next save. The plugin shows it,
  with one click to take the DN2's state instead.
- **YES:** snapshot first, then the recall. What is missing is named in the plugin.
- "READ-ONLY" does not carry over: a recalled project has no slot, so there is no slot to protect. On 1.1.0 / 1.1.1 the
  danger is a later SAVE over the project's own slot, so the plugin's popup adds `SAVE IT TO A NEW SLOT`.
- **Where:** on the DN2's screen when the firmware can check the trailer before it loads (wishes' part; covers Elektron's
  plugin too). On older firmware and stock: in our plugin's window, same words. Never both.

**Never a recall on:** undo in Live, copying or freezing a track, a plugin scan, an offline export, a second instance, or
a new plugin with no bundle (it takes the DN2's state).

## What the User will notice

- After a recall the project has no slot. SAVE on the DN2 asks where, and the wrong slot overwrites that project: the one
  remaining way to lose one.
- The DN2's RELOAD source (slot 128) becomes the recalled project.
- [I] a software restart loses a recalled, unsaved project; a power-off keeps it.

## Left to Wishes

1. Our records inside the image, and a way for the app to see that a firmware has it. Needed before recall on Wishes.
2. The song row clamp in 2.0 (planned by wishes, independent of recall).
3. Later, if copies prove expensive: change counters, project id and a busy status, read-only.

## What is built (2026-12-18)

- `obclient`: `recall` (checks, trailers), `recall_wire` (messages), `recall_job` (one copy, one load), `recall_same` (is it
  the same project).
- `wishmidi/src/recall.rs` + `dn2d/src/firmware.rs`: two read-only questions over USB MIDI. Before every load BUILDINFO: bit
  15 = the trailer goes along. During such a load, once a second, command 90 op 3: the question on the DN2, the result, the
  samples missing.
- `dn2d/src/recall.rs`: the only place that copies or loads. Snapshot first, the same project is never sent, one job at a
  time. Without bit 15 it cuts trailers and asks before every load that changes the DN2 (`WouldCut`).
- `dn2plug/src/song.rs`: the project in the host's state, late copies in `~/Library/Application Support/Wishes/songs`.
- `dn2ui/src/snapshots.rs`: SNAPSHOTS in the title bar, files in `~/Library/Application Support/Wishes/snapshots`.
- **Stock too, and the firmware word [U, 2026-12-21: "wishes can load stock, and stock cannot load wishes", as in Fades]:**
  dn2d tells the firmware as dn2ui does (BUILDINFO bit 15 = Wishes 2.0; else HELLO answered = Wishes, HELLO refused with
  status 2 or silent = stock) and copies and loads on stock as well. Every copy dn2d hands out or keeps as a snapshot gets
  its own LZ4 skippable frame behind the image, magic 0x184D2A5D: `DN2M`, format 1, kind (0 stock, 1 Wishes), version
  length, version (BUILDINFO bytes 37..45, when there). It is stored with the copy, never sent to a DN2, and not one of
  `Project::trailers`. A stock DN2 loads only a copy whose word says stock and that has no sign of Wishes in it (no `MTRL`
  mark at settings +558, no `MTRL` trailer); anything else is refused before anything is sent, with "this project's DN2
  state was saved with Wishes; this DN2 runs stock firmware". A copy without the word (made before 2026-12-21, when copies
  were made only on Wishes 2.0 unless switched on for a test) counts as Wishes. A Wishes DN2 loads both. On stock a load
  that changes the DN2 still asks first (`WouldCut`, as before). Wishes 1.1.x stays off. The song-record guard (rows <= 99) holds on every
  path. The firmware's answer may now take about 4 s on stock (HELLO three times): the limit is 8 s.
- **Switch [U]:** on where command 90 op 3 answers 28 bytes (it tells how the missing-lamp box ended), off elsewhere. dn2d asks before the
  first copy and before every load, again for up to 5 s without an answer; "off" lasts until the DN2 reconnects. `$DN2_RECALL` or the
  file `~/Library/Application Support/Wishes/recall`: `copy` or `load` = on any firmware, for tests; anything else, such as `off` = off.
  On the DN2 (2026-12-19, b785eb9c) the default made copies and three loads. "Off" is tried only against the fake DN2.

**The same project?** (wishes' rule, recall-records.md) After a recall these may differ, field by field: the project id; a
sound's link when it was all zero and is 0x5701 now; the u16 at +5,808 of each kit; settings +558..573. Trailers are
compared by records (added ones are fine) and parts, without the stamp and the packed image's CRC. If the DN2 counts no missing
sample, each used sample slot too: frames, rate, format, slices, and the sum when both know it; never the address. Before a
load ("does the DN2 hold it already?") links, added parts and the sample list count: an edit is never taken for the song's.

**A copy whose mark says "could not be made" is refused**: the song keeps its older, whole project.
**Missing samples** are said in the plugin; the song's own project goes to the snapshots before the next copy replaces it.

Different from the text above:
- **One copy, not two equal ones,** as Elektron's plugin does: two double the time and the lost undo. A torn copy (a change
  while the DN2 sends it) is therefore not noticed.
- The plugin copies at every host save, 15 s apart at least, and when the host stops after a change.
- **Save and quit:** dn2d files the copy under the song's revision itself, also when the host is gone by then.
- **A host that drives the tempo leaves it in the project** (settings +4, u16, BPM x 120). That alone is no difference when a song
  opens: otherwise every song would be loaded again (28 s, and the project loses its slot).

Missing:
- **NO in the DN2's missing-lamp box** (passed on the DN2 and in Live, 2026-12-19, test build b785eb9c). With a saved project open before,
  NO loads that one again. Wishes tells it in command 90 op 3 from 28 bytes on (bytes 24 to 26, recall-records.md section 6). After a
  load dn2d asks **after each copy**: gone to another project = the copy is dropped, the song keeps its own, the plugin asks which one
  to keep. A build that answers 24 bytes does not tell: there a NO given after the read-back (14 s) goes unseen.
- A second save within the 5 s of a running copy, then quitting at once: that last copy is not made.
- Wishes 1.1.x and stock have no bit: every load
  that changes the DN2 asks there. Opening a song the DN2 already holds never asks.
- On Windows another program may hold the MIDI port: then the bit cannot be read, and it asks.
- A track brought back by undo, after the DN2 changed, looks like a song being opened. It asks, like every load.
- Names of missing samples (their number is said); our cells by hash for another DN2; the DN2 playing by itself (only the host's transport is seen).

Settled by wishes in the emulator (2026-12-18, not on a DN2):
- The length of a transfer has 32 bits. **At most 2,000,000 B, packed once and packed twice, never overridden:** near 2.1 MB
  stock runs out of memory and goes on at address 0. A fuller DN2 may fail earlier.
- GET works alone, and alone it blocks no keys. SET needs `50 0b`. We send `50 04` + a fresh id before it: the id is in the
  project's header, outside the image, and a kept old one would make Elektron's plugin take our project for its song.

Measured in Live 12 (2026-12-18 evening, Wishes 2.0 test build 5523c338, unsaved project, MONOMACHINE on T1, audio and sync running):

- 5 recalls (1 command line, 4 by opening the song), each read back as sent. After the last one, 0 bytes of the image differed:
  a step, a stock knob, FILTER 2, ENV2, an FX amount, the insert's mix, chorus and reverb TYPE, send page 2.
- Copy 3 to 5 s (9 s once while other programs read the kit), state 2 after 7 to 10 s, the whole recall 28 to 29 s.
- Live quit 2.5 s into a copy: dn2d finished it and filed it. An unchanged song reopened: nothing sent, 5.4 s.
- "LAMPS MISSING 1 / WISHES: FUZZ" came up after each recall; YES changed nothing.
- The kit answer over Overbridge has changing leftovers in its unused bytes after a recall; the project image has none.

Measured with the six 2.0 lamps installed (2026-12-19, b785eb9c, entries 925 to 930, from the command line, default switch):

- The FUZZ song that brought up the box before loads without it: byte 24 = 0, nothing missing.
- JUNO, ANALOG 2, MACHINEDRUM, FM+ PAR, PLAITS, TB-303 on T1 to T6, five inserts, two FILTER 2 types, chorus and reverb TYPE: replaced by an
  empty project (266 image bytes differ), loaded again in 22 s: only the project's id differs, the Wishes values of T1 to T6 are equal.
- Not listened to, and not tried in Live with lamps.

Measured with the missing-lamp box (2026-12-19, b785eb9c, a song with FUZZ, no lamps installed; 7 recalls, each read back as sent):

- Bytes 24, 25: 1, 0 when the count moves; 2, 0 about 1.3 s later (2, 1 with a saved project before). YES 3, 0. NO 4, 0 with an unsaved project
  before: the recalled one stays, the copy goes into the song. NO with 005 open before: 4, 1, then 4, 2 about 8 s later.
- In Live: song opened over 005, NO, a fader moved, saved: copy dropped, the .als and the filed copies keep the song's project, the two
  buttons appear. "Load the song's project into the DN2", YES, saved: copied. Live does not save a song in which nothing changed.
- Commands for this: `--recall-status [SECONDS]`, `--recall-diff A B`, `--recall-copy F --after-load`.

Measured on the DN2 (2026-12-18, Wishes test build in a guest slot, project 005 TESTPROJECT, nearly empty; nothing saved):

| | 22,336 B behind the image | 1,219,584 B behind it |
|---|---|---|
| packed once / on the wire | 96,419 / 30,501 B | 1,293,364 / 1,228,153 B |
| GET, whole at the first try | 3.2 s | 7.3 s |
| SET to state 2 | 6.5 s | 8.3 s |
| read back | image equal, our data whole | image equal, our data whole |

- The edited value (T1 LFO SPD, -64 back to +48) came back each time, in the image and on the knob.
- **The image lags behind state 2.** Read once a second in RAM: the new id at state 2, the edited byte about 1 s later. With
  GETs sent back to back from state 2 on, the third one, about 6 s after it, still had the old value; that the GETs hold the
  update off is inferred. So: nothing sent for 5 s, then a read-back; again at 15 s and 30 s while it differs. The id proves
  nothing. The plugin takes no copy into the song before a read-back is equal.
- An ordinary knob edit is in the image in under 1 s.
- Elektron's plugin carries data behind the image both ways, unchanged (capture-recall-results.md, second capture).

Measured with a full project (2026-12-19, b785eb9c, slot 29, from the command line, nothing saved). Claude made it: 128 patterns,
each with 16 tracks of 128 steps, 30 % of them trigs, 79 of 80 lock records used; 128 kits; FASCIA to STRATA, six of the sampler's
machines, FLEX and JUNO on T1 to T16; 14 samples of the library in the project's list.

- 1,744,684 B packed once (the limit is 2,000,000). The copy takes 13 s. The load, our copy of the old project before it, the DN2's
  question and the read-back included: 40 to 65 s.
- Read back equal, but for the project's id. 14 samples: gone with a project without samples, then all back in the same slots
  (address, length and rate of each entry equal). The sound was not listened to.
- **With trigs on half of the steps the same project packs to 2.36 MB: more than a recall may have.** Such a copy is not taken
  into the song, and such a load is refused before anything is sent; both say "the project is too full for Total Recall". A failed
  copy is tried again after 30 s, then after twice as long each time, 10 minutes at most. Notes and locks here are random, which packs badly; a real project of that density may fit.
- **A false alarm, fixed:** a pattern loaded over a fuller one keeps that one's values in its unused lock records (head `ff ff`;
  stock writes only the head and its loader skips the record): 2.2 MB that differ and mean nothing. `recall_same::left_over`.
  A Wishes link in there (first 14 bytes) still counts.
- A hand-made image with another image's trailer: the DN2 loads the project and leaves the Wishes data out (result 7).
- **RIFT's machines** get no defaults of their own from the DN2 when the machine is changed over Overbridge (every other
  machine did) in the first 2.0 test builds. Fixed in Wishes' build 72cb238b, so the app sends none of its own: for 23 machines the header alone
  gives the same knob values as MACHINE SEL, and values sent right after it stay (2026-12-19).

For tests without the window: `DN2_RECALL=copy dn2app --recall-copy F`, `DN2_RECALL=load dn2app --recall-load F --yes`.
`DN2_RECALL_READ_AT=S` (one read-back, S seconds after state 2), `DN2_RECALL_TRIES=1`, `DN2_RECALL_LEAVE_OPEN=1` (send nothing
after a load that fails). `capture/rtst_check.py` checks the test build's frame, `capture/image_diff.py` compares copies.

## Stages

| stage | what | on the DN2 |
|---|---|---|
| 0 | **done 2026-12-18** ([results](capture-recall-results.md)): inner frame back byte-identical, outer one repacked by the plugin; copy 2.3 s, recall 4.9 s; the plugin asks before it recalls | recalled a nearly empty project |
| 0b | **done 2026-12-18**: the same on a Wishes test build with 22,336 B and 1,219,584 B behind the image: all of it came back | recalled 005 TESTPROJECT |
| 1 | our own GET: time, size, screen, playback; decode the capture's image and ours | read only (clears the last undo) |
| 2 | bundle, checks, snapshots in the app, bundles in the song (copy only) | read only |
| 3 | restore in the emulator: good, cut, wrong-version, bad-row images | none |
| 4 | our first SET | **replaces the live project**: the User's own yes, throwaway project |
| 5 | automatic recall on opening a song, after the Wishes fix | the same |

No request of stages 0, 1 or 4 goes out before wishes' go after the User's 1.1.1 test.

## 2026-12-19: the RIFT machines (slot 29, 2.0 TEST rc 47482a51, seven lamps) [M]

Types 36 to 44 and 47 on T1 to T10, ORGAN on T11 to T16, 8 knobs changed on each of T1 to T10, inserts on T3 and T5, FILTER 2
types on T1 and T10, reverb type 2. Copied, another project loaded, loaded back, copied again: the image differs in the 4 bytes
of the project id only, our trailer in the same 4 bytes (its tie to that id), all 16 sound records in none. Control, the other
project: 638 image bytes, 1,235 trailer bytes, 23 to 45 bytes in every sound record. Not heard: no notes were played.

**The DN2 asked `MADE WITH WISHES 2.0, LOAD IT? Y/N` for a project of its own build**; YES loaded it. The project without RIFT
machines loaded without the question. The stamps differ in the machine types they name (36 to 44, 47). Reported to wishes.

A question left open longer than `--recall-load`'s 300 s ends that command with an error while the DN2 goes on.

**Fixed in the next build** (slot 30, 2.0 TEST rift10 rd 66a9da42) [M]: a RIFT song with samples (76,689 B packed) and a full
project (1,744,684 B) each loaded with no question, result 1, lamp box byte 24 = 0, nothing missing, read back equal; 22 and
39 s, the safety copy of the open project included. The first song's recipe: `--usb-set-machine T TYPE` for T1 to T10 = 36 37 38 39 40 41 42 43 44 47, T11 to T16 = 37;
`--set T ID V` on T1 to T10 for k = 0..7, ID = 00ff 0101 0103 0105 0107 0109 010c 010f (hex), V = ((11 T + 13 k) mod 120 + 3) x 256;
`--wedit set` 1 0 0 2, 3 4 0 1, 3 4 7 90, 5 4 0 11, 10 0 0 5, active 5 2 2.
