# Total Recall: storage facts from the Wishes side (2026-12-18)

Static reading of stock 1.12 and the 2.0 tree by a research agent; no DN2, emulator or build was used, and the
coordinator has not re-checked each address. [M] measured earlier, [R] read in code or docs, [I] inferred. Paths are in
dn2-wishes/worktrees/v2-next.

## 0. The 0x6f dump: the live, unsaved project; not a snapshot; no songs
- Dispatcher 0x401251C4, 0x6f -> 0x40125184: 128 x 0x50, then the non-empty 0x53, then one 0x54; stops at the first
  failed send [R]. Data from the live Project object (0x4018AC5A, getters 0x4003E40E..436) [R]. Each object is read as its
  turn comes: an edit during the dump can mix states [I].
- Runs as a "Receive sysex" job on a worker queue (0x401239C0), not in the USB interrupt [R]; other stock SysEx requests
  probably wait behind it [I].
- Trap 1: a host that does not read for 50 ms: the watchdog (0x400042BA) drops sends until it polls again, so holes are
  possible (docs/research/coldfire/usb-stall.md). Keep reading, check every checksum and length, count the messages.
- Trap 2: our pushes wait, and 90/91 replies can be left out, while the TX ring lacks room (csrc/livectl/usbbox.c:185)
  [R]. No 90 polling during the dump.
- Trap 3 (sending back): the USB receive fix is in 2.0 (cfe6f1ad) [R]; one SysEx over ~154 KB can still stall the parser.

## a. The source: the live mirror, not slot 128
- Slot 128 is written at LOAD, NEW, SAVE, load-from-memory, and at start-up if its id differs (0x4003FDEE); the id
  (project +8) does not move on edits [R]. It is the project as last loaded or saved.
- The mirror: RAM 0x405CE96C, 12,890,116 bytes, the format of a /projects/N image, songs included; job 0x4003FD00 updates
  it, so a change lands when its job has run (docs/research/storage/poweron-restore.md) [R]. The power-fail routine dumps it;
  that fits 2026-12-18's test (a power-off keeps edits, a software restart loses them) [M].
- The file API opens neither: N > 128 "out of range", N = 0 "Active project not supported" (0x400EB838) [R].
- Stock has its own recall over Overbridge ("ACCEPT RECALL", "USE PLUGIN STATE"): GET `20 1d` (0x400D611C) returns the
  mirror, compressed; SET `10 1d` (0x400D7060) unpacks and loads from memory, only in session state 11 [R]. Session
  commands are class 0x50: 0x0c before GET, 0x0b before SET; state 8 (0x50/0x07) can open an on-screen recall menu [R].
  Never tried by us. Not on USB MIDI.

## b. Load: possible through 0x400403D6
- Stops everything, validates, loads, sets the slot to -1, clears the modified flag, rewrites slot 128; writes none of the
  User's slots, asks nothing [R]. Playback stops; a refused image has already stopped it [R]; the host must restart it [I].
- It bypasses our LOAD hooks (0x40042E6E, 0x40042ED2): inserts, send page 2, sample pool, tuning, PERFORM stay the
  previous project's unless Wishes restores them.
- RAM: the heap is a 32 MB buddy arena (descriptor 0x4029F0DC) [R]; the unpacked image probably needs a whole free 16 MB
  block [I]; whether 2.0 has one is UNKNOWN. Never the ProjectCache buffers: a dirty entry is flushed to its slot [R].
- Load time UNKNOWN. A stored project packs to about 90 KB by a DNX note.
- A song row count over 99 in an image overwrites RAM at load (docs/research/coldfire/old-project-load.md); our `songguard`
  fix is not in the shipped mods. The host and the command must check it.

## c. Links inside the image, some records outside it
- Inside: 14-byte links in sounds, kits, patterns, songs, settings (docs/design/system/wishes-record.md) to `DN2W` cells
  named by a 64-bit content hash, never rewritten, never freed (csrc/wishes/store.c) [R]. PERC's values are in the image.
- Collect: walk the links, GET 13 per hash. Put back: PUT 12 before the load; status 5 = ask again. An existing cell is
  reused: no owner conflict [R]. The store only fills.
- Outside, by slot number: inserts + send page 2 (0x5FF000), pool list (0x6D0100), bank lists (0x6E0600 / 0x6F0800), tuning
  (0x6E0400), PERFORM (0x6E0500) [R]. READ 11 serves sectors from 0x600000 up, so all but the inserts; they can lag edits
  by ~2 s. Writing: POOL 14 for a list, 90 SET for insert slot 0 and send page 2; none found for tuning or PERFORM.
- After a recall the slot is -1: apply these to the live state, never to a numbered record.

## d. No single "changed" signal is complete
- Stock's modified byte 0x405CE89A: set on change, cleared by SAVE / LOAD / NEW; a level, not a counter.
- LIVE STATUS counters (live-control.md, stages 12-13): u8, wrap; miss project loads.
- `wish_edits` (csrc/wishes/table.c:41): our records; also moves on load and save. `ins_edits`: inserts and send page 2.
- 91: only the 90 areas, only while a host is active. The id at project +8: a good "other project" signal.
- Best: a new command with these counters and a hash per block of the mirror; fetch only changed blocks.

## Safest route
1. Copy: a read-only Wishes command serves the mirror in packed, checked blocks, counters equal before and after.
2. Also the linked cells (GET 13) and the outside records' live values; samples by name and hash.
3. Recall: compare hashes first; equal = do nothing.
4. Else keep a copy of the DN2's current project first, then PUT the cells.
5. The image to its own buffer, checked whole (size, version, checksum, song rows), loaded with 0x400403D6, our records
   applied live. No numbered slot written.

## Risks to the User's projects, worst first
1. Writing /projects/N or dirtying a ProjectCache entry overwrites a saved project.
2. Load-from-memory replaces unsaved work and slot 128 (RELOAD's source) without a question, then shows "not modified":
   an automatic recall on opening a Live song would do this.
3. After a recall the project has no slot: a SAVE into the wrong one overwrites that project.
4. Outside records written under a wrong slot change another project.
5. A corrupt image can crash the DN2; a dump with holes is an incomplete copy.
6. A recalled project is unsaved: a software restart should lose it, a power-off keep it [I].
