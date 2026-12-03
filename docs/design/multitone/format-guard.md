# MULTITONE: the format guard (stock asks before it formats the +Drive)

Design of 2026-11-27. Stage A: the design. Stage B1 (the same day): the User's answers folded in, stock's factory
content alone read (section 8), the firmware checks at install (section 9). Nothing built that ships, the DN2 not
touched. Base: `main` `6034bc40` (`a1d1937d`: the route without the reset withdrawn, `nobs.c` no longer built,
RESTART added). Follows `docs/research/storage/drive-wipe-2026-11-27.md` (why stock 1.12 formatted the +Drive on 11-27).

Marks: **[R]** read in the code (stock 1.12 MAIN OS, `scratch/dup-study/stock112.dis`, base `0x40000400`; or ours);
**[E]** seen in the emulator (stock 1.12 from reset, digikit `emu.dspboot` through `scripts/emulib/quickboot.py`, the
bench container on the Mac, 2026-11-27, probe `fgprobe.py` below); **[U]** seen on the DN2, as a repo document
reports it (cited); **[I]** inferred, not read or measured.

## Stages B2 to B4: what was built (2026-11-28)

Built as designed, with these differences (each for a reason given here):

- **Files.** The question is `csrc/multitone/fmtguard.c` (`mt1_fg_guard`, mt1_late's first step); the boot task's check
  and `mt1_fg` are `csrc/multitone/fgstate.c` (`mt_fg_state`), apart because the kernel's guest patch needs only them
  and the emulator's own kernel builds (`emu_multitone_p3.py build_kernel`, the guest-p8 step) link kernel.c with it
  alone. The check table is `csrc/multitone/fgsites.h` (kernel.c and guestrx.c).
- **menu.c is not touched.** fmtguard.c has its own small sampler, clock and page sender (the same code as menu.c's,
  about 1 KB): the PLAY menu, proven on the DN2, keeps its exact bytes. The chunk: 42,672 B (+5.7 KB), 22,608 B below
  the mark.
- **The screen.** A row is 21 characters, so the countdown has its own row (page 0): `NO BY ITSELF IN 60 S`.
  `NO: KEEP, NO +DRIVE` is page 2. YES shows `STOCK 1.12 FORMATS` / `THE +DRIVE NOW` (the factory content: `STOCK
  1.12 INSTALLS` / `ITS FACTORY SOUNDS`) instead of a blank screen: the format runs for a while before stock draws.
  NO shows `+DRIVE KEPT,` / `NOT MOUNTED` for 1 s. The keys that must be let go before a press counts: YES, NO, UP,
  DOWN, PLAY, STOP.
- **The test question is in the build, not in a TEST variant**: STOP and NO held at power-on on a +Drive where
  nothing would be asked show the question titled `FORMAT GUARD TEST`; YES there acts as NO (`TEST: NOT FORMATTED`,
  `+DRIVE KEPT,` / `NOT MOUNTED`), so the User can see the screen, the countdown, the keys and a boot without the
  +Drive with the one build that is gated. A real question always wins over the test one.
- **The kernel checks the anchors too** (every entry of fgsites.h for a 1.12 guest, beside R1, U and FG): the
  resident `mt_fg_state` calls stock's 0x4012D484 and uses the flags word and MT_READY in the guest.
- **The receiver** (protocol 4): the checks ride in END's read-back as designed (HEADER, PRODUCT, VERSION, ENTRY,
  SITE 1..3, ANCHOR 1..6, RAM); BEGIN, BEGIN2 and END answer the reason word; BEGIN (v1) is refused (V1). RAM index
  1..16 is the CODE chunk's place in the area, 0x81..0x84 an area that cannot be read inside the image.
- **The tests.** `scripts/emu_multitone_fg.py` (26 cases, gate steps `fg:<case>`; fg_func3_yes, fg_factory_yes,
  fg_pick_yes and fg_drill added); the receiver's cases are `emu_multitone_rx.py --checks` (gate step `rx-checks`):
  BEGIN2 and END through the protocol, the payload placed on the card by the test (the WRITEs' path is the `rx`
  step's, now a v2 install), one firmware per check (stock 1.12's first 1.25 MiB of MAIN OS and its container's head,
  one byte changed), stock truncated and the --guest Wishes build taken. Wishes' receiver is the same file; no
  emulator step runs it in Wishes (its quick checks only). Every stage-1 card has the store header
  (`scripts/drive_card.py`; the boot step's bounce card, the s1, fm, nobs, panelquiet, guest2x cards, wsguard's
  sector dict; `emu_multitone_s1.py`'s run 2 and direct boot get a formatted empty card instead of none).
- **The kit** (`~/GitHub/multitone/conformance`, its own commit): site-FG, the anchors, stock-base
  (`mtkit/stock112_sectors.crc`, `mtkit/stockbase.py`), store-writers, `receiver_reason` (the receiver's checks, for
  the fake DN2 of protocol 4); `docs/protocol-7d03.md` section 2.8 and PROTO 4. The page (site/) is the builder &
  manager session's: section 9.4 is its list.

## The User's decision (2026-11-27)

At power-on, when stock 1.12 is about to format the +Drive, stage 1 asks first instead of letting stock wipe it:

- **FORMAT**: stock formats, as today.
- **NO**: the +Drive stays untouched, and stock goes on without it, unmounted.

The User's answers to stage A (2026-11-27):

1. **FUNC + 3** (the bootstrap's factory reset) is asked too, titled FACTORY RESET ASKED; FORMAT runs it (4.3).
2. **After NO the +Drive is off for that session** (`MT_READY` cleared), as designed. No read-only mode.
3. **Guests:** instead of deciding at boot what to do with a guest whose bytes at `0x4002ED5E` are not stock's, **a
   set of firmware checks runs when a firmware is received for install**, twice: in the web installer/manager (the
   builder & manager session owns `site/`; this note gives it the list) and in Multitone's own 7D 03 receiver
   (`guestrx.c`, shared by stage 1 and Wishes), which refuses at BEGIN2 or END with status 1 and a reason. The same
   checks go into the conformance kit (`~/GitHub/multitone/conformance`). Section 9.
4. **Stock's factory content alone** (flags bit 1 without bit 4): check first whether it can overwrite the User's
   presets, kits or projects; if it can, it gets the same question. **It can** (section 8): it is asked.

## 0. The short answer

- **The question is asked at stage 1's decision point** (`0x400cf0f2`, `mt1_late`), before anything of stock's
  +Drive start-up has run. There stage 1 **predicts** stock's verdict from the same three inputs stock will use
  (sector 0's first word, the bootstrap's flag bit 4, the working-state record's reset bit) and, when stock would
  format, draws the question with its own panel drawing and reads YES / NO itself, as the fast PLAY menu does.
- **NO = `MT_READY` (`0x4461C68C`) cleared**, and flag bits 4 and 1 cleared. With the driver's ready word at 0, stock
  skips the mount, `0x4012d484` returns 0, the boot task takes its no-format path, and every +Drive read, write and
  TRIM is refused by the driver [R, E]. Nothing else changes in stock.
- **A second, silent check in the boot task** (`0x4002ed5e`, the call of `0x4012d484`, replaced by a C function that
  calls it): if stock's real verdict is "format" and this boot has no FORMAT answer, it applies the same NO there
  and then. It catches every case where the prediction and stock's own reads disagree (the 11-27 failure was a read
  that may not have returned what the card held). **No answer, a failed read, a timeout, anything unexpected: the
  data is kept.**
- **Guests:** stage 1 asks before it chains, and does not chain on a boot where it asked. Inside a guest the boot
  task's check is put in by the kernel (a third patch beside R1 and U, `0x4002ED5E`): **a guest never formats at
  boot**, and never installs the factory content at boot. This covers stock 1.12 guests and every Wishes guest, old
  builds included, with no change to Wishes. A guest whose bytes there are not stock's is refused at install by the
  firmware checks (section 9), and refused at boot by the kernel as R1 and U are today (fail open to stage 1, which
  is guarded).
- **FUNC + 3** (the bootstrap's factory reset): asked, titled FACTORY RESET ASKED; FORMAT runs it (the User, 11-27).
- **The factory content alone** (flags bit 1: stock's factory project, 427 presets and 14 kits written over slots
  that may hold the User's): asked, titled FACTORY SOUNDS ASKED; YES runs it, NO is the same NO (section 8).
- **Size:** about 300 lines of C (one new file), one more stage-1 edit, one more kernel patch, the receiver's
  checks (about 120 lines in `guestrx.c`), one new emulator script with 20 cases, the receiver's cases in its
  emulator step, a fixture change for every existing stage-1 emulator card (they have no store header, so they would
  all meet the question), and the kit's new checks. About 2 to 2.5 days of agent work plus the stage-1 gate
  (section 7).

## 1. The order of events

### 1.1 What stock does, in order [R, E]

The boot routine (single path, before the scheduler hands the CPU to the boot task):

| step | address | what | +Drive |
|---|---|---|---|
| 1 | `0x400cf09a..0x400cf0ee` | the eMMC set-up (`0x4012bddc` pin test, `0x4012be52` init, `0x4012c438`, `0x4012c620`); `MT_READY` set at `0x4012c3b4` | init only |
| 2 | **`0x400cf0f2`** | **the decision point** (stage 1's `mt1_hook`: `mt1_late`, `mt1_member_late`, then the DSP upload, back to `0x400cf0f8`) | stage 1's reads |
| 3 | `0x400cf102` -> `0x400f2168` | the working-state record: bank A (`0x40000`) 256 B, else bank B (`0x48000`); its word +0x14: bit 1 -> flags `|= 0x92` (bit 4: format + factory), bit 0 -> flags `|= 2`; no valid bank -> `0x400f2022` (a `COKi` in the NOR moved to the +Drive) else defaults (flags `|= 4`) | reads; writes only in the NOR move |
| 4 | `0x400cf24e` -> `0x4002e8d0` | the boot task `0x4002ed34` created (priority 6) | - |
| 5 | `0x4002ed56` -> `0x4018e0a8` -> `0x4012d614` | the MmcFs singleton built: **when `0x4012c48c` sees `MT_READY` set**, the mount `0x4012d4e6` reads 8 B of sector 0 and the 400 B bitmap at `0x800` | reads |
| 6 | `0x4002ed5e` | `0x4012d484`: 0 not mounted, 1 mounted without `0xBEEFBACE`, 2 with it | - |
| 7 | `0x4002ed66..0x4002ed76` | format if state 1, or if flags bit 4; else `0x4002fbe0` (factory content alone if flags bit 1) | - |
| 8 | `0x4002edba` -> job `0x4002ea7c` | `0x4012f612` FORMAT, `0x4012f8e8` factory content | **writes** |

The emulator, stock 1.12 from reset with the intro skipped as Wishes skips it (`0x400CF11C`, NOINTRO), a card of
zeros [E]:

| order | site | `MT_READY` | flags |
|---|---|---|---|
| 0 | `0x400cf0f2` decision point | 1 | `0x00000000` |
| 2 | `0x400cf102` record read (reads `0x40000`, `0x48000`, 256 B each) | 1 | `0x00000000` |
| 3 | `0x400cf108` record read returned | 1 | `0x00000004` (defaults) |
| 4, 5 | `0x4002e8f8` boot task created, `0x4002ed34` its entry | 1 | |
| 6 | `0x4012d4e6` the mount (reads sector `0x0`, 8 B into `0x44789a60`; sector `0x800`, 400 B) | 1 | |
| 7, 8 | `0x4002ed5e`, `0x4002ed64`: `0x4012d484` -> **1** | 1 | |
| 9, 10 | `0x4002ed7a` format path, **`0x4012f612` FORMAT** | 1 | |

The same with `0xBEEFBACE 00000001` in sector 0: `0x4012d484` -> **2**, `0x4002fbe0`, no format [E]. The decision
point came at 26.9 M instructions in earlier measurements (`docs/design/multitone/multiboot.md`, U13), the mount at
472.7 M through stage 1's fallback path (`docs/research/storage/drive-wipe-2026-11-27.md`, section 3).

**So the decision point runs before stock reads anything of its store, and long before the mount and the format
decision. Nothing is written to the +Drive by stock before step 8**, except step 3's NOR move, which runs only when
neither bank holds a valid record and the NOR still holds an old `COKi` (an instrument that has run 1.12 has moved
it already [I]); it erases the NOR copy only after every +Drive write succeeded (`0x400f20c4`, `0x400f20ec`: a failed
write returns -1 before the erase) [R].

### 1.2 Where the question sits

Three places were weighed:

| site | inputs final? | drawing and keys | verdict |
|---|---|---|---|
| the decision point `0x400cf0f2` (in `mt1_late`) | sector 0 and bootstrap bit 4 yes; the record's bit 1 must be read by us (step 3 has not run) | stage 1's own (msg.c, menu.c), proven on the DN2: "the menu worked" (`CHANGELOG.md`, `DN2multitone_s1_fastmenu`) [U] | **the question** |
| after the record read, `0x400cf102` | all flags final | the same context [I] | possible, but step 3 may already have written (the NOR move) and it is a new site for nothing the decision point cannot read |
| the boot task `0x4002ed5e` | exact (stock's own verdict) | a task, the scheduler running, the intro task drawing; no proven drawing there | **the silent check only** |

The design uses the first for the question and the third for a check that never draws or waits.

## 2. The prompt

### 2.1 When it is asked

`fg_predict()` at the start of `mt1_late`, before STOP, PLAY and the root (a STOP boot is when the User is in
recovery: that is when the guard matters most; the 11-27 wipe was a fallback boot of stock):

```
if !MT_READY                         -> nothing to ask (stock cannot mount; the boot task's check clears bit 4)
read sector 0 (512 B, stock's driver 0x4012C87A, up to 3 tries)
   failed                           -> nothing to ask; the boot task's check decides (it keeps the data)
want = FG_NOHDR    if word 0 != 0xBEEFBACE                      (stock's 0x4012d484 would return 1)
     | FG_RESET    if FLAGS (0x40287a60) & 0x10                  (the bootstrap: FUNC + 3)
     | FG_SERVICE  if the current bank's record +0x14 has bit 1  (boot.c mt_ws_current; stock's 0x400f21b8)
     | FG_FACTORY  if FLAGS & 0x02, or the record +0x14 has bit 0 (the factory content alone, section 8;
                                                                  the record's bit 0 -> flags |= 2 at 0x400f21d4)
want == 0                            -> nothing to ask
```

The record is read as stock reads it (bank A if `mt_ws_header_ok`, else bank B, else none); `boot.c` already has the
code (`mt_ws_current`, `mt_ws_header_ok`) [R]. Where our reading and stock's could differ (stock takes bank A when
the read itself fails, `0x400f2196` -> `0x400f224a`, and uses whatever the buffer holds) the boot task's check
covers it.

### 2.2 How it is drawn and read

The same means as the fast PLAY menu (menu.c) [R], which worked on the DN2 [U]:

- the frame through stock's own group sender `0x40131F04` and show `0x40131EEC`, each group also into stock's BACK
  buffer `*0x402A10CC`; stock's UART ring tested for room first (`ring_room`), never a blocking send;
- the keys from stock's button state `0x445A2E30` (YES channel 1 bit 1, NO channel 1 bit 3), kept by stock's panel
  interrupt; DMA timer 0 (`0xFC07000C`) for time; a key counts once stable for 20 ms;
- **keys held at power-on never count**: the question waits until every key is released (as the menu waits for
  PLAY), then counts presses only;
- a bounded poll count (`MT1_FM_SPINS`) ends it whatever the clock does.

The screen (8 pages, menu.c's layout: a title row, seven rows; 21 characters a row):

```
+DRIVE NOT FORMATTED          (FG_NOHDR)  /  FACTORY RESET ASKED  (FG_RESET, FG_SERVICE)
DATA FOUND ON IT              (or: IT LOOKS EMPTY; section 4.1)

YES: FORMAT IT
  ERASES PROJECTS,
  SOUNDS AND KITS
NO: KEEP, NO +DRIVE   60
```

The factory content alone (FG_FACTORY without the others; section 8):

```
FACTORY SOUNDS ASKED
YES: WRITES OVER
  PROJECT 1,
  SOUNDS A1-B171,
  KITS A1-A14
NO: KEEP, NO +DRIVE   60
```

(The slot names are stock's: project slot 0, presets 0..426 = bank A 1..256 and bank B 1..171, kits 0..13 = bank A
1..14; the 21-character rows are checked when built.) When FG_FACTORY comes with FG_NOHDR, FG_RESET or FG_SERVICE,
the format screen is shown: the format erases everything anyway.

The last row counts down the seconds. To keep the code small, menu.c's key sampler, debounce, clock and page sender
become shared helpers (`menu.c` keeps its behaviour; the gate's `s1:fm_*` steps prove it unchanged).

### 2.3 The answers

| answer | what stage 1 does | this boot |
|---|---|---|
| **YES (FACTORY, the factory content alone)** | `fg.answer = FORMAT` (one answer: "stock may write what it asked"); as FORMAT below | stock 1.12 (stage 1 itself) installs its factory content (section 8); no chain |
| **YES (FORMAT)** | `fg.answer = FORMAT`; screen cleared; `return nothing(MT1_WHY_FMT_YES)` (new why 15) | stock 1.12 (stage 1 itself) formats and installs its factory content; no chain (section 4.4); the root and Multitone's range are untouched (the format TRIMs `0x411000` sectors from stock's projects, presets and kits [R constant at `0x4012f672`; map in `docs/research/storage/drive-storage-research.md`]) |
| **NO** | `fg.answer = NO`; `MT_READY = 0`; `FLAGS &= ~0x12`; "+DRIVE KEPT, NOT MOUNTED" for 1 s; `return nothing(MT1_WHY_FMT_NO)` (16) | stock without its +Drive; nothing written |
| **no key for 60 s** | as NO (`fg.end = TIMEOUT`) | as NO |
| **the poll bound** | as NO | as NO |

After NO `mt1_member_late` -> `mt112_boot` sees `drive_ok()` false and fails open (`boot112.c` line 106) [R]: no
hold, no stamps. Nothing is written to the +Drive by stage 1 on a guarded boot (no root write, no `last_why`). The
next power-on asks again, until the User answers FORMAT or the card reads right again.

## 3. NO: why `MT_READY = 0` is enough, and what reads the result

### 3.1 Every reader of `0x4012d484` [R]

| caller | uses |
|---|---|
| `0x4002ed5e` the boot task | `== 1` -> format; else bit 4 -> format; else no format |
| `0x4012db3e`, `0x4012dc22`, `0x4012ddb8`, `0x4012e1c4`, `0x4012e31e`, `0x4012ee7c`, `0x4012f166` (MmcFs) | `== 2` or refuse |
| `0x40130c0e`, `0x40130d0e` | `== 2` or refuse |

**Only the boot task tells 1 from 0**; the nine others refuse anything but 2. So "unmounted" (0) and "not formatted"
(1) are the same to all of stock but the format decision.

### 3.2 What `MT_READY = 0` does [R, E]

- `MT_READY` is set in one place only, the init `0x4012c3b4`, run once from the boot routine; it is cleared at the
  init's start `0x4012be6c` [R]. Cleared after the init, it stays 0 for the session.
- `0x4012d614` builds MmcFs and calls the mount only when `0x4012c48c` (a test of `MT_READY`) passes
  (`0x4012d760..0x4012d772`) [R]: **no mount, mounted byte 0, `0x4012d484` = 0** [E: the mount was not reached,
  `0x4012d484` returned 0, the boot task went to `0x4002fbe0`].
- The block driver tests `MT_READY` first in its read `0x4012c8e2`, write `0x4012cac8` and TRIM `0x4012c7b4` [R,
  the drive-wipe study]: every direct writer (the power-off working-project write `0x400f19b4`, `#RECEIVE_AUDIO`, the
  record writers, stage 1's and Wishes' own) is refused.
- Step 3's record read fails, so stock takes its defaults (flags `|= 4`, an empty project) [E: flags `0x4`]; the NOR
  move, if it ever ran, would fail its first write and leave the NOR copy as it was [R].
- This is the state of the 11-26 guest boots whose drive did not come up: stock ran on, PRESETS empty, the manager
  showing bank A 0 of 256 (`docs/research/storage/drive-wipe-2026-11-27.md`, "What happened") [U, reported].

The probe's run-on cases (section 6.1) take this 3 G instructions past the boot task without a fault or a single
write or TRIM call [E].

### 3.3 The flag bits

- bit 4 (format + factory) and bit 1 (factory content alone) are cleared on NO. Bit 4 is the only other way into
  the format (`0x4002ed6c`); bit 1 alone posts the factory content job (`0x4002fbe0`: d4 = 0, d5 = bit 1), which
  writes over the User's slots (section 8). Bits 4 and 1 are otherwise read only by the job's tail (`0x4002ebe8`:
  bit 1 -> the live project replaced by the factory one) and by the record read (`0x400f21dc`: bit 0 or 1 -> the
  working state not loaded) (18 references read) [R]. Bit 1 cleared at the decision point therefore also lets the
  record read load the working state as usual; on NO the read fails anyway (`MT_READY` 0).
- Bit 7 of `0x92` (set with bit 4 by a service-armed record) is left: its only reader is `0x400f1f28`, inside
  the working-state record code (between the bank read `0x400f17ce` and a write `0x400f1820`) [R], not the format.
  What it selects there is not read.

### 3.4 The boot task's check (`mt_fg_state`)

`0x4002ED5E` `jsr 0x4012d484` (`4eb94012d484`) becomes `jsr mt_fg_state`. A C function with stock's signature (the
MmcFs object at 4(sp), the result in d0; stock's `0x4012d484` is C too and clobbers d0-d1/a0-a1, and the boot task
writes d1 and a0/a1 before reading them, `0x4002ed66`, `0x4002edba`, `0x4002edbe`) [R]:

```
u32 mt_fg_state(void *fs)
    r = 0x4012d484(fs)
    if ((r == 1 || FLAGS & 0x12) && fg.answer != FORMAT):      (in a guest: answer is never FORMAT)
        if r == 1: MT_READY = 0, r = 0                          (the store unformatted: nothing may write it)
        FLAGS &= ~0x12                                          (no format, no factory job)
        fg.late = r_before | flags_before << 8                   (for PEEK and the gate)
    return r
```

- State 2 with an unexpected bit 4 or bit 1 (the record read differently from our prediction): the format or the
  factory content is stopped, the +Drive stays mounted and in use (it is a good store); the record keeps its armed bit (only
  `0x400bbc70`, after the job is posted, clears it) so the next power-on predicts it and asks.
- Late NO with state 1: the mount happened (reads only); `MT_READY = 0` from here on stops every write.

## 4. Edge cases

### 4.1 A new or blank card (FORMAT is right)

Sector 0 has no header -> asked. The User presses YES. To help the answer, row 2 says whether data is there:
"DATA FOUND ON IT" when any of these reads valid: Multitone's root (`mt1_root_read`), a working-state bank header
(`mt_ws_header_ok`), project slot 0's header magic at `0x58000` (`0xBEEFBACE`, the slot header layout in the storage
research); else "IT LOOKS EMPTY". Three reads, all of which stage 1 already makes or can make with the same driver.
The default stays NO for both: a blank card asks once more at the next power-on, which costs one key press.

### 4.2 A card that is not ready

- `MT_READY` 0 after the init (the pin test, the init or `0x4012c620` failed): stock never mounts, `0x4012d484` = 0,
  the format cannot happen from state; stage 1 asks nothing.
- With bit 4 set as well, stock today would post the format onto a store it cannot reach; the boot task's check
  clears bit 4 (no answer) and stock goes on without the +Drive.
- Ready but stage 1's read fails three times: nothing asked; the mount decides, and the boot task's check keeps the
  data if it reads state 1.

### 4.3 The FUNC + 3 factory reset

The bootstrap's Early Start-up Menu (`3 ... FACTORY RESET`, FUNC held at power-on) sets bit 4 in the word it hands
MAIN OS (`0x400004ec`) [R strings, I that it is bit 4]; stage 1 sees it at the decision point. **Asked (the User,
2026-11-27)**, title FACTORY RESET ASKED: one rule, "no format and no factory content at power-on without a YES on
Multitone's screen", and one more key for a deliberate reset. FORMAT then runs stock's own reset, unchanged.

The service-armed reset (`#RESET_ARM` / `0x400cd2a2` from the factory-test UI, the record's bit 1) is predicted from
the record and asked the same way.

### 4.4 A Wishes or stock guest boot

- Stage 1 predicts before it chains. **A boot where the question was asked never chains**, whatever the answer: on
  FORMAT the format is stock 1.12's (stage 1's own MAIN OS, the code proven above); on NO stock goes on without the
  +Drive, as decided. The next power-on chains the pick as usual. The root, its `pending` and `tries` are not
  touched by a guarded boot.
- Inside a guest, the boot task runs again with the guest's own mount (a new init after our soft reset). The kernel
  patches its `0x4002ED5E` with `jsr mt_fg_state` when the guest holds stock's bytes there (`kernel.c` `vers[]`, a
  third site beside R1 and U, checked before any byte is written, as the others [R]); the stage-1 chunk stays
  resident for the guest (`mt_read` already runs from it) [R]. In a guest `fg.answer` is never FORMAT, so **a guest
  never formats at boot**. Wishes does not edit `0x4002ED5E` (searched: `src/`, `csrc/`) [R], so every Wishes guest
  gets the check, old builds in the slots included, with no Wishes change.
- A guest whose bytes there are not stock's (the User, 11-27: checked at install, section 9): the receiver refuses
  it at END, the web installer before it sends a byte, the kit on the file. A slot that holds one anyway (written
  before the checks existed, or by another tool) is refused by the kernel exactly as a bad R1 or U site is today
  (`sites_ok`, `MT_WHY_SITE`): the host boots, which is stage 1, guarded. No guest with other bytes there exists:
  Wishes does not edit the boot task's decision (searched `src/`, `csrc/` for `0x4002ED5`..`0x4002ED7`) [R].
- What the guest check catches is the case stage 1 cannot see: stage 1 read a good header, the guest's mount did
  not (the 11-27 suspect: a guest's init on a controller in an unexpected state, drive-wipe study H3). The guest
  then runs without its +Drive, `mt_healthy` fails (`drive_ok()`), the try counts; the next power-on, stage 1 reads
  sector 0 again and asks if it is really gone.
- 1.11 guests: the site is not looked up yet (`vers[1]`); until it is, a 1.11 guest is unguarded (no 1.11 guest is
  in use [I]).
- **Wishes flashed as the OS** (no Multitone): not covered by this design. `fmtguard.c` is plain C on stock 1.12's
  addresses, so Wishes can link it in its page chunk (as it links msg.c) and make the same two edits; only if the
  User wants it.

### 4.5 No answer

60 s without a key after all keys were released, or the poll bound: NO. Power cut while the question is up:
nothing was written. A key held for ever (a stuck key): never released -> after 60 s, NO.

### 4.6 Other boot paths

- Flag bit 6 (`0x400cf0fa`: the service path that never creates the boot task, `0x400cf246` loops) [R]: no format
  path, nothing asked (stage 1 still predicts; the design skips the question when bit 6 is set).
- Bit 5 (MAINTENANCE MODE) is stock's; the kernel already clears it for guests. Nothing changes.
- The FORMAT +DRIVE menu (`0x40098f62` -> `0x4012f612`) is not touched; on a NO boot it cannot work (the driver is
  off), which is intended.
- Bit 1 alone (factory content without format, the bootstrap's bit 1 or the record's bit 0): **it overwrites the
  User's slots** (section 8), so it is asked (FG_FACTORY), and the boot task's check stops it without a YES.

## 5. What is built (stage B, after the User's go)

| file | change |
|---|---|
| `csrc/multitone/fmtguard.c` (new) | `fg_predict`, `fg_ask`, `fg_apply`, `mt_fg_state`; `struct mt1_fg mt1_fg` in `.data` (want, answer, end, late, the sector-0 word, the record word, key counts, times) |
| `csrc/multitone/menu.c` | the sampler, debounce, clock and page sender shared with fmtguard.c (no change in behaviour) |
| `csrc/multitone/stage1.c` | `mt1_late` calls the guard first; whys 15 (FORMAT) and 16 (NO) |
| `csrc/multitone/s1.h`, `mt.h` | the state struct, the whys, `mt_state.fg_why` for guests |
| `csrc/multitone/kernel.c` | `vers[]`: the boot task's site and its stock bytes; `patch()` puts `jsr mt_fg_state` there |
| `src/dnfw/mods/multitone.py` | one edit: `0x4002ED5E` `4eb94012d484` -> `4eb9` + `mt_fg_state` |
| `scripts/gen_multitone_code.py` | fmtguard.c in the chunk; `mt_fg_state`, `mt1_fg` in ENTRIES / SYMBOLS |
| `csrc/multitone/guestrx.c` | the install checks of section 9.3 (BEGIN refused, the checks inside END's read-back, the reason word); PROTO 4. Shared: stage 1's receiver (`s1rx.c`) and Wishes' get them; a Wishes build carries them only once rebuilt |
| `csrc/multitone/fgsites.h` (new) | the check table (section 9.2): VA, length, stock bytes, reason; one table for `kernel.c` (R1, U, FG) and `guestrx.c` (all) |
| `scripts/emu_multitone_fg.py` (new), `scripts/gate_stage1.py` | the cases below as steps |
| `scripts/emu_multitone_s1.py` (the `rx` cases) | the receiver's refusals (section 6.2, `rx_*`) |
| every stage-1 emulator card | sector 0 = `0xBEEFBACE 00000001` (see 6.3) |
| `~/GitHub/multitone/conformance` (`mtkit/guest.py`, `tests/test_firmware.py`, `docs/protocol-7d03.md`) | the checks of section 9 the kit lacks; END's reason word; PROTO 4 (a separate repository: its own commit) |
| the web installer/manager (`site/`, the builder & manager session) | the list of section 9, given to that session; not edited here |

## 6. The test plan

### 6.1 The probe of this stage [E]

`fgprobe.py` (not committed; stock 1.12 from reset, NOINTRO, a card of zeros unless said; 1 CPU, 5 GiB cap, about
150 MiB used):

| case | what was done | result |
|---|---|---|
| blank | nothing | `0x4012d484` = 1 -> `0x4002ed7a` -> `0x4012f612` FORMAT |
| formatted | sector 0 = `beefbace 00000001` | `0x4012d484` = 2 -> `0x4002fbe0`, no format |
| blank_no | `MT_READY = 0` at `0x400cf0f8` | no mount (`0x4012d4e6` never reached), `0x4012d484` = 0 -> `0x4002fbe0`, no format |
| blank_no_run | as blank_no, run on to 3 G instructions | no fault (`0x4011ed4a` never ran), no format, **no call of the driver's write `0x4012ca60` or TRIM `0x4012c792`**; the only +Drive calls were the record's two reads (`0x40000`, `0x48000`), refused inside the driver; stock's panel show ran 10 times |
| blank_enforce | the boot task's check by hand at `0x4002ed64`: d0 1 -> 0, `MT_READY` = 0, flags `&= ~0x12`; run on to 3 G | the mount had run (reads only); `0x4002fbe0`, no format, no fault, no write or TRIM call; panel show 10 times |

Limit of the probe: whether stock's main screen was composed after the no-format path was not checked (the
milestone `emu_boot_check.py` uses); a run-on case took about 33 min of one CPU (the two at once, about 150 MiB
each).

### 6.1b The factory content probe of stage B1 [E]

`fgfactory.py` (not committed; stock 1.12 from reset, NOINTRO, digikit `emu.dspboot` through `quickboot`, on
`sandbox` through `emu-sandbox.sh`, 4 CPUs, 6 GiB cap, 2.9 GB peak). The card: the store header
`0xBEEFBACE 00000001` (a formatted store) and a 512-byte "user" header (`0xBEEFBACE`, a length, a name) in project
slots 0 and 1, presets 0, 300, 426, 427, 500, kits 0, 13, 14, 20, 40. The bootstrap's word `0x80008406` (the DN2's
`0x80008404`, U1, with bit 1 set; bit 4 clear). Every block write (`0x4012ca60`) and TRIM (`0x4012c792`) logged, the
card's written sectors read from the emulator's overlay. Results in section 8.

### 6.2 The emulator cases (`scripts/emu_multitone_fg.py`, gate steps `fg:<case>`)

Built on emu_multitone_fm.py's stand-ins (the clock, the keys, the UART ring at the decision point) and on
fgprobe.py's hooks. Every case checks: the card's bytes after the run against before (nothing written, but where
FORMAT was answered), no fault (`0x4011ed4a`), every frame the guard sends on the glass, `mt1_fg` and `mt1_state.why`.

| case | card / input | expected |
|---|---|---|
| fg_ok | header present | nothing drawn, no `mt1_fg` activity, stock goes on, chain as usual |
| fg_no | no header, NO pressed | question drawn (NOT FORMATTED, DATA FOUND), `MT_READY` 0, `0x4012d484` = 0, no format, run on to stock's UI, the card unchanged |
| fg_timeout | no header, no key | the countdown, NO at 60 s, as fg_no |
| fg_yes | no header, YES | `0x4012f612` and `0x4012f8e8` reached; Multitone's range unchanged; the next boot (same card) asks nothing |
| fg_empty | a card of zeros | "IT LOOKS EMPTY" |
| fg_held | no header, YES held from power-on, never released | not counted; NO at 60 s |
| fg_heldrel | YES held from power-on, released, pressed | FORMAT |
| fg_func3 | header present, flags bit 4 at entry | "FACTORY RESET ASKED"; NO: bits 4 and 1 clear, `MT_READY` 0, no format, the card unchanged; YES: format |
| fg_factory | header present, user data in project 0, presets 0/426/427, kits 0/13/14/40 (probe 6.1b's card), flags bit 1 at entry | "FACTORY SOUNDS ASKED"; NO: bit 1 clear, `MT_READY` 0, the card unchanged; YES: the writes of 6.1b, exactly |
| fg_factory_rec | header present, bank A record +0x14 bit 0 | asked (FACTORY SOUNDS); NO: as fg_factory |
| fg_late1 | header present, bit 1 set after the decision point | `mt_fg_state` clears it; no factory job; the card unchanged |
| fg_record | header present, bank A record +0x14 bit 1 | asked; NO: the record's read fails (`MT_READY` 0), no format |
| fg_late | header present at the decision point, sector 0 changed after it (a hook, before the mount) | nothing drawn; `mt_fg_state`: state 1 -> 0, `MT_READY` 0, no format, no write after it |
| fg_late4 | header present, bit 4 set after the decision point | `mt_fg_state` clears it; state 2 kept; no format |
| fg_noready | `MT_READY` forced 0 by the init, bit 4 set | nothing asked; bit 4 cleared by the boot task's check; no format job |
| fg_readfail | stage 1's sector-0 read made to fail, the card without header | nothing asked; the boot task's check keeps the data |
| fg_stop, fg_play | no header, STOP / PLAY held | the question first (after the key's release); no menu, no chain |
| fg_pick | no header, a root with a pick | asked; no chain on either answer; the root unchanged |
| fg_guest | stock 1.12 guest chained (header present), sector 0 changed before the guest's mount | the guest's `mt_fg_state` (the kernel's patch): no format, the guest without +Drive, the card unchanged |
| fg_guest_w | the same with the `--guest` Wishes build (gate step 8) | the same |
| fg_guest_site | a slot whose image has one byte changed at `0x4002ED5E` (written past the receiver, by the test) | the kernel refuses it (`MT_WHY_SITE`); stage 1 boots, guarded |

The receiver's cases (in `emu_multitone_s1.py`'s `rx` step, which already drives 7D 03 through stage 1's receiver;
Wishes' receiver is the same file and gets the same cases through its own `rx` step), one per check of 9.2: a firmware
made from stock 1.12 with that check's bytes changed is sent as BEGIN2 + WRITEs + END. Expected: END answers status 1
with that check's reason, the slot's header stays zeros (BEGIN zeroed it), PICK of that slot is refused (1). And
`rx_v1`: BEGIN (format v1) answers status 1, reason V1. And `rx_ok`: stock 1.12 and the gate's Wishes guest pass.

### 6.3 What the guard changes in the existing gate

**Every stage-1 emulator card today has no store header** (`emu_multitone_s1.py make_card` writes Multitone's range
only; the boot step's card is `0xff` in one span) [R]. With the guard each of those boots would meet the question,
and with no clock at the decision point the emulator would spin to the poll bound. So in the same commit: every card
fixture gets `0xBEEFBACE 00000001` in sector 0 (a `drive_card.py` helper), the `boot` step included; then the s1,
fm, member, wsguard, slotchk, rx and p8 steps run as before (`nobs` is gone with the route, `a1d1937d`). The PLAY menu steps (`s1:fm_*`) also prove the
shared key and page helpers unchanged.

## 7. Size and risk

- **Code:** fmtguard.c about 270 lines (the factory screen included), menu.c's helpers moved (about 60 lines),
  stage1.c 10, kernel.c 25, `fgsites.h` 40, guestrx.c about 120, multitone.py 5, gen script 5. The stage-1 chunk had
  28,352 B free below the mark (36,928 B image, `multitone_code.json`) [R]; the guard and the checks add an estimated
  3 to 4 KB [I]. Wishes' page-renderer chunk gets guestrx.c's part (about 1 KB [I]); its room is checked when built.
- **Tests:** emu_multitone_fg.py about 500 lines, the receiver's cases (about 150 lines in emu_multitone_s1.py), the
  card fixtures, the gate entries. Each fg case is a stock boot run on past the boot task: on sandbox the factory
  probe (6.1b) ran from reset through the whole factory job in under a minute of wall time, 2.9 GB peak (most of it
  the emulator's byte-wise record of the two 12.9 MB project writes); the cases that run on to the UI should use
  `emu_boot_check.py`'s frame milestone and stop there.
- **The kit:** the checks of 9.2 it lacks, in `mtkit/guest.py`, with tests (about 150 lines, its own repository).
- **Time:** 2 to 2.5 days of agent work (stage B2: guard and kernel, about 1.5 days; B3: the receiver's checks and
  their cases, about half a day; B4: the kit, about 2 hours), then the stage-1 gate (`ship_gate.py --profile stage1`,
  several hours at `--jobs` on the Mac or sandbox) and the Wishes guest quick checks for the rebuilt receiver. The web
  side is the builder & manager session's own estimate.
- **Risk in the code:** the question at the decision point uses only what the PLAY menu uses (proven on the DN2);
  the boot task's check is a call-for-call replacement with no waiting and no drawing; NO is stock's own no-drive
  path. The new failure mode: a wrong prediction that asks when stock would not have formatted. Its cost is one NO
  (or a timeout) and a boot without the +Drive, never data.

### What needs the DN2

1. **The question on the real panel**, without risk: a TEST stage 1 where a key combination at power-on (proposed:
   NO held with STOP) forces the question on a good card, with FORMAT disarmed (YES is recorded and acted on as NO).
   The User sees the screen, the countdown, the key handling and a boot without the +Drive, then a normal boot with
   everything there. A FORMAT on the real store is never tested on the User's DN2 (the +Drive is the instrument's
   own eMMC, not a card that can be swapped).
2. **FUNC + 3 sets bit 4 at the decision point** (a PEEK of `mt1_fg` after a FUNC + 3 power-on with the TEST build,
   answered NO): confirms section 4.3's mapping. Until then that mapping is [I].
3. **A boot without the +Drive after NO**, then a normal power-on: the projects, presets and the working project are
   all there (the TEST build of point 1 does this).
4. The disagreement case (fg_late, fg_guest) cannot be made on the unit on purpose; it stays an emulator proof.

## 8. Stock's factory content alone (flags bit 1 without bit 4)

The User's question (11-27): can it overwrite the User's presets, kits or projects? **Yes.** On a formatted store it
writes stock's factory project over project slot 0, the factory sounds over presets 0..426 and the factory kits over
kits 0..13, whatever the User keeps there, write-protected or not; then it makes the factory project the live one.

### 8.1 How it is reached [R]

- The boot task: `0x4012d484` = 2 (formatted) and bit 4 clear -> `0x4002fbe0`: d4 = 0 (no format), d5 = bit 1 of
  `0x40287a60` -> `0x4002ed7e`: with d5 = 1 the job `0x4002ea7c` ("Factory reset", `0x40214180`) is posted with
  a4[0] = 0, a4[1] = 1 -> `0x4002eb64` -> `0x4012f8e8(fs, ..., project 0, preset 0)` (`0x4002eba8..0x4002ebb2`: the
  two last arguments pushed as 0).
- Bit 1 comes from the bootstrap's word (which menu item sets it is not read: [I]; the bootstrap is section 2, not
  disassembled here) or from the working-state record's +0x14 bit 0 (`0x400f21d4`: flags |= 2), which only the
  service code arms (`#RESET_ARM`, `0x400ce5ae`; the drive-wipe study, section 1).
- The same bit also stops the working state from loading (`0x400f21dc`: flags & 3 -> the record not loaded).

### 8.2 What `0x4012f8e8` writes [R, E]

| what | where | read in the code [R] | seen in the emulator [E] (6.1b) |
|---|---|---|---|
| the factory project ("FACTORY PROJECT ... +DRIVE", `0x40232aa4`), named PRESETS (`0x4021966b`) | **project slot 0** | `0x400f685e` / `0x400f6b2c(cache, 0, ...)`, slot = the 4th argument, 0 | slot 0 (sector `0x58000`) written, 25,177 sectors (`0xc4b004` B); its header now `beefbace 00000005 "PRESETS"`; the User's header gone. Slot 1 untouched |
| the factory sounds ("FACTORY SOUNDS", `0x40232ac1`), `0x6ac00` B unpacked from the image (`0x40276b00`) | **presets 0..426** (bank A 1..256, bank B 1..171) | `0x4012e146(fs, 0)`: sector (0 + 2048) x 2 = `0x1000`; `0x6ac00` B = 427 presets of 1 KiB; `0x4012ecd0(fs, 0, 426, 1)` | sectors `0x1000`..`0x1355` written (854); presets 0, 300, 426 overwritten by factory ones; 427 and 500 untouched |
| the factory kits ("FACTORY KITS", `0x40232add`), `0x70000` B from `0x40282400` | **kits 0..13** (bank A 1..14) | `0x40130b8c(fs, 0)`: sector `0x2000`; `0x70000` B = 14 kits of 32 KiB; `0x4013124c(fs, 0, 13, 1)` | sectors `0x2000`..`0x237f` written (896); kits 0 and 13 now SOLID ... WOOL; kit 40 untouched |
| kits 14..28 | each kit there that `0x40130be2` does not accept (not formatted, the read fails, or `0x400e1c2a` rejects its bytes) loses its first sector to a TRIM | `0x4012fbc0..0x4012fbf8`: `0x4012d41e(fs, sector, 1, ...)` -> TRIM 1 sector | kits 14 and 20 (the probe's fake kits) TRIMmed (1 sector each); the empty kits 15..28 left alone. A real kit there was not tried: whether stock accepts the User's kits is [I] (yes, if it reads them) |
| the write-protect bitmap (sector `0x800`, 400 B) | rewritten 4 times | `0x4012e866` has no write-protect test (`0x4012e866..0x4012e940`): protected slots are written all the same | 4 writes of 400 B at `0x800`; the bitmap's content before/after not compared |
| the live project (the job's tail, flags & 2) | the factory project becomes the live project (`0x4002ebf4..`: renamed PRESETS, `0x4003eb62(project, 0)` slot 0); stock writes the working state at power-off (`0x400f19b4`), so the User's unsaved working project is replaced | `0x4002ebe8` | `0x4002ebf4` reached, flags & 2 |

Also seen: before the job, stock wrote its temporary project slot "128" (sector `0x50000`, 25,177 sectors), its own
scratch copy, not a User slot [E]; whether a boot without bit 1 writes it too was not checked.

**So bit 1 alone is asked (FG_FACTORY, 2.1), with its own screen (2.2), and the boot task's check clears bit 1 when
there was no YES (3.4).** Without a format first, the factory content lands on a store full of the User's data; with
a format first (bit 4, FUNC + 3), the same writes follow the format's TRIMs, which the format question already covers.

## 9. The firmware checks at install

The User (11-27): when a firmware is received for install, a set of checks runs, in the web installer/manager and in
Multitone's receiver (`guestrx.c`, the same code in stage 1 and in Wishes), and the same checks go into the conformance
kit. At least: the guest's base is stock 1.12, and the guest holds stock's bytes at every site the kernel patches, the
format guard's included.

### 9.1 What each place can afford

- **The web installer/manager** (JavaScript, the whole `.syx` in hand before one byte is sent) and **the kit**
  (Python, the file): everything below, whatever its cost. The web already unpacks section 3 and builds the v2 slot
  (`site/multitone-fw.js`: `mainOs`, `depack`, `slotV2`).
- **The receiver** runs in the MIDI task with one 512-byte sector buffer. It never unpacks (aPLib into 4 MiB: not in
  the MIDI task), so it checks only bytes at fixed places of what it stores. Format v2 stores the MAIN OS unpacked
  from the payload's start, so every site is at a known payload offset (`va - 0x40000400`). **END already reads every
  stored sector back** for the CRC (`read_back`); the checks ride in that loop: each sector is compared against the
  table entries that fall in it (a byte-wise compare, so a site across two sectors is no special case). No extra
  sector read, no extra buffer: about 200 B of table and 100 B of state. Format v1 (the packed container) cannot be
  checked there, so BEGIN (v1) is refused; the web sends BEGIN2 to every receiver of protocol 2 or more (today's).

### 9.2 The list

Marks: **[F]** measured on firmware files with the kit's own unpacker (2026-11-27: stock 1.12; stock 1.11; Wishes
`DN2wishes_v0.75.1_..._mtlogo_9d48aa48_TEST` and `DN2wishes_linkread_lr3_ce234edd_TEST`).

| id | check | web | kit | receiver | reason |
|---|---|---|---|---|---|
| syx | every data packet's checksum right | yes | has it | - (it receives the container; END's CRC covers the way) | - |
| ele3 | an ELE3 container, its section table plausible | yes | has it | yes: range 0's first `0x20 + 16 x count` bytes (range 0 starts at the container's start, `mt1_slot2_room`) | HEADER |
| product | product code 52 (+4) | yes | has it | yes, same bytes | PRODUCT |
| base | version "1.12" (the header's text at `0x13..0x1C`); BEGIN2's base word 0x0112 | yes | has it | yes, same bytes, beside the base word it already checks | VERSION |
| main-os, depack, image-size | section 3 as stage 1 reads it; unpacks within 4 MiB; 1 to 4 MiB | yes | has it | image size: has it (`mt1_slot2_room`); the others not needed (v2 is stored unpacked, the web unpacked it) | - |
| entry | the first word inside the image, even | yes | has it | yes: payload's first 4 B | ENTRY |
| site-R1 | `0x401353AE` 8 B = `4FEFFFF448D7040C` (the SPI NOR read; the kernel's `jmp mt_read`) | yes | has it | yes | SITE (index 1) |
| site-U | `0x4012681C` 6 B = `4EB940129C56` (OsUpgradeStart's job call; the kernel's `moveq #0`) | yes | has it | yes | SITE (2) |
| **site-FG** | `0x4002ED56` 40 B = `4EB94018E0A8 2F00 4EB94012D484 588F 7201 B280 670E 2A3940287A60 08050004 67000E68 7801 7A01`: the boot task's MmcFs, the state call (the kernel's `jsr mt_fg_state` at `0x4002ED5E`) and the whole decision after it | yes | **new** | yes | SITE (3) |
| **anchors** | the stock code the resident guard relies on in a guest: the flags store `0x400004E8` 10 B `41EF000423D040287A60` (`0x40287A60` is the flags word); `MT_READY`'s setter `0x4012C3AE` 12 B `4461C6B0720123C14461C68C` and its test `0x4012C48C` 12 B `4AB94461C68C56C071004480` (`0x4461C68C` is the ready word); `0x4012D484` 16 B `4FEFFFEC48D7040C207C0001E030246F` (the state routine `mt_fg_state` calls); the job's FORMAT call `0x4002EB40` and factory call `0x4002EBB2` (`4EB94012F612`, `4EB94012F8E8`) | yes | **new** | yes | ANCHOR (index 1..6) |
| **stock-base** | the image's first 3,196,288 B against stock 1.12's MAIN OS, by 512-byte sector: at least 50 % of the 6,242 sectors equal (a CRC-32 table of stock's sectors, 25 KB, ships with the kit and the site; no Elektron bytes). [F]: Wishes 88.7 % of sectors (99.82 % of bytes); stock 1.11 2.9 % (29.1 % of bytes) | yes | **new** | no (the whole image; the anchors above stand in for it) | - |
| **store-writers** | absolute calls (`4EB9` + address) to FORMAT `0x4012F612` and the factory content `0x4012F8E8` no more than stock's (2 and 1): a guest that formats or installs factory content from elsewhere goes round the guard. A heuristic (a pc-relative or pointer call is not seen): FAIL when more, INFO line with the counts. [F]: Wishes 2 and 1, as stock | yes | **new** | no | - |
| ram | no CODE chunk of the DNFW area inside Multitone's RAM `0x47800000..0x47F10000` (the window, the kernel, and `mt_fg_state` in it) | yes | has it | **yes**: the area's table (at image offset 3,196,288) and each CODE chunk's 12-byte header pass through the read-back in order; up to 16 chunk offsets kept | RAM |
| stage1 | not a Multitone stage 1 (a lone kernel CODE chunk at `0x47F00000`) | yes (its own message) | has it | covered by ram (that chunk is inside Multitone's RAM) | RAM |
| container-size, slot-v2 | fits a slot; the v2 slot round-trips | yes | has it | has it (BEGIN2's room) | - |
| registry | its registry line and MTFW descriptor, its RAM use | if registered | has it | no | - |
| v1 | format v1 | sends v2 | - | **BEGIN refused** | V1 |

[F] for the sites and anchors: both Wishes builds hold stock's bytes at site-R1, site-U, site-FG and every anchor;
the kit's existing checks all pass on the first (`check.py`, 2026-11-27).

### 9.3 The receiver's answer

- END: status 1 (refused) and, after the CRC word it already returns, a **reason word**: `code << 8 | index`
  (codes: 1 V1, 2 HEADER, 3 PRODUCT, 4 VERSION, 5 ENTRY, 6 SITE, 7 ANCHOR, 8 RAM; the BEGIN refusals that exist today
  get 9 SLOT, 10 BASE, 11 ROOM). The CRC is checked first: a CRC failure stays status 3 (the transfer), a check
  failure is status 1 (the firmware). On a refusal the header is not written: BEGIN zeroed it, so the slot stays empty
  and a PICK of it is refused.
- BEGIN (v1): status 1, reason V1. BEGIN2: today's refusals, now with their reason word.
- PROTO 4 in INFO: a sender knows the receiver checks and answers reasons; an older receiver (PROTO 3) gets the
  web's checks only, and the kernel's at boot.
- The kernel keeps its boot check of the patched sites (R1, U and now FG): the last line for a slot written by an old
  receiver or another tool.

### 9.4 For the builder & manager session (`site/`)

Run the whole table of 9.2 on the file before BEGIN2; show the failed check's line and do not send. Read END's new
reason word (PROTO 4) and show it in the same words. The constants are those of 9.2 (they will live in
`csrc/multitone/fgsites.h` and the kit's `mtkit/guest.py`; the site should take them from the kit's table when built).
