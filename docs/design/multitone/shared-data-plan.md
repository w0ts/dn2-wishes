# The shared data rule: the build plan (stage 1 of the work, nothing built)

2026-11-25. The plan for Multitone's shared data rule (`docs/design/multitone/multiboot.md` section 2 and "Multitone identity and
the projects a firmware opens", branch `claude/multitone-s1`), with the User's decisions of 2026-11-25 on top. Nothing
here is built; no build was made, no emulator ran, the DN2 was not touched. It stops here for the User's go.

Grades: **[V]** checked in this session (stock bytes or a disassembly), **[D]** read from our code or docs, **[S]**
proposed. Every stock 1.12 address marked [V] was read in an objdump listing of stock 1.12's MAIN OS whose bytes were
compared with section 3 of `Digitone_II_OS1.12.syx` (sha256 `7e5b8a73…`): 1,073,564 instructions, 0 bytes differ.
"(to measure)" marks what was not checked.

## 0. The User's decisions this plan follows (2026-11-25)

1. **Everything at once:** the registry and its conformance check; the firmware identity and open list; the project
   stamp (PID, MADE, LAST, USES) on every save; the LOAD check; the shared envelope (link v2, one section per firmware
   number, a v1 link read as Wishes'); one sector, one owner (Wishes' settings bits out of `0x6FF000`, a one-time
   move); ERASE ALL MOD DATA and REMOVE FIRMWARE; the library ceiling.
2. **The working project on a firmware switch:** "if the last project is not compatible with current firmware ask to
   load a project, create new, and ask to save the projects before, if possible." (a) At boot, a working project
   outside this firmware's open list, or with MUST sections it does not know, or with machine types it does not run,
   is not opened silently: the firmware asks LOAD PROJECT / NEW PROJECT. (b) Before a switch, when the old firmware
   is still running (a PICK from the web manager, a switch from inside the firmware), it asks stock's own "save the
   project?" first.
3. **The library ceiling** is Wishes' own (its copy of `DN2L`), computed from the device's size, never a constant;
   the top above it goes to registered ranges, top-down; no sector a `DN2L` extent names is ever taken. Upstream is
   not asked.
4. (Coordinator, from the User, 2026-11-25) **"Submit your firmware to the registry, by PR":** a registry check
   script and a GitHub Actions workflow on pull requests touching `registry/`; `conformance/check.py --registry`
   checks a build against its own line; lines 1 (MBK1) and 2 (DPAT) entered; the header's "PROPOSAL" dropped once the
   lines are final. "We own the registry; upstream does not need to agree."

## 1. What runs where

| part | stage 1 (stock 1.12 + kernel, flash; `claude/shared-s1`) | Wishes (a guest or flashed; `claude/shared-data`) | Multitone repo (`claude/shared-data`) |
|---|---|---|---|
| registry, formats, PR check, workflow | | the build's descriptor checked against its line (gate) | `registry/`, `.github/workflows/`, `conformance/` |
| identity + open list | stock's list held for it (when stage 1 boots stock) | its `MTFW` descriptor, written by the build | `spec/identity.md` (final), the parser in `mtkit` |
| envelope (link v2) | | `csrc/wishes` (tlv, table, item), `csrc/matrix/atten.c` | `spec/envelope.md` |
| project stamp | | the settings SAVE hook (`0x400df89e`) + the working-state stamp | `spec/envelope.md` |
| boot check of the working project | **only if the User says so (C12)**: when stage 1 boots stock | at the eMMC-ready point `0x400cf0f2`, before stock reads the working state | |
| save question before a switch | none (14.2: the PLAY menu runs before stock's UI) | none (14.2: a USB PICK asks nothing; the next firmware's boot check holds the project) | the manager says what happens |
| LOAD check (a slot project) | | the settings LOAD hook `0x400df58c` (or a pre-load site, C10) | |
| settings sector move | | `csrc/jump/jump.c`, `dmove.c` | registry line |
| ERASE ALL MOD DATA, REMOVE FIRMWARE | | `csrc/sampler/erase.c` + link commands | the manager's buttons (web) |
| library ceiling | | `csrc/sampler/lib.c`, `erase.c` | registry: top ranges END-relative |

The kernel's shared C (envelope, identity, stamp, registry table) is written in Wishes first, in a folder of its own
(`csrc/mtdata/` [S]), self-contained (no Wishes header outside it), so it can move to the Multitone repository's
`kernel/` later (design 4.1 stage 5) without a rewrite.

## 2. The registry, and submitting a firmware by pull request (Multitone repo)

### 2.1 The lines (corrected against what the code holds)

    # number | id   | brand      | name      | machine types | +Drive ranges                                   | RAM ranges
    0        | STOK | Elektron   | DN2       | 0..4          | 0x000000..0x457FFF, 0x458000..0x4D7FFF           | stock BSS (1.11 to 0x466b74d0, 1.12 to 0x466b84d0)
    1        | MBK1 | w0ts       | Multitone | -             | 0x4D8000..0x5D7FFF                               | 0x47800000..0x47F10000
    2        | DPAT | De-Pattern | dn2mk2    | 5..49         | 0x600000..0x6FFFFF, 0x700000..CEIL               | (its own)
    3        | WISH | w0ts       | Wishes    | 50..62        | 0x5D8000..0x5FFFFF                               | 0x4670c000..0x47800000

- STOK's machine types are **0..4**, not 0..17: types 5..17 are upstream's (`docs/design/machines/machine-types.md` [D]; FM TONE,
  WAVETONE, FM DRUM, SWARMER, MIDI are stock's). DPAT gets 5..49 (its 5, 8..13, 17, 18..20 today; 7, 14..16 and 21..49
  reserved for it). Wishes uses 50..56 today (DRUM is 56; the file's note "50..55" is stale).
- MBK1's +Drive is the approved `0x4D8000..0x5D7FFF` (Q5, 2026-11-24); the file's note "0x5FFE00.." is superseded, and
  WISH's range is whole again (`0x5D8000..0x5FFFFF`). MBK1's RAM is stage 1's: the window `0x47800000`, the kernel at
  `0x47F00000`, the mark `0x47F0FF00`, the end `0x47F10000` (`csrc/multitone/mt.h` on `claude/multitone-s1` [D]).
  `0x476F8000..0x47700000` (the design's sketch) is SAFE MODE's, Wishes' own RAM.
- `CEIL` is the library ceiling (section 9): a value per unit, so a range may be written relative to the device's end
  (`END-n..END-1`); the check resolves it for the smallest and the largest device known (48,340,992 and 61,120,512
  sectors, `docs/research/storage/drive-storage-research.md` [D]).

### 2.2 Formats (new file `registry/formats.txt`)

One line per format: magic, owner (number), its ranges, its document. A firmware's line lists the formats it
implements; it writes only its own ranges and those of formats it implements (design 2.2). From `docs/research/coldfire/memory-map.md`
[D]: MBK1 `MTRO` (root), `MTSL` (slots), `MTWS` (the working-state stamp, new, 6.3); WISH `DN2W` (cells: see C13),
`DN2I`, `DN2M`, `DN7C`, `DN2V`, `DN2B`@`0x5FFB00` (SAFE MODE's record), `DN7S`, `WSET` (new, section 7); DPAT `DN2Q`,
`DN2J`, `DN2K`, `DN2T`, PERFORM, `DN2B`@`0x6E0600` (bank lists), `DN2X`, `DN2S`, `DN2F`, `DN2L`.
**The magic `DN2B` names two formats today** (SAFE MODE's boot record and the bank lists' header; C14): the check
refuses a duplicate magic, so one is renamed in the table (`DN2B-SM` for the record, which goes away with stage 3).

### 2.3 The check (`registry/check.py`, Python 3.9, standard library only)

Parses both files and fails (exit 1, one line per fault) when:
- a number or an id is used twice, a number is outside 1..0x3FFF (0 is STOK only), an id is not 4 ASCII letters;
- two lines' machine-type blocks overlap, or a block goes past 62 (the DSP's lookup, `docs/design/machines/machine-types.md`);
- two lines' +Drive ranges overlap, for both device sizes (END-relative ranges resolved); a range is below `0x458000`
  for any line but STOK's; a member's range lies inside STOK's slot store;
- a member's RAM overlaps MBK1's or lies below STOK's BSS end (members may overlap each other: one firmware runs at a
  time; only the kernel's RAM must survive a handover; C4);
- a format's range is not inside its owner's ranges, a magic is not unique, a line names an unknown format.

Its tests (`conformance/tests/test_registry.py`): the real files pass; one test per refusal above, each made by
changing one field of a good line.

### 2.4 The workflow (`.github/workflows/registry.yml`)

On `pull_request` with paths `registry/**` and `conformance/**`: `ubuntu-latest`, `actions/checkout@v4`,
`actions/setup-python@v5` (3.9), then `python3 registry/check.py` and `python3 -m unittest discover -s conformance/tests`.
No secrets, read-only token (`permissions: contents: read`).

### 2.5 How a firmware is submitted (`registry/README.md`, and the site section the web manager writes)

1. Take the next free number and a free 4-letter id; a machine-type block and +Drive ranges that overlap no line (top
   ranges END-relative, above the ceiling, section 9).
2. Add the line (and its formats) in a pull request; the workflow runs the check.
3. The registry's maintainer (the User) merges it. Numbers are never reused.
4. The firmware's build carries an `MTFW` descriptor (3.2) with that number; `conformance/check.py BUILD.syx
   --registry registry/firmwares.txt` checks the build against its line.

Commands for the site section, once built: `python3 registry/check.py` and
`python3 conformance/check.py FIRMWARE.syx --registry registry/firmwares.txt`.

## 3. Identity and the open list

### 3.1 The values (the User's text of 2026-11-22, `spec/identity.md` §1-2)

`brand . name . version`; the open list `brand . name . min . max`. Wishes: `w0ts . Wishes . <VERSION>`, opens
`Elektron . DN2 . 1.0 . 1.12` and `w0ts . Wishes . 0.1 . <VERSION>`. Stock (held by the kernel for it):
`Elektron . DN2 . 1.0 . 1.12`. A project without a stamp counts as `Elektron . DN2 . <its header's OS version>`.

### 3.2 The binary form: big-endian (C6), a descriptor in the build [S]

`spec/identity.md` §3 proposes little-endian; every word of the kernel, the link and the TLV is big-endian on this
CPU, so the plan takes **big-endian** for all of it.

- **MTID body (40 B)**, used inside the stamp and the descriptor: u16 number, u16 flags (0), u32 version
  (`major.minor.patch.build`, a byte each), 16 B brand, 16 B name (ASCII, zero-padded). It is bytes 8..47 of the
  64 B `MTID` record of `spec/identity.md` §3.1 (magic, layout, size and CRC around it), so the record stays as the
  spec and the Protocol page describe it, only big-endian; the open-list entry is §3.2's 48 B, big-endian.
- **`MTFW` descriptor** in the build's dnfw area (a constant block in the C chunk, found by magic in the unpacked MAIN
  OS by the conformance kit and by the gate): `'MTFW'`, u16 layout 1, u16 size; the MTID body; u8 own types lo, hi;
  u16 range count; 16 B **types run** (a 128-bit set: every machine type this firmware has an engine for; Wishes
  0..6, 8..13, 17..20, 50..56 today); the open list (u16 count, then 48 B entries: brand, name, u32 min, u32 max, 8 B reserved);
  the ranges (u32 first, u32 last, u32 format magic; bit 31 of first = END-relative); CRC-32 of all before it.
  Generated by the build from the registry line and `VERSION` (`src/dnfw/mods/mtfw.py`, new), so the gate can compare.
- **"Foreign machine types" means types this firmware runs no engine for** (the types-run set), not "types outside
  its block" (C5): Wishes runs DPAT's engines under DPAT's numbers.

## 4. The shared envelope: link v2

### 4.1 Today [D]

14-byte link (`'W'`, version 1, h0, h1, length, check16) in each item's free bytes (`docs/design/system/wishes-record.md`); the
record is TLV (tag u16, length u16, big-endian, tags ascending), max 488 B (`WISH_MAX`, one cell); unknown tags kept;
bit 15 MUST, bit 14 tied to the stock part. Cells `DN2W` at `0x5D8000`, 92,160, content-addressed (`store.c`).

### 4.2 The change [S]

- **Link v2** = the same 14 bytes with version byte 2; the check16 covers the head as today (`table.c` `check16`
  takes the head word, so a v1 and a v2 link of the same hash differ).
- **A v2 record** = TLV whose top-level tags are **firmware numbers** (bit 15 MUST, bit 14 tied to the stock part,
  low 14 bits the number), each value that firmware's own TLV. Section 1 = the kernel's (stamp, 5.1); section 3 =
  Wishes' (today's tags 0x0010..0x0018 inside it; `csrc/wishes/wish.h`).
- **A v1 record is read as section 3** (the User's decision).
- **Spelling (rule 5 of `docs/design/system/wishes-record.md`, a record not edited is never re-spelt):** a record whose only
  section is 3 is **written as v1** (same bytes, same hash as today: older builds keep reading every sound, kit,
  pattern and song); any other section present (the kernel's, a foreign one) makes it v2. So, today, only the
  project settings' record becomes v2 (it always carries the stamp).
- **RAM:** an entry keeps the record as spelt plus a flag `W_V2`; `wish_get`/`wish_put` work inside section 3 when
  `W_V2`; every other section is kept byte for byte; a foreign section with bit 15 set makes the entry `W_LOCKED`
  (as an unknown MUST tag does today). The cell's 488 B hold all sections together (C17).
- **Files:** `csrc/wishes/tlv.c` (section find/put, locked over two levels), `table.c` (link read v1/v2, write by
  spelling), `item.c` (unchanged lanes), `wish.h`, `csrc/matrix/atten.c` (it reads `w->rec` directly with
  `wish_tlv_find/put` [D]: made section-aware), `src/dnfw/wishes/pst.py` (`.dn2pst` travel: records are opaque, so
  only its link reader learns v2), `docs/design/system/wishes-record.md`.
- **Older Wishes builds** ignore a v2 link (their reader takes version 1 only [D]): a project saved by the new build,
  opened in an older one, loses its settings record there, and the older build's next settings save drops the stamp
  (stock's saver zeroes 542..1,023 [D], so no link). Sounds, kits, patterns, songs are untouched (v1). C18.

## 5. The project stamp

### 5.1 Section 1 of the project settings' record [S]

| tag (in section 1) | value | written |
|---|---|---|
| `0x0001` PID | 8 B, random (frame counter `0x4058F8D4`, DTIM, the settings' hash) | at the first stamped save, then kept |
| `0x0002` MADE | MTID body (40 B) | at the first stamped save, then kept |
| `0x0003` LAST | MTID body (40 B) | every save by a member |
| `0x0004` USES | 16 B the machine types the project's sounds use (128-bit set), then u16 per section number found anywhere in the project (bit 15 = a MUST section) | every save |

None of them MUST. About 132 B + 2 per section number, of the 488 B (C17: Wishes' own project fields share it; their
size today is to measure).

### 5.2 Where it is written

At the settings SAVE hook `0x400df89e` [V: `7002` `moveq #2,%d0` there] (`wish_settings_save`, `item.c`), before the
record is hashed: PID and MADE if absent, LAST if it differs, USES rebuilt from the live state (the live kits'
sounds' type bytes, `sound+0xDE` [D], 129 × 16; the pool's sounds; the table's entries' section numbers). Put only
when a value changed (rule 5). The saver `0x400df6de` has five callers [V: `0x400469fe`, `0x40048ede`, `0x400d60aa`,
`0x400e16c2`, `0x400e47d0`]; which is the project SAVE, SAVE AS, the working-state write and Transfer is **(to
measure)**; the stamp is right for all of them (LAST = the firmware that wrote these bytes).

### 5.3 The working-state stamp (`MTWS`, MBK1's root part) [S]

The boot check (6.1) must know who wrote the **working state** before stock reads it, cheaply. Reading the project
settings out of the 12,890,388 B working image needs their offset in it (to measure) plus a cell read; a stamp is
two sector reads:

- **Sector `0x4D8001`** (part 0 of Multitone's range, after the root's sector `0x4D8000`, which stage 1 uses alone
  [D: `s1.h`]): `'MTWS'`, version 1, the MTID body of the writer, its USES (as 5.1), MUST section numbers, a **tie**:
  the CRC-32 of the working state's current header sector(s) (bank A `0x40000`, bank B `0x48000` [D]), a CRC-32.
- Written by a member right after stock writes the working state (the write site is **(to measure)**; candidates:
  the job behind the flag `0x405ce858`, stock's project write `0x40040190` that Wishes already hooks for the inserts
  [D: `csrc/inserts/hooks.S`]).
- Read at boot: a stamp whose tie is not the header now was not written over by a stamping firmware since: the working
  state is treated as unstamped (stock, a non-member, an older Wishes). Which header bytes change on every write (the
  tie's strength) is **(to measure)**.

## 6. The working project on a firmware switch

### 6.1 At boot (decision 2a)

**The site [V]:** `0x400cf0f2` `movel %d0,0x4243989c` (the eMMC-ready point, Wishes' and stage 1's hook today), then
`0x400cf0f8..0x400cf100` (bit 6 of the boot flags `0x40287a60` skips the whole working-state load), then
`0x400cf102 jsr 0x400f2168`: the working state's read. Inside it, `0x400f21da..0x400f21e2` (`moveq #3; and.l
0x40287a60; bne`) skips the image read when bit 0 (EMPTY RESET) or bit 1 is set, and `0x400f21e4` reads 12,890,388 B
(`movel #12890388`). **So the check runs before stock reads the working state** (U12 of the design, answered by the
code's order).

What Wishes does at `0x400cf0f2` (called from the existing hook, `csrc/safemode/normal.c`'s path [D]):

1. Read `MTWS` (1 sector) and the working state's header (1 sector per bank; which bank is current follows stock's
   own choice at `0x400f2170..0x400f21b4`, to mirror exactly or to read both: to measure). Any read error, bad CRC,
   bad length: **fail open** (stock's boot as today).
2. Compatible = unstamped (tie differs or no stamp), or LAST inside Wishes' open list AND no MUST section of a number
   Wishes does not know AND USES ⊆ Wishes' types-run set.
3. Not compatible: set bit 0 of `0x40287a60` (stock skips the image and builds its empty project: SAFE MODE's
   EMPTY RESET, emulator-proven in `safeboot` part f [D]) and arm the **working-state guard**: the store at
   `0x400bb4a0` [V: `23c0 405c e858` `movel %d0,0x405ce858`] (SAFE MODE's O4: the empty project not written over the
   saved working state [D]) becomes a `jsr` to a stub that skips the store only while the guard is armed (a hook, not
   SAFE MODE's nops).
4. At the first UI pass with MainScreenView (SAFE MODE's question site `0x4002e464` [V: `jsr 0x4011d5d4`], or Wishes'
   UI poll): the question, naming the project's firmware ("PROJECT FROM W0TS WISHES 0.72"): **LOAD PROJECT** opens
   stock's project manager on LOAD; **NEW PROJECT** keeps the empty project. Either disarms the guard; from then stock
   writes the working state as always. UI form: C11.
5. Stock's code that opens LOAD PROJECT / NEW PROJECT: the strings are [V] (`"LOAD PROJECT"` `0x4021985a`, used at
   `0x401aa8b8`; `"NEW PROJECT"` `0x402126f8`, used at `0x40011d5a`, `0x4003ea2a`, `0x400e7ac8`; `"INIT NEW"`
   `0x4021955c` at `0x4009993a`; `"INITIALIZING PROJECT"` `0x402197b0` at `0x4009ec60`); the functions behind them and
   how to call them from our code are **(to measure)**.

When stage 1 goes on as itself, 1.12 + Multitone (Elektron OS 1.12 with the Multitone kernel; pick 0, PLAY → 1.12 + MULTITONE, a failed guest's fallback), the same check with stock's
list would sit in stage 1, in the flash: only if the User says so (C12).

### 6.2 Before a switch (decision 2b)

- **PICK from the web manager while Wishes runs:** the guest receiver (`guestrx.c`, `claude/multitone-s1` [D]) writes
  the root as today, then sets a flag; the next UI pass, if stock's isDirty says so (`0x4002e464`'s call), opens
  stock's own **"SAVE ALL PATTERNS AND / PROJ SETTINGS? Y/N"** [V: strings `0x40216265`, `0x4021627b`, the window
  built at `0x4005f75c..0x4005f852` with ConfirmWindow `0x40112d0e` [V]]. YES runs stock's own save; NO does nothing.
  The pick takes effect at the next power-on: the 7D 03 protocol has no restart command (C19).
- **A switch from inside Wishes:** none exists today (the PLAY list is stage 1's, at power-on, when the old firmware
  no longer runs). If wanted, a FIRMWARE entry in Wishes' settings: the same save question, then PICK and our soft
  reset (SAFE MODE's, proven). Not in the User's list; asked (C19).
- **PLAY at power-on:** nothing can be asked (the old firmware is not running); 6.1 protects the working state on the
  other side.

### 6.3 The LOAD check (a project loaded from a slot)

At the settings LOAD hook `0x400df58c` [V: `322b 00ec`], `wish_settings_load` reads the record's section 1. The hook
runs **while** stock loads (callers of the loader `0x400df050` [V]: `0x40044cfe`, `0x40048eba`, `0x400d6ef6`,
`0x400e1978`, `0x400e2346` (a `bra`); which is which, to measure), so it cannot stop the load. What it does for an
incompatible project is not in the User's decisions of 11-25: C10.

## 7. One sector, one owner: Wishes' settings out of `0x6FF000`

Today [D, `csrc/jump/jump.c`]: `DN2S` at `0x6FF000` (upstream's place) holds bit 0 DIRECT JUMP (upstream's), bit 1
REMOTE CONTROL OFF (`usbcfg.c`), bit 2 LIVE SELECT OFF (`msel/live.c`), bit 3 VOICE BUDGET OFF (`load/load.c`);
`set_flag`/`set_flag_put` serve bits 2.. from `jump.c`.

[S]:
- **`WSET` at `0x5FFD00`** (free: `0x5FFC01..0x5FFFFF` [D, memory-map]): `'WSET'`, version 1, flags (the same bit
  positions 1..3, bit 0 unused, so no bit changes meaning), the same check as `DN2S`. A `_Static_assert` against its
  neighbours, a row in `docs/research/coldfire/memory-map.md`.
- **The move, once:** a new bit 6 in the move record `DN2V` (`csrc/include/dmove.h`), done at `dm_ok` with the others:
  read `DN2S`; if valid, copy bits 1..3 into `WSET`; write `WSET`; set the bit. The old place is never written by the
  move.
- **After it:** `jump.c` reads bits 1..3 from `WSET` only; its `DN2S` writes carry bit 0 and write bits 1..3 as 0
  (upstream's own sector as upstream writes it; whether upstream's `jump.c` keeps unknown bits is to read, U-h).
- **ERASE MOD DATA** gets `WSET` as a new job.
- **Files:** `csrc/jump/jump.c`, `csrc/include/dmove.h`, `csrc/sampler/dmove.c`, `csrc/sampler/erase.c`.

## 8. Erase

[D] ERASE MOD DATA (`csrc/sampler/erase.c`) has 15 jobs (pool, lists, `DN2S`, the library's headers and frames to the
device's end, folders, extension, inserts, DSP copy, the cells, bank lists, SAFE MODE's record, stock's DSP), floor
`ER_FLOOR` `0x5D8000`. [S]:

- **ERASE MOD DATA (Wishes)**: adds `WSET`; the library's frames job ends at the ceiling, plus each `DN2L` extent that
  lies above it (Wishes' samples from before the ceiling; the index is read before job 3 erases the headers); the
  cells: C13.
- **ERASE ALL MOD DATA** (new, in Wishes, beside ERASE MOD DATA, a link command for the web manager (number to allot)
  and the menu): every registered range of every line but STOK's, from the registry table compiled into the build,
  END-relative ranges resolved on this unit; never Multitone's root or slots. Same driver, same TRIM-and-verify loop,
  `er_inside` widened to the registered ranges only.
- **REMOVE FIRMWARE <slot>**: FORGET (7D 03 command 6 [D]: header zeroed, the pick cleared) then TRIM of the slot's
  16,384 sectors; the firmware's data ranges stay (another slot may hold the same firmware).

## 9. The library ceiling (Wishes' `DN2L`)

[D] `lib.c`: the region `0x700000` to the device's end (`BLK_SECTORS` `0x4461C6B0`); `lib_room` is first-fit from
`LIB_DATA` (`0x700105`) up to `BLK_SECTORS`; `lib_in` bounds reads and writes the same way. [S]:

- `CEIL = (BLK_SECTORS - TOP) & ~0x7FF` (1 MiB aligned), computed when `BLK_READY` and `BLK_SECTORS > LIB_DATA + TOP`;
  else `CEIL = LIB_DATA` (nothing new is placed). `TOP` = 1 GiB (`0x200000` sectors, the design's number; C15).
- `lib_room` places new frames below `CEIL` only. Reads keep reaching every existing extent up to `BLK_SECTORS`;
  writes of frames are bounded by `CEIL` (`lib_in` split into a read and a write bound).
- The free space the library reports is counted to `CEIL`.
- Members' top ranges (registry, END-relative) lie in `[CEIL, END)`; a member uses its range only after reading `DN2L`'s
  index and finding no extent there; a unit whose library already crossed the ceiling keeps its samples, and the member
  says its range is taken.
- Risk (C16): upstream's own library code (a DPAT build booted as a guest) has no ceiling.
- **Files:** `csrc/sampler/lib.c`, `csrc/sampler/erase.c`; a host test of `lib_room` at both device sizes.

## 10. Gate steps (Wishes) and checks (Multitone)

| part | step | kind |
|---|---|---|
| descriptor = registry line | **`registry`** (new, static): `MTFW` parsed from the build's MAIN OS, compared with `third_party/multitone/registry` (or a pinned copy) | static, blocking |
| envelope | `unit` (`test/test_wishes_c.py`: v1 read as section 3, v1 kept when only section 3, v2 with a foreign section kept byte for byte, foreign MUST → locked, 488 B limit, fuzzed records → no link); `wishes`, `wishitems` (emulator) extended | existing |
| stamp | `wishitems`: a project SAVE on the UI snapshot → the settings link v2 → its cell → PID/MADE kept, LAST, USES; `MTWS` written after the working-state write | existing, extended |
| boot check | **`wsguard`** (new, `scripts/emu_wsguard.py`, from reset, the +Drive played): compatible → the image read at `0x400f21e4` reached; incompatible → not reached, the `0x405ce858` store skipped, no block write to `0x40000..0x4FFFF` until the answer, the question up; LOAD and NEW each → the next working-state write happens; hostile stamps (CRC, tie, sizes) → a normal boot | **brick-risk**: joins `BRICK_EMU` (the User's OK) |
| save question on PICK | an emulator case on the UI snapshot (USB PICK → the root written → stock's SAVE ALL window; YES → stock's save job; NO → nothing) | on `claude/shared-s1` with the guest receiver |
| settings move | `jump`, `drive` extended (the move once; bits read from `WSET`; `DN2S` bits 1..3 written 0) | existing |
| ceiling | host test of `lib_room`/`lib_in` (both device sizes, extents above the ceiling); `linkread` | existing + host |
| erase | `erase` extended (WSET job; frames to the ceiling + extents above; ERASE ALL MOD DATA's ranges; REMOVE FIRMWARE) | existing |
| stage 1 (if C12 yes) | `emu_multitone_s1.py` case "stock with a foreign working state"; `ship_gate.py --profile stage1` | stage 1's gate |
| Multitone repo | `registry/check.py` + `conformance/tests/test_registry.py`; `check.py --registry` tests (`test_firmware.py`) | CI on PRs |

## 11. Risks

| risk | how bad | what holds it |
|---|---|---|
| the boot check at `0x400cf0f2` faults or hangs (every boot passes it) | **brick-class for a flashed Wishes** (a boot loop until STOP / SAFE MODE); for a guest, dropped after two tries (stage 1) | fail open on every error; two sector reads, bounded parse; `wsguard` hostile cases; `BRICK_EMU` |
| the guard skips the store but a later path writes the empty project over the working state anyway | the other firmware's unsaved working project lost (data, not the unit) | `wsguard` watches every block write to `0x40000..0x4FFFF` |
| the guard stays armed (no answer, a crash) | the working state never written: work since boot lost at power-off | disarmed by LOAD, NEW, or any project load; `wsguard` checks it |
| the settings SAVE hook grows (stamp, USES walk) | a fault on every project save | the hook's bytes unchanged (6 B site, the stub as today); `engine` (SAVE/LOAD) and `wishitems` |
| a v2 record parsed at every item load | a fault at a kit or project load | the parse bounded (lengths ≤ 488, sections sorted, depth 2); fuzzed host tests; bad = no link (stock plays) |
| the settings move rewrites `DN2S` | DIRECT JUMP lost if the move is wrong | the move copies, then writes; `jump`/`drive` steps |
| the ceiling read before the +Drive is up | the library refuses or places too high | `CEIL` only when ready; else nothing new placed |
| stage 1 (flash) grows (C12) | stage 1's code is the brick risk of the whole system | keep it out of the recovery path; `--profile stage1` |

## 12. Conflicts and unknowns: for the User

**Conflicts (design or files vs the User's decisions or the code):**

- **C1** Registry machine types: STOK "0..17" (design and `registry/firmwares.txt`) is wrong; stock is 0..4. Plan:
  STOK 0..4, DPAT 5..49, WISH 50..62.
- **C2** The registry's +Drive notes (kernel at `0x5FFE00`, WISH "less the kernel's part") predate Q5: MBK1
  `0x4D8000..0x5D7FFF`, WISH whole.
- **C3** MBK1's RAM: the design's `0x476F8000..` is SAFE MODE's (Wishes'); stage 1's kernel is `0x47800000..0x47F10000`.
- **C4** The design wants every line's RAM disjoint; members are forks of one another (Wishes carries upstream's RAM
  claims) and only one runs at a time. Plan: members disjoint from MBK1's RAM only.
- **C5** "Foreign machine types" = types a firmware has no engine for (a types-run set), since Wishes runs DPAT's.
- **C6** `spec/identity.md` proposes little-endian; plan: big-endian everywhere.
- **C7** The User's example list keeps `De-Pattern . dn2mk2` out of Wishes' list, though Wishes plays every DPAT type.
  DPAT builds do not stamp, so their projects read as `Elektron . DN2 . 1.11` and open in Wishes anyway; only a future
  stamping DPAT build would be refused. Keep it so?
- **C8** Stock's list is `Elektron . DN2` only, so **every** project last saved by Wishes is "not compatible" for
  stock, even one with stock machines only: every Wishes → stock switch asks LOAD / NEW. Keep, or call a project
  compatible for stock when USES ⊆ stock's types and no MUST section?
- **C9** Design Q7 (11-24: INIT project, working state left alone) is replaced by the 11-25 decision (ask LOAD / NEW);
  the empty project is what is up while the question is asked.
- **C10** The LOAD check for a project opened from a slot: not in the 11-25 decisions. Options: (a) a pre-load check
  (a site in stock's project-load path before the slot is read, to find) that asks before anything loads; (b) design
  2.6: opened, SAVE to that slot refused ("READ-ONLY: SAVE AS A NEW PROJECT"); (c) a notice only.
- **C11** The question's form: stock's ConfirmWindow is YES/NO ("LOAD A PROJECT? Y/N", NO = new); or stock's
  VerticalMenuView with two rows, LOAD PROJECT / NEW PROJECT (stage 1's PLAY list already opens one, `list.c`).
- **C12** Stock as the target (stage 1 boots stock): the check would be new code in the flash (stage 1). Options: (a)
  none in stage 1 (stock opens a Wishes working project as today: machine types above its bound are changed, and saved
  at its next write); (b) in stage 1 for the default and fallback boots, never for STOP (recovery stays exactly
  stock); (c) also for STOP. And whether stage 1 then guards the working state (a new patch in stock: `0x400bb4a0`) or
  only sets EMPTY RESET (the empty project then replaces the foreign working state at once).
- **C13** The cells `DN2W`: they become the kernel's format (design 2.4), but ERASE MOD DATA erases all of them
  today; with other members it would erase theirs. Keep erasing while Wishes is the only writer, and move the cells
  to ERASE ALL MOD DATA once another member writes sections?
- **C14** The magic `DN2B` names two formats (SAFE MODE's record `0x5FFB00`, the bank lists `0x6E0600`).
- **C15** The top reserve above the ceiling: 1 GiB (the design's number)? No member needs top room today.
- **C16** A DPAT guest's library has no ceiling: a member's top range is safe only while no DPAT build fills the
  library past it; members check `DN2L` before each use.
- **C17** 488 B per cell for all of an item's sections: Wishes' project fields + the stamp (~132 B) must fit.
- **C18** Older Wishes builds do not read v2: they lose the project settings' record of a project saved by the new
  build (sounds, kits, patterns, songs stay v1). Accept?
- **C19** A switch from the web manager: PICK only writes the root and takes effect at the next power-on (no restart
  command in 7D 03). Add a RESTART command (soft reset after the save question)? And a FIRMWARE entry inside Wishes?
- **C20** A working state written by a non-stamping firmware (stock, DPAT, an older Wishes) is "unstamped": Wishes
  opens it as today; nothing protects it from a stock that clamps types (C12).

**Unknowns (to measure in stage 2, emulator or static, before the parts that need them):**

- **U-a** Which callers of the settings loader `0x400df050` and saver `0x400df6de` are project LOAD/SAVE, SAVE AS,
  the working-state write, Transfer.
- **U-b** The functions behind LOAD PROJECT, NEW PROJECT and SAVE ALL, and how our code opens them.
- **U-c** The working state's current-bank choice (`0x400f2170..0x400f21b4`) and which header bytes change on every
  write (the stamp's tie).
- **U-d** That after EMPTY RESET + the guard, a LOAD or a NEW writes the working state normally (emulator).
- **U-e** The working-state write site (where `MTWS` is written).
- **U-f** What stock 1.12's sound LOAD does with a type above its bound (`0x400dd3ea` `moveq #6,%d2` [V]).
- **U-g** The size of Wishes' project-settings records today (C17).
- **U-h** Whether upstream's `jump.c` keeps `DN2S` bits 1.. on its writes.
- **U-i** Stage 1's room for the check (its chunk is 9,708 B [D]), if C12 says yes.

## 13. Stage 2 order (after the go), each step with its own test

1. Multitone repo: `registry/firmwares.txt` (final lines, header without "PROPOSAL"), `registry/formats.txt`,
   `registry/check.py`, `registry/README.md`, the workflow, `test_registry.py`.
2. Multitone repo: `spec/identity.md` (big-endian, `MTFW`, types run), `spec/envelope.md` (link v2, sections, stamp,
   `MTWS`), `conformance/mtkit/identity.py`, `check.py --registry`, tests.
3. Wishes: the `MTFW` descriptor (`src/dnfw/mods/mtfw.py`) and the `registry` gate step.
4. Wishes: the envelope (host tests, then `wishes`, `wishitems`).
5. Wishes: the stamp and `MTWS` (U-a, U-e, U-g first).
6. Wishes: the boot check, the guard, the question (U-b, U-c, U-d first) → `wsguard`.
7. Wishes: the settings move (U-h first) → `jump`, `drive`.
8. Wishes: the ceiling → host test, `linkread`.
9. Wishes: ERASE ALL MOD DATA, REMOVE FIRMWARE → `erase`.
10. `claude/shared-s1`: the save question on PICK; the stage-1 check if C12 says so.
11. One build: preflight group, then the brick-risk steps (`boot`, `safeboot`, `machines`, `engine`, `fuzz`, `wsguard`,
    ...), as rule 2 says; emulator runs only through the shared runner (`worktrees/mt-agents/emu.sh`).

## 14. The User's decisions on this plan (2026-11-25), and stage 2's state

Decisions: C10/C11 a slot project not compatible is asked about **before** it loads, with stock's YES/NO
ConfirmWindow ("MADE WITH <NAME> <VER>" / "OPEN READ-ONLY?": YES opens it and refuses SAVE over its slot, NO does
not open it). C12/C8: stage 1's stock 1.12 is a **full member, the reference implementation** (it stamps, checks,
asks), **except STOP held at power-on (recovery): plain stock, no check, no question**. C13: ERASE MOD DATA erases
only this firmware's formats and sections; ERASE ALL MOD DATA every firmware's; REMOVE FIRMWARE one slot. `wsguard`
is a brick-risk step (blocking, and in the stage-1 profile). C1-C4, C6, C14: the plan's corrected values. C15: 1 GiB.
C16, C17, C18, C19 accepted (a 7D 03 RESTART command is a follow-up).

Consequence found while building: stock 1.12 stamping projects needs the cells, so the cells (`DN2W`,
`0x5D8000..0x5EE7FF`) are now the kernel's format (registry line 1), implemented by Wishes and by stock.

Built (`claude/shared-data`, host-tested; the emulator steps below as listed):

| part | where | tested |
|---|---|---|
| registry lines, `formats.txt`, `registry/check.py`, PR workflow, `check.py --registry`, specs | Multitone `claude/shared-data` | 57 kit tests (unittest) |
| the shared record: link v1/v2, sections, a foreign section kept, a foreign MUST locks | `csrc/mtdata/record.c`, `csrc/wishes/{tlv,table,store}.c`, `csrc/matrix/atten.c` | `test_mtdata_c.py`, `test_wishes_c.py` (6 new) |
| the stamp at every settings SAVE; the `MTFW` descriptor from the registry line | `csrc/mtdata/stamp.c`, `csrc/wishes/stampw.c`, `src/dnfw/multitone/` | `test_stampw_c.py`, `test_mtfw.py` |
| settings bits 1..10 moved once to `WSET` | `csrc/jump/jump.c` | `emu_jump.py --scenario move` (gate `jump`), `emu_scope.py` |
| the library ceiling | `csrc/sampler/lib.c` | `emu_erase.py` regions; no host model of `lib_room` yet |
| ERASE MOD DATA: `WSET`, to the ceiling, the cells' look | `csrc/sampler/erase.c`, `store.c` byte 19 | `emu_erase.py` ("another firmware's cell") |

Not built yet (each needs stock sites measured in the emulator first):

- the `MTWS` stamps after stock writes a place: the working state's writer is `0x400f1f8a`, reached through the thunk
  `0x400dbde4 jmp 0x400f1f8a` [V] (a 6-byte site: the stamp can follow the write in the same task); a slot's writer
  is `0x40040190(project, slot, cb)` [V] (Wishes hooks its entry; its exit, or whether it runs in the UI task, to
  measure);
- the boot check at `0x400cf0f2` (`sm_late`'s site) with EMPTY RESET and the guard at `0x400bb4a0`, the LOAD / NEW
  question, the `wsguard` step;
- the pre-load check of a slot project and the read-only SAVE refusal (sites to find: U-a, U-b);
- the save question on PICK (`guestrx.c`, on `claude/shared-s1`) and stage 1's reference member (`claude/shared-s1`);
- ERASE ALL MOD DATA and REMOVE FIRMWARE (UI and link commands).

### 14.1 The working project's guard and the stamps after stock's writes (2026-11-26, `claude/shared-a1`)

Measured in stock 1.12's MAIN OS (the objdump listing):
- **The working project is written at power-off**: the power-fail interrupt (0x400019e6 dispatches 0x4058e574) runs
  0x400f19b4, which writes the 12,890,388 B image at 0x405ce85c by the driver's DMA into the bank 0x40296048 names
  (0 = bank A 0x40000, 1 = bank B 0x48000), then zeroes the old bank's first byte. 0x40296048 is -1 (no write)
  until the application task calls 0x400f2008 at 0x4002f170 (current + 1 & 1). 0x400dbde4 -> 0x400f1f8a is only the
  OS upgrade's ("ERASING FLASH...", 0x401091a4). At power-on (0x400f2168) bank A is current when its 256 B header
  checks (0x400bb5e8: 'COKi', the word at +12 at most 240, the sum at +4), else bank B; 0x405ce858 only asks the
  start-up's "Write project MRAM" job (0x4002cff0) to serialise the project into the RAM image.
- So the **working stamp is written ahead** (the UI poll, every 2 s when changed): tie = the first sector of the bank
  the power-off write will fill. At power-on it counts only when its tie is the current bank. Not caught: a
  firmware without the kernel running two sessions in a row after ours (it lands on the same bank again).
- **The hold** (an incompatible working project): boot flag bit 0 (EMPTY RESET), and BOTH 0x400bb4a0 (the MRAM
  request) and 0x4002f170 (the bank pick) held back until the answer; holding 0x400bb4a0 alone would not stop the
  empty project being written over the other firmware's at power-off.
- **The question** (since 2026-12-16, the User: "a popup, with two options, and select up down and yes") is a list:
  stock's MultiChoiceWindow (`0x40118492`, SYSEX SEND's "SELECT INTERFACE" window) in its vertical form, its vtable a
  copy in our chunk (`mt112_q_vt`) whose key entry drops NO (stock's NO would close it with no answer). Title
  "<NAME> <M.m> PROJECT:", rows LOAD A PROJECT (lit first) and START NEW (DROPS IT); UP / DOWN move, YES takes the lit
  row, NO does nothing. START NEW releases the hold (stock's empty project is the working one from then on); LOAD A
  PROJECT closes the window and keeps the hold until stock's own LOAD PROJECT or NEW PROJECT succeeds (Wishes: the
  counts in `csrc/sampler/hooks.S`). Opening the LOAD list from our code (ProjectMenuView's action 0x401ab704 with
  MainScreenView as its parent) hung the UI task in the emulator, so the user opens it from stock's PROJECT menu.
  Saving first is not possible at power-on (this firmware cannot open the other's project); it stays untouched on
  the +Drive while held (power off: still there for its own firmware to save). While held after LOAD A PROJECT, work
  on the empty project is not written at power-off. (Until 2026-12-16: stock's ConfirmWindow, "MADE WITH <NAME>
  <M.m>" / "NEW PROJECT? NO: LOAD", YES = NEW, NO = LOAD; the User found it confusing.)
- **A slot's stamp** after stock's slot write 0x40040190 returns true (its one exit 0x40040282), tie = the CRC-32 of
  the slot's first sector read back (A2's rule).
- Code: `csrc/mtdata/boot.c` (plain), `boot112.c`/`boot112.S` (stock 1.12 glue, Wishes and stage 1), Wishes' side
  `csrc/wishes/bootw.c`; host tests `test/test_mtboot_c.py`; the gate step `wsguard` (`scripts/emu_wsguard.py`).
- **Unsaved changes** (the User, 2026-11-26): stock keeps an "unsaved changes" byte at 0x405ce89a, the image's
  offset 0x3E. It sits inside the bank header's sum and in the first 32 KiB chunk, which the power-off write copies.
  - Read by: 0x400bb870. Stock's LOAD warning ("ANY CHANGES WILL BE LOST") reads it through 0x4003ebbc.
  - Written only by: 0x400bb82c, called from 0x4003ebe2(project, flag).
  - Set to 1 only by: the project's change listener 0x4005e0fe (0x4005e116), connected at 0x40061edc.
  - Cleared by: the saves 0x40040368 and 0x4004063a, NEW 0x40042afe, a LOAD that succeeds 0x40042ede, and the
    empty project 0x400bb464.
  - Emulator, wsguard part d: SAVE clears it through 0x4003ebe2. A knob turned on the UI snapshot never reached the
    listener, so "an edit sets it" is read from the listing only.
  - At power-on the held project's header byte picks the title: "<NAME> <M.m> LEFT AN" / "UNSAVED PROJECT:" (two
    lines; until 2026-12-16 "<NAME> <M.m>: UNSAVED" / "NEW LOSES IT. NO:LOAD"). The rows do the same as when saved.

### 14.2 Stage 1's stock 1.12 as a member (2026-11-26, `claude/shared-s1`)

- **Identity:** registry line 0 (STOK): `Elektron . DN2 . 1.12`, number 0, its own types 0..4 and only those run, its
  open list stock's own (`Elektron . DN2 . 1.0 . 1.12`), the kernel's formats it implements (MTRO, MTSL, MTWS, DN2W).
  Built from the registry by `dnfw.multitone.mtfw.stock_descriptor()` and compiled into the kernel chunk as
  `MT_FW_DESC` (`scripts/gen_multitone_code.py`); `test/test_mtfw.py` checks it against line 0.
- **The kernel chunk** now carries the shared C (`csrc/mtdata`: record, stamp, boot, boot112, slotchk, slotchk112,
  through the wrappers `csrc/multitone/s1rec.c`, `s1stp.c`, `s1bootc.c`, `s1boot.c`, `s1slotc.c`, `s1slot.c`, which
  rename mtdata's `mt_crc32`: kernel.c has its own) and stage 1's glue (`s1member.c`); it stays below the mark
  `0x47F0FF00` (the generator refuses otherwise and prints the room left).
- **The UI loop's edit stays, for the member alone:** `0x4002e464` (`jsr 0x4011d5d4`, isDirty) -> `jsr mt1_poll`
  (`s1member.c`): stock's isDirty, then A1's question and stamps, A2's slot LOAD after its YES, the cells. The fast
  PLAY menu (`claude/mt-progress`, `menu.c`, multitone-list.md section 9) took the firmware list off stock's UI; this
  edit no longer opens anything of its own.
- **Member or plain stock:** `mt1_late` sets `mt1_mem.member` on every boot but STOP held (`mt1_member_boot`). Every
  member hook returns as stock when it is 0: the settings stubs, `mt1_member_late` (A1's boot check, run after
  `mt1_late` from `mt1_hook`, before stock reads the working project), `mt112_self` / `mt_me` (no identity: no slot
  stamp, no slot check, nothing read), the UI poll's member work. STOP held is plain stock: no stamp, no check, no
  question.
- **The project stamp** (`s1member.c`): the settings' LOAD `0x400df58c` and SAVE `0x400df89e` (Wishes' two sites, the
  same replays); the record's 14-byte link at stored + 544, the record in a cell DN2W (store.c's layout, placement and
  check; kind 5). LOAD remembers the link and the UI loop reads its cell; SAVE stamps a copy (`mt_stamp`: PID and MADE
  at the first stamped save, LAST = stock 1.12, USES = the live kits' types and the record's sections), writes the
  link and queues the cell for the UI loop. Another firmware's sections are kept byte for byte. A record not read
  (its cell missing, a read failed) is never guessed: its link is written back as loaded.
- **Sites added to stage 1** (`dnfw.mods.multitone.MEMBER_EDITS`): `0x400df58c`, `0x400df89e` (the stamp),
  `0x400bb4a0`, `0x4002f170`, `0x40040282` (A1's hold and slot stamps), `0x4009dd8c`, `0x4012d888` (A2's slot check and
  read-only slots), `0x40042ed2`, `0x40042af0` (stock's LOAD and NEW counted: `mt112_switched`, A1's release).
- **REMOVE FIRMWARE's side** (`guestrx.c`, both builds): `mt_forget(slot)` (command 6's code; it and the receiver
  each set a flag, then look at the other's, so they never share the sector buffer at once) and `mt_booted_slot()`
  (0 in stage 1). In Wishes the receiver answers held (status 4) from link 71's request through the removal's erase
  and read-back, as during ERASE MOD DATA.
- **No save question before a switch** (2026-11-26, with the fast PLAY menu): the menu runs at the decision point,
  before stock's UI, so no ConfirmWindow can be shown there, and none is needed. The previous session's working
  project, its unsaved byte (`0x405ce89a`, the image's `0x3E`) included, is in the +Drive bank stock wrote at
  power-off; the next firmware's power-on check (14.1) holds it and warns UNSAVED when it cannot open it. The same
  decision as for a USB PICK (below). (An earlier `claude/shared-s1` build asked "SAVE THE PROJECT / BEFORE
  SWITCHING?" over the stock-UI list, `s1ask.c` and the gate steps `list:saven` / `list:savey`: removed with that
  list.)
- **A USB PICK** (7D 03 command 5) is received in the MIDI task, which never asks on screen, and takes effect at the
  next power-on (no restart command, C19): nothing is asked at the PICK, in Wishes and in stage 1. The working
  project stays as stock writes it at power-off, and the next firmware's boot check (14.1: the hold, then LOAD / NEW)
  keeps it untouched on the +Drive when that firmware cannot open it.
- **Not in stage 1:** ERASE ALL MOD DATA and REMOVE FIRMWARE (Wishes' menu and link commands; stock has no such menu).
