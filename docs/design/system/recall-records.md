# Our records at an Overbridge Total Recall (built, stages 1 to 6)

2026-12-18: the proof, the design, the plugin test build of section 7 (its code has left the branch), and all six stages of section 9:
GET sends the trailer; SET checks it, asks first when the song is not supported, and makes everything in it live, on this DN2 or
another one; a recalled project keeps all of it over a power-off without a SAVE; a host can ask what happened. YES and NO in our own
missing-lamp box are measured on the DN2 (section 6). Open: what Elektron's plugin does after a NO, and how long it waits (section 7,
the capture on stock).

Total Recall is stock's own: the computer reads the working project's image (GET `20 1d`) and later sends it back
(SET `50 0b` + `10 1d`). The DN2 loads a sent image with `0x400403D6(project, image)`, not with its normal project
LOAD. Part of what Wishes adds to a project is kept outside that image, so it does not follow a recall. This concerns
Elektron's own plugin with Wishes today, and any other program that uses these commands.

How sure each statement is: **[measured]** in the ColdFire emulator or on the files, **[read]** in the code, **[inferred]**,
**[estimate]**.

**In short:** everything fits in a trailer behind the packed image, 1.2 MB at worst and about 22 KB in a realistic model. Not
everything fits inside the image. Stock refuses an image with a trailer and is not harmed by it. **Elektron's plugin carries the
trailer whole, small and large** (measured on the DN2 on 2026-12-18 with the test build, section 7).

## 1. What happens today

`scripts/emu_recall.py`, on the 2.0 test build of 5bf1ecbe (sha256 `6eb9212a...`) and its own snapshot. Project A
(slot 7) is live; the image of project B (slot 5) is recalled. Both have their own PERC sound, sound record (FILTER 2),
kit record (send CHORUS type), inserts, send page 2, tuning, PERFORM and sample list. Stock's SAVE, LOAD,
load-from-memory, serialiser and power-on restore run as they are. Only the project files on the +Drive and the DSP
are played by Python, and stock's two worker jobs after a recall are called by the script. The real USB transfer
is not part of the test.

| | LOAD of B (control) | recall of B over A | then power-off and on |
|---|---|---|---|
| PERC's machine, PTCH and TYPE values | B | B | B |
| sound record, kit record (links in the image) | B | B | B |
| inserts | B | **A** | **A** |
| send page 2 | not read back | **A** (in working record 128) | not read back |
| tuning | B | **A** | **12-TET (default)** |
| PERFORM (switched off since 1.1.1, record still kept) | B | **A** | **empty** |
| sample list | B | **A** | **A** |
| project slot | 5 | none (-1) | none (-1) |

All [measured]. Also [measured]:

- **A later SAVE writes A's outside records for B's project.** Into a free slot: that slot gets A's inserts, send
  page 2, tuning, PERFORM and sample list. **Into B's own slot: B's own records are overwritten by A's**, and a
  normal LOAD of B then gives B with A's inserts, tuning and samples.
- **An edit of A's tuning less than two seconds old is lost** by the recall: it never reaches A's record.
- **A link whose cell this +Drive lacks** (an image from another DN2): the recall succeeds, stock's part plays, the
  record is missing, and the link stays in the working image.
- **Stored settings bytes 558..1,023** are zero in our images. Filled with other values, the recall behaves the same,
  and the next save zeroes them.

Why [read]: the outside records are keyed by project slot and follow counters that only stock's LOAD (`0x40042E6E`) and
NEW (`0x40042AF0`) move. The recall moves neither; it sets the slot to -1. The inserts, the tuning, PERFORM and the
pool each see "the slot byte changed, no load": they keep what is live and later file it under the new slot.

**1.1.0 and 1.1.1 behave the same [read, not run].** The insert store, tuning, the project hooks and the links' item
code are byte-identical in 1.1.0, 1.1.1 and 2.0; the hook sites are the same addresses; none of them touches
`0x400403D6`. `pools.c` is identical in 1.1.0 and 1.1.1, and differs in 2.0 only by a speed-up. `perf.c` differs only
by PERFORM being switched off (after 1.1.0), so on 1.1.0 A's macros are also heard.

## 2. What the User decided, and what that asks for

All 2026-12-18, verbatim:

- "total recall should recall EVERYTHING, so option 1" (carry the records). It ships in 2.0 if the plugin check passes
  while 2.0 is open, else in the version after. (It passed on the same day: section 7.)
- "total recall should work on another dn2. drive+ is not an option." So a record that is only named by a link, with its
  bytes in a +Drive cell, has not come back.
- "i guess we need to add our 'trailer blob' for total recall, just like for the projects we save on drive+", and it
  "also becomes part of multitone protocol (or a wishes extension of the multitone protocol)".
- On a song the firmware does not support: "well, we should have a similar popup as when we open a project we dont
  support."

The same day the User answered the three questions of this design:

- **The test build of section 7: yes, built** (2026-12-18). Putting it on the DN2 is a separate yes.
- **A song with our data on stock, 1.1.0 or 1.1.1 through Elektron's plugin does not load.** So the skippable frame
  behind the image stays the form.
- **Nobody answers the popup: it stays open** until YES or NO on the DN2, or until the host cancels.

Two defaults the User did not object to: samples missing on this DN2 keep the loaded ones and the screen says so; an
image without our data leaves the live inserts and tuning as they are.

### Every record kind

"Same DN2" and "another DN2" are today's behaviour; "trailer" is the design of section 3.

| what | where its bytes are | same DN2 | another DN2 | with the trailer |
|---|---|---|---|---|
| machine parameters (PERC too), p-locks, slide locks and the matrix's locks, In key, send FX TYPE, PARA / UNISON / VOICES | stock's own bytes in the image | yes | yes | yes |
| sound records: matrix routes 0x10, ENV2 0x11, LFO 0x13 (0x12 retired), amp switch 0x14, FILTER 2 0x15, FX1 0x16, voices 0x17, matrix setup 0x18, genie 0x19, insert of the sound 0x1A, wide machine type (planned) | +Drive cell, link in the sound | yes, by the link | **no** | yes |
| kit record: Chorus TYPE 0x0101 | +Drive cell, link in the kit | yes, by the link | **no** | yes |
| pattern and song records (other firmwares' sections only) | +Drive cell, link | yes, by the link | **no** | yes |
| project stamp (id, made with, last saved with, uses) | +Drive cell, link in the settings | yes, by the link | **no** | yes |
| inserts, send page 2 | `DN2I`, by slot | **no** | **no** | yes |
| tuning | `DN2T`, by slot | **no** | **no** | yes |
| PERFORM (kept although switched off) | `DN2P`, by slot | **no** | **no** | yes |
| sample list, banks A to D: names, order, slices | `DN2K`, `DN2B`, by slot | **no** | **no** | yes |
| sample audio | sample pool and library | stays loaded | **no, never** | **no**: named only |
| sample sidecars, slot stamps | `MTSP`, `MTWS`, by slot | rebuilt at a save | rebuilt | rebuilt |
| global settings, WISHES settings sector, sample library, lamp slots, SAFE MODE, move records | outside every project | global on purpose | global on purpose | not carried |
| KEYBOARD HOLD, live control, recorder settings, FLEX takes, CUE, MON | RAM only | never saved | never saved | not carried |

All [read], except the rows measured in section 1. Sample audio: another DN2 looks for the same sample by its hash and
size in its own library. Found: loaded. Not found: the slot keeps what is loaded, or is silent when empty, and the screen
says how many are missing.

### How many bytes

| | records | bytes |
|---|---|---|
| worst case: 129 kits x 16 sounds + 128 pool sounds = 2,192 sounds, each its own record of about 390 B | 2,192 | 855,000 |
| plus sample names and slices at their limits, and the records outside the image | | about 365,000 |
| **worst case together** (the model in the script) | | **1,219,564** |
| **realistic model**: 512 sounds with 64 B of ours, half of them equal to another, 60 samples | 256 | **22,316** |

The worst case is counted from the code's limits. The realistic one is a model: no real project was available to count.
Both are filled with random values, so they hardly pack (1,207,507 and 20,997 B with stock's own LZ4 [measured]). Real
records should pack better, so these numbers are the safe side.

## 3. The main design: a trailer behind the image

Our firmware adds one block with all our data to its answer to GET `20 1d`. At SET `10 1d` it takes the block off, lets
stock load the image, and applies the block.

### Where it can go

The image is packed twice: an inner LZ4 frame around the image, and an outer one that the sender adds around any
message over 255 B. `GET` builds the inner frame at `0x400D6176` and gives its length to the sender at `0x400D6198`.
`SET` gets the inner frame with its exact length and unpacks it at `0x400D70BA` into a block of exactly 12,890,116 B.

What **stock's** SET does, its own code in the emulator, through its own message parser [measured, cases g and h]:

| form | stock's SET | bytes out of place | verdict |
|---|---|---|---|
| nothing added | loads | none | as today |
| **skippable LZ4 frame after the image's frame** | **refuses the whole recall, without a word** | none | **recommended**, see below |
| the same, 1.2 MB long; cut short; or with a size past the end | refuses the same way | none | safe |
| plain bytes, or a second image frame, after it | refuses the same way | none | no better than a skippable frame |
| skippable frame before the image's frame | refuses the same way | none | no gain |
| skippable frame in the outer layer | the message is dropped before SET sees it | none | out: we could not read it either |
| **inside the image's frame, as blocks that unpack to nothing** | **loads; the live project is the same but for its random id** | none | possible, see "The other form" |
| a longer unpacked image | asks the heap for 25,690,112 B, gets address 0 and does not check it | **would copy the image to address 0** [read; the run was stopped there] | **out** |

Why a frame after the image is refused: stock's unpack loop (`0x4014FF2A`..`0x4014FF9E`) accepts a frame only when it
ends exactly at the end of the message. With bytes left over it empties its result. SET then skips the load
(`0x400D70D2`). The proposal's assumption that stock ignores the skippable frame is therefore wrong, but the refusal
harms nothing: the DN2 keeps its project.

The heap is 32 MiB in all, in power-of-two blocks, with one free block of 16 MiB [measured]. The image takes that
block. A 32 MiB block can never exist, so a longer image always fails.

### Safety on a DN2 without this firmware

| firmware | its recall code | a recall with the trailer |
|---|---|---|
| stock 1.12 | - | refused, nothing written, project unchanged [measured] |
| 1.1.0 | the same bytes as stock in the pack, unpack, vector, GET and recall code; the parser, SET, heap and LZ4 library differ only in call targets (our memcpy / memset) and one unrelated call [measured by comparing the files] | the same [inferred from that] |
| 1.1.1 | the same | the same [inferred from that] |

**What this costs the player:** a song saved with our data does not open on a stock or 1.1.x DN2 through Elektron's plugin, and
that DN2 says nothing. Two things limit this. The trailer is sent only when the project has data of ours. And
overcarpet's app can cut the trailer off before it sends to a firmware that lacks the capability bit; it then shows its
own window.

### The other form: hidden inside the frame

A packed block of one byte `0x0N` unpacks to nothing, and the decoder ignores N. So each such block carries half a byte
in 5 bytes. Stock loads the image as if nothing were there [measured].

| | behind the frame (recommended) | inside the frame |
|---|---|---|
| song with our data on stock or 1.1.x | refused, no message on the DN2 | loads without our data, no message, as today |
| realistic / worst size in the inner layer | 22 KB / 1.2 MB | 223 KB / **12.2 MB** |
| after the sender's packing [measured] | 21 KB / 1.2 MB | 120 KB / 6.6 MB |
| worst case fits in the heap | yes: a 1.47 MB message went through beside the 16 MiB block [measured] | no: the largest free block beside it is 8 MiB |
| plain to read for other programs | yes: a standard skippable frame | no: a trick |

Recommended: behind the frame. It fits every project, and not loading a song the firmware cannot play is closer to the
User's popup ruling than loading it without a word. Decided so on 2026-12-18.

### A mark in the image itself

If a host unpacks and packs the image again, the trailer is gone without an error. So GET also writes 16 bytes into the
image's settings, at 558..573: "a trailer belongs to this image", and its checksum. Stock's loader never reads
558..1,023, the live project is the same with them filled, and stock's next save zeroes them [measured, cases b and e].
A recall can then tell three cases apart:

| mark | trailer | the DN2 does |
|---|---|---|
| none | none | a stock recall; live inserts and tuning stay. No message: normal for stock and 1.1.x songs |
| present | whole | loads and applies it |
| present | missing, cut or damaged | a clean stock recall, then a message (the table under "What happens at SET"). Links whose cells are on this DN2 still work |
| says "not made" (no memory at GET) | none | the same message |

When GET cannot make the trailer, the DN2 also says so at once (`RECALL DATA NOT SENT`), so that the player knows before closing
the song. A project with nothing of ours in it gets no trailer, so that stock opens its song; its mark has no flag set.

### What happens at GET

Built: `csrc/recall/get.c`, `collect.c`, `ours.c`, `samples.c`.

1. Our code takes the place of the call at `0x400D6176`. It waits, up to about ten seconds, for a
   LOAD or a recall that the UI has not followed yet. When a change is still on its way into the working image, it then saves the
   whole live project into it (below).
2. It walks the links in stock's working image, the same bytes that stock is about to pack. Each link names its record by a hash
   of the content, so a record always is the one its link asks for. The records of the live sounds are in
   RAM; only one that is not found there is read from its cell. Every copied record is hashed again, so no lock is needed. A record
   that is on no cell either was lost before: its link travels alone, as on this DN2 itself.
3. It counts the bytes, asks the heap for one block of that size, and writes the records, the live inserts, send page 2, tuning,
   PERFORM and the sample list. Our section is written until two passes agree, so an edit in between is not half in it.
4. It writes the mark, packs the image as stock does, takes the mark out again, and puts the trailer behind the packed image. The
   sender states the new length by itself. The links are walked once more: if they moved meanwhile, all is made again, three times
   at most.

**The working image runs behind the live project.** GET sends `0x405CE96C`, and stock does not write a change into it at once
[read, and run in the emulator]:

- Every object of a project (sound, kit, pattern, track, song, the whole project) has its place in that image. A single value of a sound
  is written there by the edit itself. Every other change posts a job (`0x400F25F8`) that saves the object into its place. The jobs run in
  their order in one worker task of priority 2. Overbridge's tasks have 5 and 4, the UI 6. There is no timer, and a pattern change
  plays no part.
- A recall unpacks into a block of its own and makes that live. **Nobody writes an old value**: the working image simply still is the
  project before, until the worker comes to it. State 2 goes to the host right after the load, before the first job ran.
- **A recall posts 4,651 jobs** [measured in the emulator, queue order]: the whole project (three jobs: the first two and a later
  one), then each kit, pattern, track, song. Every one of them still waits when state 2 goes out. The first writes nothing that matters
  (3,324 instructions), the second writes the whole image (19.3 M); after it only stock's random id differs. The others write the same
  bytes again. The whole row is about 100 M instructions [estimate from the first two of each kind].
- A value of **our records** (routes, ENV2, depths) writes nothing into the image by itself. Its setter then announces the sound to stock
  [read: `wish_put`'s rule], which posts the job that writes the new link.
- On the DN2 [measured]: the image's id (at +24, written first) changed at the second of state 2, a value 88 % further on a second later. So
  one whole image takes the worker about a second there, in a nearly empty project. An unsaved knob edit arrived in under a second.
- **A host that asks without a pause gets the old project.** Three GETs back to back after state 2 all held the old value, the last one 6 s
  after it: their tasks come before the worker, so there is no upper limit. The lag is the worker's work plus all the time that tasks
  above it take.
- A SAVE is not touched by this: stock saves the live project into the slot's own image, never the working one.

So our GET would send the old image with the new inserts, tuning and PERFORM. **It makes the image current itself:**

- When the worker's queue is not empty, or one of our records changed since the last time (`wish_edits`), GET first saves the live project
  into the working image, with the same routine as the worker's whole-image job (`0x400E15F8`). Then it walks the links and packs.
  The jobs left write the same bytes again. So no host gets a mixed image, however soon or often it asks.
- It costs 19.3 M instructions [measured], about a second on the DN2 [inferred from the worker's second there]. With no job waiting
  and nothing edited, nothing is added.
- A record edited while GET copies the records goes out as it was before the edit, link and record alike. If the old one is nowhere any
  more, all is made again, three times at most [run in the emulator].
- The worker can be held up in the middle of a save with our records' table taken. GET then gives it time with +Drive reads until the
  table is free. Overbridge's tasks have 32 KB of stack, the worker runs the same routine in 16 KB [read].

No trailer is sent, the mark says so and the screen too, when a block is refused, the +Drive does not answer, a LOAD is
still under way after the wait, the list keeps changing, or image and trailer together pass 1,990,000 B (the receiver's measured limit of section 7,
with room).

Checked in the emulator, case `get` [measured]: the trailer is byte for byte the one a Python script makes from the same
+Drive; the same again with the records on the +Drive alone; each of its allocations refused in turn; a read error; a LOAD
under way; a project too large. Stock's working image and the records table stay as they were, and our code writes only its own
blocks, the mark, stock's vector, its stack and its state. The deepest stack our code wrote to is 516 B.

The trailer is stored unpacked, because the sender packs everything again. That costs about 2 % more code run than the
image's own packing for the realistic model and 62 % for the worst case [measured as code bytes run: 2.5 M and 73 M against
118 M]. Time on the DN2 is not measured. The USB watchdog (50 ms) only runs while a reply waits for the host, so building
the trailer before the reply does not trip it [read, not run].

### What happens at SET

Built: `csrc/recall/set.c`, `pool.c`; the question of section 5 in `ask.c`, the filing for a power-off in `unsaved.c`.

1. Our code takes the place of the unpacker's call at `0x400D70BA`. It walks the block sizes to the frame's end mark and gives
   stock that frame alone. **Without this cut, stock would refuse the recall on our firmware too.**
2. Once the image is unpacked, what lies behind the frame is checked whole: form, version, both CRCs, the mark in the image, every
   record's hash, every value of Wishes' section. Only then it is copied into a block of our own. One failed check, and nothing of it
   is used. The mark is cleared in the unpacked image: a later save must not promise a trailer. A whole trailer of a song that this
   firmware does not support is asked about first (section 5).
3. Our code also takes the place of the load's call at `0x400D70FA`. Stock makes each sound, kit, pattern, song and the settings live
   there, and `load_held` (`csrc/wishes/table.c`) then asks the trailer first for the link's record. So every record is live when
   stock's load returns, and stock's write of slot 128 right after it already finds them.
4. From before the load until the next UI pass, the polls of inserts, tuning, PERFORM and the sample lists hold still. That UI pass
   files the old project's last changes under the old project (also an edit under two seconds old), then makes the recalled values
   live. A SAVE in between is filed after it, with the recalled values.
5. The sample list becomes the live pool's. The frames do not travel, so each slot takes the first of these: the very sample, when
   a list of this DN2 still names it with the same sum; the same sample from the +Drive library (its sum, frames and format), copied
   into the pool as a library sample that had given its room away is; else the slot stays as it is, and the screen counts it.
6. Sections of other firmwares are kept in RAM for the next GET, until a LOAD, a NEW or another recall.
7. A second SET waits for the first one's UI pass, up to about 20 seconds.

| the screen says | when |
|---|---|
| nothing | the trailer was whole and every sample is here; or the image has neither mark nor trailer; or its mark says that the project had nothing of ours (then inserts, send page 2, tuning, PERFORM and the sample list go to a NEW project's) |
| `RECALL DATA MISSING` | the mark promises a trailer, or says that GET could not make it, and none came |
| `RECALL DATA DAMAGED` | a check failed |
| `RECALL DATA TOO NEW` | a later version of the format |
| `RECALL DATA UNKNOWN` | something else lies behind the image |
| `RECALL DATA MISMATCH` | a whole trailer of another image |
| `RECALL: NO MEMORY` | a block was refused; the image is recalled as stock does |
| `PART NOT SUPPORTED` | after a YES: a section of another firmware says it must be understood; the rest is recalled |
| `PART NOT FILED` | live, but gone after a power-off without a SAVE: other firmwares' sections over 512 KB, or the +Drive did not take the tuning, PERFORM and the sections |
| `n SAMPLES MISSING` | n slots' samples are not on this DN2 |
| `SAMPLES NOT RECALLED` | no memory for the sample list; the rest is recalled |
| `RECALL BUSY, AGAIN` | the recall before did not finish in time, or stock did not take the kept song within 10 s after a YES; nothing is loaded |

### Wide machines (2026-12-18)

A lamp's machine plays on a type number, 64 to 95, that each DN2 gives out at power-on in the order of its lamps
([wide-types-adoption.md](../dsp-load/wide-types-adoption.md), section 5). The same machine has another number on another DN2, so **neither
the image nor the trailer ever holds one**: the sound's stored byte and its record name the lamp and the machine, as after a SAVE.

- At GET nothing is added. At SET `load_held` finds each record in the trailer, so each sound is on this DN2's own number when stock's load
  returns, before any note can sound it.
- **On a DN2 without the lamp** the recall goes through without a question, as a project's LOAD does. The sound waits, silent, with its
  record; the next GET, SAVE and power-off keep it; with the lamp in again it plays.
- The missing-lamp dialog (`csrc/msel/lmiss.c`) opened only after a LOAD, because a recall moves none of the LOAD counters. It
  now opens after a recall too, once the recall's own message (`n SAMPLES MISSING`) is gone. Its NO loads the project that was live
  before, from its slot. After a recall that is the same open question as a NO in section 5: whether Elektron's plugin then keeps
  the other project at the next Live save.

Checked in the emulator with two lamp machines, three sounds (two kits, the pool) and another firmware's machine
(`scripts/emu_recall_wide.py`): GET, a SET where the numbers are the other way round, a NEW project, and a DN2 without the lamps,
where the dialog shows the same lines as after a LOAD of that project.

### A power-off without a SAVE

The plugin recalls and never SAVEs, so a recalled project in no slot is the normal case. Built: `csrc/recall/unsaved.c`. **Nothing is
written into a project slot** [run in the emulator: every +Drive write of a recall listed, none in a slot's file or record].

| what | where it is kept for "the project in no slot" | written |
|---|---|---|
| the project itself | stock's slot 128, as on stock | by stock's worker, about a second after state 2 |
| inserts, send page 2 | `DN2I` record 128, as before; now with the project's id | in the UI pass after the load |
| sample list | `DN2K` list 128, as before | the same pass |
| tuning, PERFORM | new: `DN2R` at `0x5EF200`, two copies of one sector | the same pass |
| other firmwares' sections | new: `DN2R`, two places of 512 KB behind the header | just before that header |
| every sound's, kit's, pattern's and song's record | its cell, found by its hash, as at a SAVE | 8 a pass, in the passes after it |

- **Which project a record is for** is told by the random id that stock draws at every LOAD, NEW and recall. Stock keeps it in the image
  (+24), so it comes back with the project. After a power-off `DN2R` and the inserts' record are used only when the id is the same.
  The slot byte cannot tell it: stock dumps it with the image when the power fails (`docs/research/storage/poweron-restore.md`), but a
  recall or a LOAD changes the byte at once and the image about a second later. A cut in between brings the project before back with
  the new one's slot byte [read].
- **The cost of a recall**: one sector for the header, one for the inserts, the sample list as before, the other sections rounded up to
  sectors, and for each record not yet on this +Drive one read and one write of a sector. One that is there costs the read alone. In the
  test project: 1 + 1 sectors, 196 for 100 KB of sections, 14 cells [measured in the emulator, calls and sectors]. Later one sector,
  two seconds after the last tuning or PERFORM edit. At power-on two reads. Nothing in the audio interrupt.
- **If the power goes in the middle** [run in the emulator, at each interesting write, whole and half written]: before stock's worker has
  saved the image, the project before the recall comes back, in no slot: its records and inserts are there, also unsaved edits of them, its
  tuning and PERFORM are those of a project without a record, and nothing of the recalled one is in it. Its own slot is untouched, so a
  LOAD brings all of it back. After it, the recalled project comes back; what was not written yet is at its default (inserts off, 12-TET,
  PERFORM empty), never another project's. All of ours is written in the first passes after the load, the worker needs about a second
  [measured on the DN2], so the second case should be rare [inferred].
- **Limits.** Sections of other firmwares over 512 KB stay only until the power goes; the screen says `PART NOT FILED`. After a SAVE
  into a slot they last while that project is the live one, not over a later LOAD of the slot: no slot has a place for them. A NEW project
  that was never saved still loses its tuning and PERFORM at a power-off, as before.

ERASE MOD DATA takes the area with the rest (region `RCL`).

**Samples that come from the library** are silent until they are copied, and the box says `SAMPLES COMING BACK`. A SAVE or a second recall
meanwhile keeps the sum that their frames must meet (`smp_pl_list_sum`), so a slot never plays another sample's frames.

**What a host may ignore when it compares an image it sent with one it reads back.** Compare fields, never a count of bytes. The image
is the same when nothing differs but these:

| where in the unpacked image | why it differs |
|---|---|
| bytes 24..27 | the project's id, drawn anew at each LOAD, NEW and recall; never compare it |
| the sixteen sounds of each of the 129 kits (kit k at 11,403,776 + 10,752 k, sound t at + 60 + 359 t) and the 128 pool sounds (12,790,788 + 359 n): the seven words at + 36, 44, 52, 60, 68, 76, 84 | the link to our record. Ours writes it at stock's next save of that kit. Allowed: **all seven zero in the image sent, and the first one 0x5701 in the image read back**. Both there and not equal: the sound's record is another one, a real difference |
| the u16 at + 5,808 of every kit | a value of stock's own that its loader does not read: it loads this place into another word than the one its saver takes it from. Any value |
| settings (12,836,864) + 558..573 | our mark, only in an image straight from a GET |

The trailer is the better comparison for our own data: two trailers of the same project have the same records and parts. The trailer is
tied to the packed frame it came with and the mark to the trailer, neither to a later state of the image, so none of these differences
breaks a check.

Where this comes from [measured on the DN2 on 2026-12-18, then run in the emulator: the same 208 and 128 bytes, the same link
bytes `5701 bbae e49e 51cf 5ea0 0010 e196` as the DN2's T2. In the emulator kit 0's word changed too, so 337 bytes]: a NEW project that nobody saved has sounds without a
record. The first UI pass after a load gives each sound of the playing kit one (`mxa_convert`: the LFO depths, 16 B), and the next save of the kit writes the link. The kit word [read, and run]: stock's
save table (`0x401FD160`) sends 25 live words to this one place, the last one wins, and the load table (`0x401FD278`) gives the place to
the first of them. So a NEW project's default (0x4000) stays in the image until the project has been loaded from an image once (a
power-on, a recall) and is saved again: 0. Both groups are harmless: the first is ours and gives each sound the value it had, the second is never read.

**A NEW project sends its records too, without a SAVE or a LOAD** [run in the emulator, case `new`]: a route set on T1 of a NEW project,
GET, SET on a DN2 that has none of its cells: the route is back, its depth too. GET saves the live project into the image first, so
the links are there. (The plugin test build f52b9355 did not do that yet, which is why its image had zeros.)

**A fault found on the way, also in v1.0.0 and v1.1.0** [their code read; run in the emulator on this branch; not looked for on the DN2]: a project with a value on
the send pages' second page lost its samples' load. Those twelve words lie in the pool's first page, and the link sent them again as soon as a
load's page was out, before the DSP's check of it. The check failed seven times and the load was given up. They now wait for the
check (`block_over` in `csrc/sampler/link.c`). Nothing changed in the audio interrupt.

## 4. A Multitone format (draft text, nothing edited there)

**Recommended: a Multitone format, not a Wishes extension.** Every member firmware has the same problem, its records
share the same cells, and a firmware must keep what another one wrote. A Wishes-only block would be lost when the song
passes through another member. The cost is one more common text to agree on. Stage 1 can join later.

> ### The recall trailer (format `MTRL`, owner the kernel)
>
> A member firmware that answers Overbridge's GET `20 1d` appends one LZ4 skippable frame to the packed image: magic
> 0x184D2A57 and a u32 size, both little-endian. Everything inside is big-endian.
>
> | offset | size | field |
> |---|---|---|
> | 0 | 4 | `MTRL` |
> | 4 | 1 | container version, 1 |
> | 5 | 1 | flags, 0 |
> | 6 | 2 | number of sections |
> | 8 | 4 | length of everything after this header |
> | 12 | 4 | CRC-32 of the packed image frame before the trailer: the trailer belongs to this image |
> | 16 | 4 | CRC-32 of everything after this header |
>
> Then the sections, numbers ascending: firmware number u16 (`registry/firmwares.txt`), flags u16 (bit 15: must
> understand), length u32, data.
>
> **Section 1, the kernel's**, is common to all: the project stamp (length u16, then the kernel's section of the project
> settings' record as it is), the number of records u16, then every record that a link in the image names, by content,
> each once: kind u8 (the item the link sits in), spelling u8 (the link's version), length u16, h0 u32, h1 u32, record (the
> fields of a cell, `envelope.md` 4). A record holds every firmware's section already.
> **A section from 2 up** holds what that firmware keeps for a project outside the items. Only that firmware defines it.
>
> **The mark**, 16 B at 558..573 of the project settings in the image: `MTRL`, version 1, flags (bit 0: a trailer follows;
> bit 1: it could not be made), u16 0, the CRC-32 of the trailer's sections (its header's offset 16; 0 without a trailer), the
> CRC-32 of these 12 bytes. The mark lies inside the image that is packed, so it cannot name the header's CRC of the
> packed image.
>
> A later container version keeps these 20 bytes and their checks, so a reader can tell a newer trailer from a damaged one.
>
> Rules:
> 1. A firmware keeps every section it does not know, byte for byte, and gives it back at its next GET, until another
>    project is loaded.
> 2. Its own section is missing: its project-wide data stays as it is. That is no error.
> 3. A trailer that fails a check is not used at all. The image is loaded as stock does, and the screen says so.
> 4. No trailer and no mark is a normal image.
> 5. A firmware never passes stock's unpacker anything behind the image's frame.
> 6. A trailer that does not fit in memory is left out, the mark says so, and the screen says so.
> 7. Whether to ask before the load follows `data-rule.md` 5.1, with the stamp in section 1.
> 8. A host sees support in INFO (7D 03 command 1), word 12 **bit 6** (value 64), RECALL: "GET's answer carries the trailer, SET
>    takes it". A member sets it in its own answer. No protocol number changes; an older host ignores the bit. A host that sends to a DN2
>    without it cuts the trailer off.
> 9. A song that is not supported (`data-rule.md` 5.1 with the stamp of section 1, or a section with bit 15 that the firmware does not
>    know) is not loaded before the player has said yes on the device. Until then the host's session stays in state 11; after a no the
>    device sends stock's own cancel, states 3 and 1.

INFO word 12 today: bits 0..5 (31 and 32 of `RX_CAPS`, `guestrx.c`); bit 6 is free in the registry, in the kit and in every branch
[read, 2026-12-18]. The change belongs to the Multitone repository: in `guestrx.c` the two guest lines of `RX_CAPS` get `| 64u`
for a member that has the trailer. **Stage 1 needs no change**: its own line stays, it answers without the bit, which is true.

Registry lines (draft): `DN2R | 3 | 0x5EF200..0x5EFA01 | a recalled project in no slot (Wishes docs/design/system/recall-records.md)`,
after `OVSS` (the order is the ERASE kept bit), and `MTRL | kernel | none (Overbridge project image: settings 558..573, and behind the packed image) | the
recall trailer and its mark`. The range 558..1,023 is not claimed today [read].

Rule 1 costs little: unknown parts of items are in the records, which are kept anyway. Only another firmware's
project-wide section needs RAM.

**Wishes' section (3)** is made of parts, tags ascending: tag u16, length u32, data. A part that is missing leaves what the DN2 has;
an unknown one is passed over.

| tag | part | bytes |
|---|---|---|
| 1 | inserts: 16 tracks x 2 slots x (type, MIX, K1..K6), as `csrc/inserts/store.c` keeps them | 256 |
| 2 | send page 2: sixteen values | 16 |
| 3 | tuning: tuning, root, the tracks u16, then 8 user tunings x 12 tenths of a cent s16 | 196 |
| 4 | PERFORM: the muted macros, then 8 macros x (name 8, BIPOLAR, value, 5 x (track, slot, depth)) | 201 |
| 5 | the sample list's folder names, 32 B each | 32 a folder |
| 6 | the sample list, one entry for each slot in use | 72 a slot, 12 a slice |

A slot's entry: slot u16 (bank x 128 + place), slices u8, folder u8 (255 none), address, frames, rate (a float's bits) and format
word as four u32, the loader's sum of the frames u32 (0 not known), the library sample's adler-32 u32 (0 none), the short name
(8 B), the long name (36 B), then each slice's start, end and loop u32. The frames themselves do not travel.

Written and read by `csrc/recall/mtrl.c` on the DN2 and by `dnfw.recall.trailer` on a host (`python -m dnfw.recall.trailer FILE` says
what is behind a packed image). `test/test_recall_trailer.py` compares the two, with every cut and every changed byte.

**Stage 1 (stock 1.12 under Multitone): later.** Its kernel chunk has no room: 16 B left by its own comment, about 40 B by
the Multitone session's count. Whether its debug chunk has room is not measured. Until then a song with a trailer does
not open there, as on stock. Nothing is lost, since the computer still has the song's state, unless the plugin saves the
DN2's other project over it.

## 5. The popup for a song that is not supported

On firmware that knows the trailer, the DN2 asks before anything is loaded:

    MADE WITH WISHES 2.1
    LOAD IT? Y/N

Built: `csrc/recall/ask.c`. The first line is `PART NOT SUPPORTED` when only another firmware's section is the reason. The
User asked for a popup like the one for opening such a project; these words are overcarpet's. `OPEN READ-ONLY?` does
not fit, since a recalled project has no slot to protect. A supported song loads without a question, on another DN2 too.

**(1) The image is held while the window waits, as its packed bytes.** The trailer is at the end, so the whole message arrives before it
can be read. Our stub then copies the packed message (250 KB for the test project [measured]) and returns "nothing unpacked". Stock
frees its 16 MiB block and takes its own refusal path. If the copy gets no memory: no load, the screen says `RECALL: NO MEMORY`, the host
gets the cancel.

**(2) What the host sees** [run in the emulator]:

| moment | stock | with the window |
|---|---|---|
| before SET | the host sends `50 0b`: session state 11, pushed back as `30 2b` with value 11 | the same |
| loaded | no reply to SET itself; the push `30 2b` with value **2** | the same, after YES |
| refused (bad image) | **nothing**; the state stays 11 | - |
| the window waits | - | nothing; the state stays 11, as during a long load |
| NO | - | value 3, then 1: what stock's own CANCEL RECALL sends (`0x40133E20`) |

Stock pushes value 2 even when its loader reports a failure, because SET ignores the result. Value 2 only goes out after
a YES, so NO cannot look like a success to a host that waits for it. **Only a capture can show** how long Elektron's
plugin waits in state 11, what it does at 3 and 1, and whether it saves the DN2's other project over the song after a NO.
Our own app reads the state from the new op of section 6: waiting, yes, no.

Stock also has its own question, sent by the host before the data (state 8: USE PLUGIN STATE, ACCEPT RECALL, ACCEPT NEW
RECALL, CANCEL RECALL). It cannot say what the song was made with, so it does not replace ours.

**(3) The load after YES runs where stock runs it.** The UI pass puts a message of our own into stock's queue (`0x44624648`): the head
of a SET and 8 bytes, a magic and the question's number. Stock's message task takes it like one from the host; our stub
knows it and gives stock's unpacker the kept message instead. So the unpacking, the load and state 2 are stock's, in stock's task. Stock
frees only its own 32 buffers, so the static message is safe [read]. The check is `mt_compatible` (`csrc/mtdata/stamp.c`) on the
trailer's stamp, the line `mt_slot_line`, the window stock's `ConfirmWindow` as for a slot (`slotchk112.c`).

**(4) While the window waits** [run in the emulator, with the DN2's project compared byte for byte]:

| what happens | the DN2 | the host |
|---|---|---|
| nothing, 300 UI passes; and 200 M instructions with stock's own tasks | the window stays, its project plays on | hears nothing, state 11 |
| NO | project untouched, the copy is freed | 3, then 1 |
| YES | the song is loaded, every record and value live | 2 |
| the host cancels (`50 03`) | the window closes by itself, project untouched | 3, then 1, by stock |
| YES or NO after that | does nothing | nothing |
| a second SET of a song that is not supported | its own window takes the first one's place; only its answer counts | state 11 |
| a second SET of a supported song | loads at once, the window closes | 2 |
| a GET | the DN2's own project goes out, the window closes | the answer |
| a LOAD or NEW on the DN2 | it stands, the window closes | 3, then 1 |

**The risk that is left** [inferred]: after a NO the DN2 still has its other project, and Elektron's plugin fetches the DN2's project at
each Live save (section 7). So the next Live save would store that other project in the song, over the state that was not loaded. The
firmware cannot stop it: the GET of a Live save looks like any other. Whether the plugin really does so after states 3 and 1 is what
the capture in section 7 shows.

On stock, 1.1.0 and 1.1.1 no popup is possible on the DN2; only our own app can ask there.

## 6. What a host can see

Built: `csrc/recall/host.c`. For our own app; Elektron's plugin reads none of it.

**Capability.** BUILDINFO (33), the u32 at offset 8, **bit 15** (0x8000), RECALL: "our records travel with the image: GET sends the
trailer, SET takes it". The length does not change, and it answers with REMOTE CONTROL off. INFO (7D 03 command 1) word 12
**bit 6** says the same for any Multitone member (section 4; not in the kit yet, so today only bit 15 says it).

**90 op 3 RECALL**: no arguments; firmware without it answers status 2, as it does to every op it does not know; more bytes: status 2.
28 bytes, big-endian, each field whole by itself. It changes nothing and does not count as a host's activity.

| at | type | field |
|---|---|---|
| 0 | u8 | version of this answer, 1. A later one only gets longer |
| 1 | u8 | 3, the op |
| 2 | u8 | bit 0: stock's "changed since the last save"; bit 1: a recall is being made live; bit 2: the project is in no slot |
| 3 | u8 | the question of section 5: 0 none since power-on, 1 waits for an answer, 2 YES, 3 NO, 4 closed without one |
| 4 | u8 | the last recall: 0 an image without mark and trailer (or none yet), 1 whole, 2 the mark says there was nothing of ours, 3 data missing, 4 damaged, 5 too new, 6 unknown data behind the image, 7 another image's, 8 no memory |
| 5 | u8 | the last GET: 0 trailer sent (or no GET yet), 1 nothing of ours to send, 2 a LOAD was under way, 3 no memory, 4 too large, 5 the +Drive did not answer, 6 the project kept changing |
| 6 | u16 | samples of that recall that are not on this DN2; 0xFFFF: no memory for the list |
| 8 | u32 | edits of what lies beside the image: inserts, send page 2, tuning, PERFORM, sample list. It only says "changed"; a LOAD may move it too |
| 12 | u32 | edits of the linked records (`wish_edits`); a load moves it too |
| 16 | u32 | the project's id: new at every LOAD, NEW and recall |
| 20 | u32 | recalls loaded since power-on |
| 24 | u8 | the missing-lamp box of the recall counted at 20: 0 no box, 1 not known yet, 2 open, waits for an answer, 3 YES, 4 NO, 5 closed without an answer (a LOAD came) |
| 25 | u8 | what NO does (with 2) or did (with 4) about the project that was live before: 0 nothing, the recalled project stays, 1 loads it again (with 4: under way), 2 has loaded it again, 3 stock's LOAD of it failed |
| 26 | u8 | the genies that box names, 255 at most; 0 without a box |
| 27 | u8 | 0 |

A host sees that its SET is done when the recalls count has moved and bit 1 is clear. State 2 comes before that: our values are live in
the UI pass after it.

**Bytes 24 to 27 (2026-12-18), LAMPS MISSING after a recall.** A NO there can load the project that was open before, so a host that
copies the project at its next save would store the wrong one.

- **How a host knows that a build has them: the answer is 28 bytes long.** Builds before it answer 24, the same first 24. The version
  stays 1 and there is no new capability bit.
- **They are always about the recall counted at 20,** never about a LOAD's box. The moment the count moves, 24 says 1.
- **When the recall is settled:** the count has moved, bit 1 of byte 2 is clear, and 24 is not 1. State 1 lasts at least half a second, and
  as long as the recall's own message ("2 SAMPLES MISSING"), records still being read (6 s at most for both) or a stock window on the screen.
- **When the project is no longer the recalled one:** 24 is 4 with 25 not 0, or 24 is 5. With 24 = 2 nobody has answered yet: a copy made now
  is the recalled project, but a NO can still come.
- After 3, 0, or 4 with 25 = 0 the recalled project stays until somebody loads another one. The id at 16 shows that: new at every LOAD and NEW.

| case | 24 | 25 |
|---|---|---|
| every lamp is in | 1, then 0 | 0 |
| a lamp is missing, a saved project was open before | 1, then 2 | 1 |
| .. NO | 4 | 1, then 2 when stock has loaded it. 0 if its slot is no longer on the +Drive, 3 if stock's LOAD fails (either project can be live) |
| a lamp is missing, the project before was in no slot (also: an earlier recall) | 1, then 2 | 0 |
| .. NO | 4 | 0 |
| YES | 3 | 0 |
| a normal LOAD, its box, YES or NO there | stays what the last recall left; 0 before any recall | stays |
| a LOAD while the recall's box is open or not known yet | 5 | 0 |
| the next recall while the box is open | 1 for the new count; the old box is gone without an answer, the new recall gets its own | 0 |
| a song that is not supported comes while the box is open (section 5) | 2, the box is back after that window. Byte 3 is that song's question. Its YES is the next recall | stays |
| the host goes away while the box is open | 2; the box waits on, and the next host reads the same | stays |

**Measured on the DN2, 18 to 19 December 2026** (test build c4, `b785eb9c`, no lamps installed; by the app session and its plugin in Live,
not Elektron's). Seven recalls, each read back as sent. Bytes 24, 25, 26 of op 3:

| case | when the count moved | then | NO | YES |
|---|---|---|---|---|
| the project misses nothing | - | 0, 0, 0 | - | - |
| a lamp is missing, an unsaved project was open before | 1, 0, 0 | 2, 0, 1 after about 1.3 s | 4, 0, 1: the recalled project stays | 3, 0, 1 |
| a lamp is missing, a saved project was open before | - | 2, 1, 1 | 4, 1, 1, then 4, 2, 1 after about 8 s: the saved project is loaded again, only its id differs | 3, 0, 1 |

"-": not reported. The box of the saved project itself, after it was loaded again, did not change the bytes. Not seen on the DN2: byte 24 = 5
(it ran in the emulator, part `box`) and byte 25 = 3 (stock's LOAD fails). That one is in the gate step `lmiss` since 2026-12-19 [measured in the emulator]: the project before is
one whose SAVE was cut off after 64 KiB. Stock lists its slot as saved, because it looks at the header only, and its LOAD refuses the image,
which has no end mark. The host reads 4, 3, 1; no LOAD is counted; the recalled project stays live with its id, its name and its sounds' machines; the UI goes on,
and the next recall counts from new.

### The kit answer's unused bytes

Overbridge's GET of the kit (`20 0e`, 10,752 B) holds changing leftovers after a recall, some of them code addresses. **Stock 1.12 does the
same** [measured in the emulator, 2026-12-18, the host's messages through stock's own message task]. The cause [read]: the handler
(`0x400D603A`) makes the answer on its task's stack, in a buffer that it never clears, and stock's saver (`0x400DDFA8`) leaves 701 of the
10,752 bytes as they were: 337 behind the end mark (10,415 to 10,751), the others in and between the sounds and the MIDI tracks.

| answer | stock 1.12 | 2.0 build |
|---|---|---|
| bytes the saver never writes | 701 | 687 (our kit link fills 14) |
| before any recall: not 0 | 0 | 0 |
| after a recall: not 0 | 256, with 19 words that are addresses in stock's code | 240, with 20 |
| the next GET of the kit | the same bytes | the same bytes |
| after a second recall: changed | 44 | 57 |
| changed bytes that the saver did write | 0 | 0 |

So nothing is changed here. A host compares kits without those bytes. The project's image (`20 1d`) has none of this: it is not made on a stack.

**What makes Elektron's plugin fetch a new image after an insert or tuning edit?** It cannot be told from the firmware.
Stock has a modified byte (`0x405CE89A`), set by a listener on the project object, but nothing pushes it to the computer,
and there is no "project changed" push [read]. Our insert, tuning and sample list edits leave that byte clear, and
stock's setter (`0x4003EBE2`) sets it [measured, case f]. Our edits could call it. The side effect would be stock's
unsaved-changes question at LOAD and NEW, its only reader. Not proposed unless the capture shows that it helps.

## 7. The plugin check

Not knowable from the firmware: whether Elektron's plugin gives back what it got, byte for byte. **It does** [measured on the DN2,
2026-12-18: test build f52b9355, Live 12.4.17, Elektron's plugin 2.26.10]:

| | 22,336 B of trailer | 1,219,584 B |
|---|---|---|
| GET | 30,232 B on the wire | 10 s, 1,269 pieces, 1,227,829 B on the wire |
| the Live set | holds the image's frame and the trailer whole | the same |
| SET until state 2 | 9.8 s | 13.1 s |
| the screen | `WHOLE 22336 B` | `WHOLE 1219584 B` |
| the changed value | back | back |

- The inner layer that the plugin sends is byte-identical to the one it fetched (small case).
- It fetches when it is enabled and at each Live save (sync on save). It sent no GET by itself in the minute after state 2. So only a Live save
  within about a second of state 2 could have stored the old value (not tried). The real GET is safe there too (section 3).
- With audio streaming through our own plugin in Live (small case): SET to state 2 took 10.4 s, 6.5 s without audio [measured on the DN2,
  2026-12-18].
- Not known: what it does after a NO (states 3 and 1), and how long it waits for state 2. 13.1 s was accepted.

### The capture that is left: Elektron's plugin after a NO, and how long it waits

With **stock 1.12** on the DN2, Elektron's plugin in Live, and the USB capture of the first stock round. Nothing of ours is needed: stock's
own CANCEL RECALL sends the same two states as our NO (`0x40133E20`). Use a throwaway project and a throwaway Live set. A recall replaces the
live project, so the User says yes first. About ten minutes.

| step | who | does | look for |
|---|---|---|---|
| 1 | User | saves project ONE on the DN2, with T1's LFO1 SPD at 10; opens a new set, plugin on, sync on save on; saves the set as `cancel-test`, closes it | - |
| 2 | User | LOADs another project TWO on the DN2 (another name, SPD 90) | - |
| 3 | Claude | starts the capture | - |
| 4 | User | opens `cancel-test`; in the plugin's window picks nothing yet | the DN2's own screen: `USE PLUGIN STATE`, `CANCEL RECALL` and the two ACCEPT lines (state 8) |
| 5 | User | on the **DN2**, picks `CANCEL RECALL` | **A:** what the plugin sends after `30 2b` 3 and 1, what its window says, whether it shows the DN2 as connected |
| 6 | User | waits a minute, touches nothing | **B:** does it send a GET (`20 1d`) or ask again by itself? |
| 7 | User | saves the set in Live | **C, the one that matters:** does a GET go out, and whose image is in the answer: name TWO? |
| 8 | User | closes the set without saving, opens it again, picks Plugin State | **D:** SPD 10 and the name ONE are back: the song kept its state. SPD 90 or TWO: the Live save has overwritten it |
| 9 | User | changes the DN2 to TWO, opens `cancel-test` again, and pulls the USB cable **between** `50 0b` and state 2 (during the transfer), after a minute plugs it in | **E:** after how long does the plugin give up, and what does it say? If it waits the whole minute, the answer is "more than 60 s" |
| 10 | Claude | stops the capture and reads A to E from it | - |

**One difference stays.** Stock's cancel comes in state 8, before any data; our NO comes in state 11, after the whole SET. The plugin may
treat them differently [not known]. So C and D are repeated once with a Wishes test build and our own window, before 2.0 ships. That
needs a song with another firmware's stamp: `song()` in `scripts/emu_recall_ask.py` makes the inner layer from any GET answer.

If step 4 shows no question on the DN2, the plugin was first: close the set, change SPD on the DN2, open it again.

What the answers decide: if C has no GET, or D shows ONE, a NO is safe for the song and nothing changes. If the save stores TWO, the
window should say so, and the User decides the words. If E is shorter than a player needs to read the window (under about 30 s), the
plugin gives up while the window is open; our window then closes when the plugin sends its cancel, and stays open if it sends
nothing: a late YES then still loads the song into the DN2, but the plugin does not know it.

**What the stock capture showed** (measured by overcarpet, 2026-12-18: Live 12.4.17, Elektron's plugin 2.26.10, stock 1.12, a
nearly empty project, one save and one recall):

- The plugin unpacks the **outer** LZ4 frame and packs it again itself (7,603 B in, 7,539 B out). The **inner** layer comes back
  byte-identical (73,141 B, same sha256), and the Live set stores exactly that inner layer with its length in front. So the
  trailer belongs in the inner layer, behind the image's frame. The test build's GET puts it there: it adds it to the packed
  image, and stock's sender makes the outer layer afterwards.
- Copy: `50 04` + id, `20 2c`, `50 0c`, GET. At a Live save with sync on: `50 0c` + id, GET. About 2.2 s; Live writes its file
  only after that. No fetch by itself for a minute after a knob change in the plugin.
- Reopening with the DN2 and the song different: `50 07` + id (state 8), then the plugin's own window, Plugin State / Device
  State / Cancel, kept for 49 s without giving up. Plugin State: `50 04` + id (state 6), `20 2c`, `50 0b` (state 11), SET at once.
  State 2 came 4.9 s after the SET.
- Not shown by this capture, and answered by the test build above: that the plugin accepts bytes behind the image's frame, and a much larger
  inner layer.
- Not tried: a panel change, cancel on the DN2, how long the plugin waits for state 2, Device State, equal states.

**A. The test build** (commit f52b9355, `csrc/recalltest/recalltest.c`). It has done its job: its code left the branch when the real GET and
SET took its place, so building it again needs that commit. Nothing of ours is restored; every recall loads as stock does.

- GET appends a skippable frame of 22,336 B (magic `RTST`, so that no real firmware takes it for `MTRL`): its length, the
  CRC-32 of the packed image, the CRC-32 of the pattern, and the pattern in lines of 16 B. Each line starts with its own
  offset (a cut or a shift shows) and goes on with three words made from the line's number (a changed byte shows). It also puts
  a 16 B mark in the image's free settings bytes. Stock's working image is put back at once.
- The worst case, without a rebuild: 1,219,584 B while a pattern of bank H is the active one at GET.
- SET looks at what came behind the image's frame, gives stock the image's frame alone, and says the result in our message box.
  A result stays 2 minutes and comes back if another window covers it.

| on the DN2 | meaning |
|---|---|
| `SENT 22336 B` (3 s) | GET sent the trailer (`SENT 1219584 B`: the large one) |
| `WHOLE 22336 B` | **yes**: the plugin carries it |
| `DAMAGED 21336 B` (the length received) | no: cut, shifted or changed |
| `MISSING 0 B, MARK OK` | no: the plugin packs the image again. Use the fallback |
| `MISSING 0 B, NO MARK` | no: the plugin rebuilds the image, or the set was saved without this build |
| `IMAGE BYTES CHANGED` | the trailer is whole, the image in front of it is not the one that was sent |
| `IMAGE CUT, NO RECALL`, `IMAGE BAD, NO RECALL` | the image itself did not come back whole; stock loads nothing |
| `NOT SENT: NO MEMORY` | GET found no memory for the trailer and sent stock's answer |
| no line, project unchanged | no: the plugin refused the answer, or never sent it. The capture shows which |

Its check is case t of `scripts/emu_recall.py`, which needs a build of that commit.

Steps: a throwaway project, a DAW set with Elektron's plugin, save, close; change something on the DN2; open the set. Record
the USB traffic as in overcarpet's capture guide. The recall **replaces the live project**, and a software restart loses it
as well, so this needs the User's own yes.

**The test build on the DN2 with our own app** (2026-12-18, build f52b9355) [measured]. The app's GET and recall, not Elektron's plugin:

| | 22,336 B of trailer | 1,219,584 B |
|---|---|---|
| GET | 3.1 s, 31,886 B on the wire | 7.3 s, 1,228,153 B on the wire, inner layer 1,293,364 B |
| SET until state 2 | 6.5 s | 8.3 s |
| the screen | `WHOLE 22336 B` | `WHOLE 1219584 B` |
| the changed value (T1's LFO SPD) | back | back; the image read back later equal but for stock's random id |

The read-back straight after state 2 still held the old value: section 3, "The working image runs behind the live project".

### How large a transfer can be, and the order of the messages

**The length field is 32 bits**, in both directions: a message is a 28-byte head and its bytes; at offset 18 stands the u32 of all
bytes on the wire, its top bit set when they are LZ4-packed (what reads as "80 00 + u16" is that u32). Offset 10 is the piece's
place (u32), offset 22 the piece's length (u16), offset 24 a 16-bit sum of all bytes [read: sender `0x40132EAE`, receiver
`0x40132C58`]. The receiver asks the heap for the whole length at the first piece, takes only pieces that follow on exactly, and
drops the message when the length or the sum is wrong. It keeps its buffer afterwards, until a longer message.

**The limit is the heap, and stock does not check its answer**: past the limit it goes on with address 0 instead of refusing.
Measured in the emulator, cases u and v:

| way | whole and correct | first failure |
|---|---|---|
| SET, the DN2 receives | 2,090,147 B on the wire | 2,105,151 B: the message and its unpacked copy each need a block over 2 MiB, and the 12,890,116 B for the image are gone |
| GET, the DN2 sends (stock's sender alone) | 4,089,709 B on the wire | 4.3 MB: its packed copy asks for 8,389,134 B |

**The app sends at most 2,000,000 B, for the inner layer and for the bytes on the wire.** The test's large case is under it: 1,470,054 B
inner, 1,391,723 B on the wire. The real firmware should refuse to add a trailer that would pass it, and say so. A DN2 with a fuller
heap than the emulator's could fail earlier; that is not measured.

**The order of the `50` messages** [measured, case u]:

| messages | result |
|---|---|
| GET alone, in state 1 | the whole answer; no state is pushed |
| `50 0c`, GET | the same, with state 12, then 2 |
| `50 0b`, SET | loads; state 11, then 2 |
| SET alone | nothing: SET loads only in state 11 |

`50 04` + id writes the id into the project's header (`0x405CE89C`) at once, clears the session's id and pushes `30 2c` and state
6. `20 2c` only reads that id. Without `50 04` the recalled project keeps the id of the project before it, so Elektron's plugin would
take the wrong song for the one on the DN2. Recommended for our app: Elektron's own order, both ways.

**B. The fallback's bytes, without a new build** (not needed any more: the plugin carries the trailer). Stock images have zeros at 558..1,023, so a stock capture proves
nothing about other values. On the 2.0 test build, with a throwaway project and after the last edit:

1. Arm the test channel, and SELECT region 2 (stock RAM) of the monitor, command 80.
2. POKE 30 times, up to 16 B each, at `0x405CE96C` + 12,836,864 + 558 to + 1,023, with the bytes 1, 2, 3 and so on, never 0.
3. Read the bytes back, then save the set in the DAW and close it. A settings save by stock zeroes the range, so read it
   once more to be sure it still held the pattern at the GET.
4. Open the set again with the capture running.

**Yes:** the 466 bytes are the same in the packet that leaves the DN2 and in the one that comes back. **No:** they come
back as zeros or changed. If they never left the DN2, the run proves nothing and is repeated. The load itself does not
show them, so the packets are the proof.

**C. Also read from the capture:** does the plugin fetch again after an insert edit alone; when does it fetch; how long does
it wait in state 11; what does it do at 3 and 1.

## 8. The fallback: room inside the image

Not used: the plugin carries the trailer (section 7). Kept for the facts. It was meant for a plugin that drops the trailer but keeps the
image's bytes.

Free bytes proven unused: stock's loader reads none of them, and with all of them filled the live project is the same but for
its random id [measured, case e].

| stock object | free bytes | after stock's next save |
|---|---|---|
| project settings, 558..1,023 | 466 | zero |
| kit, 10,430..10,751 | 322 x 129 = 41,538 | left as they were, so old bytes can remain |
| song, 2,914..3,071 | 158 x 17 = 2,686 | zero |
| sound | none: its 14 spare bytes hold our link | |
| pattern | no fixed range; see the lock records | |
| **together** | **44,690** | |

**The records outside the image fit**, packed and at a fixed size: header 4, inserts 128 (slot 1 alone: slot 2 is always OFF), send page 2 up to 16, tuning 136, PERFORM
155, the sample list's sum and slot 5, check 4 = **448 of 466 B**. The sum only finds a list this DN2 already has; the names do not
fit.

**The linked records do not fit for certain.** The realistic model (about 20 KB) would fit in the 44,690 B. The worst case (855 KB) is
19 times too large.

**Lock records do not close the gap** [read]. A pattern has 80 of 256 B each, one already used by our link. Stock's saver
writes only `FF FF` into an unused one and leaves its body as it was. The loader skips it. A pattern copy does not copy the
body. An empty pattern offers about 20 KB, but a full lock pool offers 0. Sixteen sounds at 390 B need 25 of them, so a
pattern with more than about 55 locked parameters has no room: exactly the pattern to judge.

So, plainly: **not everything fits inside the image.** Without the trailer, these ways still meet "another DN2":

| way | needs from the host |
|---|---|
| our own app fetches the records beside the image (GET 13, PUT 12, as overcarpet plans) | our plugin instead of Elektron's, and a command that reads and writes the live outside records |
| the fallback's 44,690 B for what fits, with a screen message for what does not | a plugin that keeps the image's bytes |
| the hidden form of section 3, for projects up to a set size | a plugin that keeps the packed bytes |

A project too full for the space would keep its links, and the DN2 would say at GET how many sounds were left out and at
the recall how many are missing. Never silently.

**Does the trailer replace overcarpet's GET 13 / PUT 12?** For firmware with bit 15, yes: one way, one moment, both
plugins. The app keeps its own way for 1.1.0 and 1.1.1, which have no trailer. Never both at once.

## 9. Not proven

- Elektron's plugin with the real trailer, on another DN2; after a NO; its longest wait for state 2 (section 7).
- The window of section 5, the power-off and the filing on the real DN2: all of it ran in the emulator only. The missing-lamp box
  has run on the DN2, with YES and NO (section 6). Not seen there, emulator only: bytes 24 = 5 and 25 = 3.
- The time of GET and SET with the real trailer, and of the first GET after a recall,
  on the DN2 (the test build's times are in section 7).
- Code size [measured]: stages 1 to 3 add 14,488 B to the C chunk, stages 4 to 6 another 4,276 B; it now has 631,588 of its 720,896 B.
  Outside a recall or a GET stages 1 to 3 cost 13 instructions a UI pass; stages 4 to 6 add a few compares there [read, not counted].
  Nothing in the audio interrupt.
- Section 3's results for 1.1.0 and 1.1.1 come from comparing code, not from a run.
- During a real recall, stock asks the heap five more times for about 12.9 MB, gets nothing, and goes on without a fault
  [measured in the emulator]. Which code asks was not looked up.

### The work after the plugin check, in stages

Each stage ends with its own emulator check. Lines of C are an [estimate].

| stage | what | about | checked by | waits for Elektron's plugin? |
|---|---|---|---|---|
| 1, built | the trailer's writer and reader as plain code: sections, lengths, CRC, unknown sections kept; a parser for hosts | 350 lines | known files, every cut and changed byte | no |
| 2, built | GET: collect the records, append, mark; nothing reads it yet | 570 | case `get`: the frame against one made in Python, writes, memory | no |
| 3, built | SET: check, cut, load; records to the live sounds, inserts, tuning, PERFORM, sample list | 800 | case `set`: another DN2, a save between recall and UI pass, bad trailers, memory, writes; the next GET | no |
| 4, built | a recalled project in no slot: tuning, PERFORM and other sections, each record's cell | 330 | parts `losses`, `power`, `new`: an empty +Drive, a power-off at each write | no |
| 5, built | capability bit, op 3 of command 90; its bytes 24 to 27, the missing-lamp box | 120 | parts `ends` (the answer before and after a recall and an edit, a wrong length) and `box` (`emu_recall_box.py`: the cases of section 6's table); NO's reload by stock's own job, also one that fails: `emu_lmiss.py` | no |
| 6, built | the popup, the kept copy, the load after YES, cancel | 320 | parts `ask`, `ends`; `emu_recall_panel.py` with stock's own tasks and the panel's keys | what the plugin does after NO, and how long it waits: the capture in section 7 |

Songs made with Elektron's plugin carry our data too (section 7), so section 8's fallback is no stage.

## 10. Decisions for the User

The three questions of this section were answered on 2026-12-18 (section 2). The test build ran on the DN2 the same day with our own app
and with Elektron's plugin (section 7): the trailer comes back whole. All six stages are built. Open: the capture of section 7, and then,
if a Live save after a NO does overwrite the song's state, whether the window says so.

## Running the proof

    RECALL_CASE=a|b|c|d|e|f|g|h|t|u|v|get|set python -u scripts/emu_recall.py --root . --build BDIR --snapshot SNAP --syms SYMS.json --out DIR

SYMS.json is the `layout` object of `src/dnfw/mods/waverider_code.json`. One CPU and 1.9 GB a case; the environment is
the gate's `EMU_ENV`. Cases: a, SAVE after the recall; b, the filled tail and power-off/on; c, the unsaved edit; d, the
missing cell; e, the image's free bytes; f, stock's modified byte; g, stock's GET and SET with the forms of section 3; h, a
longer image; t, the plugin test build's GET and SET, the plugin's own message order included (only on that build); u, the orders of
the `50` messages and the receiver's limit; v, the sender's limit; get, the firmware's own trailer at GET
(`scripts/emu_recall_trailer.py`; it writes the packed project to DIR/get.bin); set, that file on another DN2 (`scripts/emu_recall_set.py`;
RECALL_GET=get.bin, RECALL_PART to run some of its parts alone: arrived, wide, saves, losses, image, writes, others, refusals, power, new, ask, ends,
box).
The question with stock's own tasks and the panel: `scripts/emu_recall_panel.py`. The kit answer's unused bytes, on stock or on a
build: `scripts/emu_kit_leftovers.py`. Result on 2026-12-18: 62 checks in cases a to h, all pass; cases
t, u and v, on the test build and with the gate's RAM guard, all pass. The gate runs get,
set and the panel in six steps, `recall` to `recall-ask` (`ship_gate.py` RECALL_STEPS). Each run also records one fetch fault: the host enters the audio interrupt
as a plain call, and its `rte` takes a left-over argument as the return address.
