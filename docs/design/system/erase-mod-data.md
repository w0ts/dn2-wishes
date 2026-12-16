# ERASE MOD DATA (v0.39); ERASE THIS FIRMWARE'S DATA since 2026-12-10

**2026-12-10, the User (applying the rule of 2026-11-27, `docs/design/multitone/erase-split.md`: a firmware erases
only its own data):** the item is **ERASE THIS FIRMWARE'S DATA**. It erases Wishes' records only; never the shared
sample library (`DN2L`, `DN2X`, `DN2F`: since 2026-11-28 only Multitone's ERASE SAMPLES, from the web manager, names
it), never another firmware's data, never a slot. It now also erases the microtuning (`DN2T`, `0x6E0400..0x6E04FF`)
and PERFORM (`DN2P`, `0x6E0500..0x6E05FF`) records, which it had missed: the same Wishes data the root's ERASE DATA
(`csrc/multitone/s1erase.c`, op 2 for Wishes) erases, less the inserts' move mark (`0x5FF102`) and the unregistered
sectors of Wishes' line, which this item leaves (a mark erased would let a move run again). On the DN2: the +DRIVE
menu's first row **ERASE DATA**, title ERASE THIS FIRMWARE'S DATA, first question **ERASE WISHES' DATA? / +DRIVE
SAMPLES AND OTHER / FIRMWARES STAY**, then ARE YOU SURE? as before. Checks: `scripts/emu_erase.py` (the regions against
the registry; the library byte for byte), `test/test_erase_regions.py` (erase.c's jobs against both). The text below
is the history; where it says the library is erased, that ended on 2026-11-28.

The owner approved an on-device action that removes everything the mod keeps on the
+Drive, so a unit can go back to stock firmware clean. **Erase on the mod first, then
flash stock**: stock firmware has no way to remove our data. It never reads our sectors,
so they would only sit there unused.

**Multitone's rule (2026-11-25, the User; the Multitone repository's `spec/data-rule.md` 4):** ERASE MOD DATA erases
Wishes' own formats and sections only. So:

- `WSET` (Wishes' own settings, `0x5FFD00`) is a job of its own (job 15), and part of the verify's headers;
- the library is erased up to its **ceiling** (`lib.c` `smp_lib_ceil`), never above: the device's top belongs to the
  ranges Multitone's registry gives (samples placed above it by an earlier build stay on the +Drive, unnamed once the
  index is erased);
- the cells (`DN2W`, the shared per-item records, now the kernel's format) are **read first** (job 8 reads every
  cell before it TRIMs any): if one holds a section of another firmware than the kernel's (1) and ours (3) (its byte 19
  says 2, an envelope), the cells are kept (`smp_er_kept_cells` 1, counted as done, not read back as erased) and left
  to ERASE ALL MOD DATA. Checked by `scripts/emu_erase.py` ("another firmware's cell").

Code: `csrc/sampler/erase.c` (the erase, the verify, the write latch); the keys in
`csrc/sampler/rec.c`, the screens in `csrc/sampler/smp_page.c`, link commands 28/29 in
`csrc/sampler/link.c`, the button in the Manager's System tab (Multitone's `site/parts/samples.html`). Check:
`scripts/emu_erase.py`, the ship gate's step **`erase`**.

## Using it

On the instrument: on a sample track, open the sample list (turn SAMP), **FUNC + YES**:
the browser's top, the two stores. Put the cursor on **+DRIVE** and press **RIGHT**: a
one-item menu, **ERASE MOD DATA**. **YES**: "ERASE ALL SAMPLES AND MOD DATA?"; **YES**:
"ARE YOU SURE? IT CANNOT BE UNDONE"; **YES**: it erases. **NO** at either question (or
LEFT out of the menu) closes it and erases nothing.

While it runs the screen shows ERASING, then VERIFYING, with a progress bar, and takes
every key. At the end: **ERASED, RESTART THE DIGITONE**, or **ERASE FAILED** with the
reason and the sector (REFUSED, TRIM ERROR, READ ERROR, NOT ERASED, +DRIVE NOT READY).
YES or NO closes it. After a failure it can be asked again.

**Restart after it.** From the first erase command until power-off nothing of the mod
writes to the +Drive (the pool image, the per-project lists, the library, the settings
sector all refuse), so what the mod still holds in RAM is never written back. After the
restart the mod comes up as on a fresh install: no samples, no library, no lists,
DIRECT JUMP off, REMOTE CONTROL on (its default).

From the computer (the import page, section 7 "Erase mod data"): two confirmations in
the browser, then link command 28 with the word `ERASE`; the page polls command 29 and
shows the progress and the result. The instrument runs the same erase, from its UI loop.

### 2026-11-26: ERASE ALL MOD DATA and REMOVE FIRMWARE (Multitone, `csrc/sampler/eraseall.c`)

The User's decision (C13, 2026-11-25): ERASE MOD DATA erases only this firmware's formats and
sections; ERASE ALL MOD DATA erases every firmware's; REMOVE FIRMWARE removes one Multitone slot.
+DRIVE, RIGHT now opens a three-row menu: **ERASE MOD**, **ERASE ALL**, **REMOVE FW** (UP / DOWN).
On REMOVE FW, RIGHT or any knob steps through the slots that hold a firmware (their headers read
once, the slot number and name shown under the row). Each then asks twice as before.

- **ERASE ALL MOD DATA** (mode 1): Wishes' own header jobs first (each part reads as empty after
  the first calls, as above), then every registered +Drive range of every registry line but stock's
  (`dnfw.multitone.mtfw.erase_all`, compiled in as `MT_ERASE_ALL`): today `0x5D8000..0x5FFBFF`,
  `0x5FFC01..0x6FFFFF` and `0x700000` to the library's ceiling. Never Multitone's root, stamps and
  slots (`0x4D8000..0x5D7FFF`), never Wishes' move record `0x5FFC00`. Locked until power-off, as
  ERASE MOD DATA. Link command **70** with the word `ERASEALL`.
- **REMOVE FIRMWARE n** (mode 2, n 1..63): Multitone's FORGET first (its header zeroed, the root's
  pick cleared when it was n: the root stays consistent), then the slot's 16,384 sectors erased and
  read back. Refused for the slot this firmware was booted from (error 9), and in a build without
  Multitone's receiver (error 7: FORGET is `mt_forget` and the booted slot `mt_booted_slot`, from
  `csrc/multitone/guestrx.c` on the stage-1 line; weak here). Nothing of ours is locked, and it may be
  asked again without a restart. Link command **71**, `REMOVE` then the slot byte.
- Command 29's reply ends with the mode and the slot (two more bytes). Errors 7..10 on the screen:
  NO MULTITONE HERE, NOT A FIRMWARE SLOT, IT IS RUNNING NOW, FORGET FAILED.
- Gate: `slotchk` (`scripts/emu_slotchk.py`, scenario `erase`).

## What is erased (docs/research/coldfire/memory-map.md's +Drive table)

| sectors | what |
|---|---|
| `0x600000` .. `0x6C8000` | the pool image (header `DN2Q`, then 400 MB) |
| `0x6D0000` .. `0x6E02FF` | the per-project pools: superblocks, 129 lists x 2 copies |
| `0x5D8000` .. `0x5EE7FF` | the wishes record's cells (`DN2W`, `docs/design/system/wishes-record.md`; 2026-11-11; v0.69.2: here, 92,160) |
| `0x6FF000` | the mod's settings sector (`DN2S`: DIRECT JUMP) |
| `0x700000` .. the device's last sector | the +Drive library: superblock, index, folders, frames |

Nothing else. The stock store (below `0x458000`), the factory buffer (`0x458000` ..
`0x5D7FFF`) and the free gaps between our regions (`0x5D8000` .. `0x5FFFFF`,
`0x6C8001` .. `0x6CFFFF`, the tunings and PERFORM, `0x6F0701` .. `0x6F07FF`, `0x6FF001` .. `0x6FFFFF`; v0.69.2: the regions
follow `docs/research/coldfire/memory-map.md`, the move record and the inserts' mark are never erased) are never
named. `erase.c` asserts it twice: statically (each region's bounds against the other
files' constants and against the floor `0x600000`, above the factory buffer) and on every
call (`er_inside`: one range inside exactly one of the four regions, at most 2,048 sectors,
never past the device; otherwise the erase stops with REFUSED before the driver is called).

## How

The eMMC's own erase command: the stock block driver's TRIM, `0x4012c4b2(sector, count)`,
which takes the driver's lock and sends **CMD35** (start), **CMD36** (start + count - 1),
**CMD38 argument 1** (TRIM), then waits for the card. Calls of **2,048 sectors (1 MiB)**,
exactly as stock's FORMAT +DRIVE makes them (`0x4012f3cc`): the call size every unit has
run. That routine has no bounds check of its own, which is why every call passes
`er_inside` first. About 20,400 calls on a reconfigured 32 GB part, made from the UI loop
at most 40 ms (or 256 calls) a pass, so the screen keeps drawing.

**Order** (each step's header before any bulk, so a power cut anywhere leaves a +Drive the
mod boots from as empty):

1. the pool image's header (`0x600000`);
2. the lists' region, `0x6D0000` up (its two superblocks first, then every list);
3. the settings sector;
4. the library's superblock, index and folders (`0x700000` .. `0x700104`);
5. the wishes record's cells (no header: an erased cell reads as empty on its own; 2026-11-11);
6. the pool image's frames;
7. the library's frames, to the device's end.

**Verify**: every header sector (the pool's, the two superblocks, all 258 list-copy
headers, the settings, the library's 261) and 64 sectors spread over each of the pool's
frames, the lists and the library (the first and the last of each among them) are read
back. Each must read as erased: 512 bytes all `0x00` or all `0xFF` (the card's
ERASED_MEM_CONT decides which; JEDEC: trimmed blocks read as erased). The first that does
not stops it with NOT ERASED and its sector.

**Secure erase / secure trim: not used.** They need CMD38 with other arguments
(`0x80000001` / `0x80008000`), which no stock routine sends, so it would be a new driver
path never run on a unit. The emulator's card cannot answer for it either. JEDEC also made
both obsolete from eMMC 4.51 on. Link command 29 reports the card's EXT_CSD as the driver
read it at power-on (SEC_FEATURE_SUPPORT, ERASED_MEM_CONT, EXT_CSD_REV), when that copy is
still intact (its SEC_COUNT equals the device's size). That way a unit's answer can settle
the question later. TRIM unmaps the blocks in the card's FTL, and they read back erased.
That is what a clean return to stock needs.

## v0.40: TRIM ERROR on a unit, and what changed

A v0.39 unit (paQ, Kingston 32 GB) stopped with **TRIM ERROR AT 817905**, and on a second
try (after a restart) further on, at **CB1905**: both are call starts in the library's
frames (`0x700105 + 2,048 k`).

**Why (from the stock code; not seen on the bus).** The stock TRIM `0x4012c4b2` returns
non-zero only when one of CMD35/36/38 gets no answer: its send `0x4012baac` waits (no
timeout) for the eSDHC interrupt, and the ISR `0x4012b99e` sets −1 only on CTOE, the
controller's command timeout. A card answers no CMD35 while it is still programming the
last erase. Stock's wait for that, after CMD38, arms the DAT0 edge interrupt
(`0x4012c53e`) **before** it tests DAT0 (`0x4012c544`): when DAT0 rises in between (a
short TRIM, say of a range never written), the ISR posts the semaphore `0x4461b6c0` and
nothing takes it. The next TRIM whose card is really busy (a range that held samples)
then returns at once (`0x4000141a` takes the stale post), and the call after it finds the
card busy: no answer, TRIM ERROR. A new try re-trimmed from the start (fast now: those
ranges are unmapped) and failed later, where old data still was. The size of a call is
not the cause, and no timeout in the driver is involved (it has none).

**What it does now.**

- Before every TRIM and every verify read, it reads the eSDHC's present state (`PRSSTAT`
  `0xfc0cc024`, read only, as stock's TRIM does) and calls only when the card is idle:
  DAT0 high, no command or data inhibit. While it is busy the pass ends and the next one
  looks again; busy for 10 s on end stops it with **CARD STAYED BUSY**.
- A call that fails is tried again after 0.2 s, five tries in all, before it stops (the
  same range again: a TRIM is idempotent).
- A failure a new try may get past (a TRIM or read that failed five times, a busy card)
  says **ERASE PAUSED**, the reason, **AT SECTOR** n and **ASK AGAIN TO CONTINUE**:
  asking again (no restart needed: nothing of ours writes) carries on from that call.
  After a restart it starts again from the top, which goes quickly over what is done.
- The screen shows the percentage (**ERASING 37%**). Link command 29 adds the retries,
  the busy waits and whether asking again carries on.
- Unchanged: nothing below `0x600000`, the guard on every call, headers first, the write
  latch, the verify at the end.

**After a failed v0.39 erase, is anything harmful left?** No. The headers went first (the
first 36 calls), so the mod already sees an empty +Drive: no samples, no library, no
lists, DIRECT JUMP off, and it formats its library again on first use. What is left is
old sample audio in library frames the erase did not reach. Nothing reads those sectors:
the mod finds nothing without its index, and stock firmware never reads above the
factory buffer (`0x458000`). So it does not matter for flashing stock either; it only
means those sectors are not trimmed (not "clean" in the card's FTL). Running the erase
again on v0.40 (or later) finishes it.

## Power loss during the erase

Each part's boot already treats a missing or invalid header as empty:

- the pool image: no `DN2Q` header, so `smp_dir_ok` 0, an empty pool (link.c `header_read`);
- the per-project lists: no superblock means a first power-on with the feature (pools.c,
  case 1). It writes an empty legacy list and a new superblock, as a fresh install does. A
  list's header that does not check out is ignored;
- the settings: no `DN2S` means DIRECT JUMP off and REMOTE CONTROL on;
- the library: no `DN2L` superblock means no library (`smp_lib_state` 1); it is formatted on
  first use.

The gate powers the mod on (its RAM fresh, its boot run) on the +Drive as the erase left
it after the 1st TRIM call, inside the lists (12th), after the lists (34th), after every
header (36th), inside the pool's frames (200th), inside the library's (2,000th), and at the
end. Every one boots without a fault, reads the pool as empty and writes only inside its
regions. After the whole erase the boot is the same, state and writes, as on a +Drive the
mod never wrote. A cut erase is finished by asking again.

## The gate's step (`erase`, scripts/emu_erase.py)

The +Drive is played by Python, as in link16 and pools: the driver's three entries
(read, write, TRIM) are stubbed and every call is logged as the eMMC commands the stock
routine sends for it. The device is the owner's size (48,340,992 sectors).

- **ui**: data in every region, in the stock store, the factory buffer and the gaps; the
  browser opened as a person opens it. RIGHT on +DRIVE, the menu; NO at the first
  question; NO at the second; LEFT out of the menu: after each, no command but reads, the
  +Drive as it was. Then three YES: ERASED. TRIM ranges only in the four regions, covering
  each exactly once, headers first; no write from the first TRIM on (a setting changed
  afterwards is not written); every byte outside the regions as it was; every written
  sector of the regions erased; the verify's reads inside the regions; YES closes.
- **link**: command 28 with a wrong word refused, nothing done; `ERASE`: ERASED on a card
  whose erased state is `0xFF`, command 29 reporting it; a card that keeps one sector:
  NOT ERASED at that sector; a failure closed may be asked again.
- **link, v0.40**: the card's busy line played as well (PRSSTAT bit 24). A TRIM that
  fails once: tried again, ERASED. A flaky card (some TRIMs return while it still
  programs, as with stock's stale post, so a command sent then gets no answer; some fail
  once on their own): ERASED, the regions covered exactly, no command sent while the line
  said busy. A card failing at one sector: stopped there after five tries; asked again it
  carries on from that call and fails there again. A card that stays busy: CARD STAYED
  BUSY, nothing sent to it. v0.39's erase fails the flaky card with TRIM ERROR.
- **boot**: the power-ons above.

## Not verified (hardware)

- The stock TRIM routine's behaviour on the card is stock's: FORMAT +DRIVE runs it the
  same way. But nobody has timed ~20,400 calls on a unit (expect tens of seconds to a
  few minutes), or seen whether the Kingston part reads trimmed sectors as `0x00` or `0xFF`.
  If it read old data, the verify would say NOT ERASED with the sector. It would not say
  ERASED.
- The eSDHC level: under the emulator the driver's entries are stubbed (as for every
  +Drive check of the mod), so the command sequence is the routine's, read from its
  code, not seen on the bus.
- The EXT_CSD copy at `0x4e6f1100` being intact after power-on (the status says when it
  is not).
