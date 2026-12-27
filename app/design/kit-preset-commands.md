# KIT SAVE / KIT LOAD / PRESET SAVE from the Wishes app (design and build, 2026-12-20)

The User asked on 2026-12-20 for three host commands for the Wishes Mac app, built in 2.0: save the current kit,
load a kit into the active pattern (from a list), and save a track's sound as a +Drive preset. Stock has no host
command for any of them, only panel actions. Stage 1 read the stock routines; the User's decisions are in section 3;
stage 1b's results in section 4; the commands are built (`csrc/kitcmd/kitcmd.c`, sections 5-6) and pass their
emulator step. Nothing here ran on the DN2, and none of it may before a cleared build (these write the User's project
and +Drive). **Wire 2** (section 9, 2026-12-20, for the app's preset browser): LIST pages of up to 99 entries, answered at
once from RAM, and directory serials in STATE; every wire 1 request still answers byte for byte as before.

Grades: **[R]** read in the stock 1.12 disassembly (`section_3_MAIN_OS.bin`, base `0x40000400`) in this session;
**[D]** from an earlier document of this repository (named); **[I]** inferred, not read through; **[U]** unknown,
to be settled; **[M]** measured in the emulator (section 4). Sections 1-2 are stage 1's reading; where section 4
corrects them, section 4 holds.

## 0. Read this first: stock has two kinds of kit store

The app session asked for "the current kit to its slot in the project, like stock's KIT SAVE". In OS 1.12 there
are two different things a kit can be saved to, and the panel calls both "save":

| store | what it is | stock's panel | where it lives |
|---|---|---|---|
| **the project's pattern kits** | each of the 128 patterns has its own kit. The live copy is KitActive's array (`0x4210d08c + 23,921 n`, 129 kits [D] `wishes-record.md`); the **saved** copy is inside the project slot on the +Drive, 10,752 B per pattern at project image offset `0xAE0200 + 10,752 n` [R] | PATTERN menu: **SAVE PATTERN KIT TO PROJECT?**, **RELOAD KIT FROM SAVED** (notice `Kit saved to Proj`, `Kit reloaded from Proj`) | the current project's +Drive slot (16 MiB slot, [D] `drive-storage-research.md`) |
| **the kit library** | 1,024 kits in 8 banks x 128, shared by every project | PRESET / KIT menu: **SAVE KIT** (`PresetKitMenuView::kitSave`), KIT MANAGER: **LOAD TO PATTERN**, **SAVE TO HERE**, `ENTER KIT NAME`, `LOAD KIT TO PATTERN?` | +Drive sectors `0x2000..0x11FFF`, 32 KiB a kit ([D] `drive-storage-research.md`) |

"Kit save to its slot in the project" is the first store; "save as" another slot, a kit name and "list the kits
(names) to pick from" fit the second store better (the project's kits have no free slots: every pattern has one).
**The wire below carries both (a `where` byte); the User chose both, with a toggle** (section 3).

Presets have one store: the preset library, 2,048 presets in 8 banks x 256 (+Drive sectors `0x1000..0x1FFF`,
1 KiB each [D]).

## 1. Stock routines (OS 1.12)

### 1.1 Common

| what | address | grade |
|---|---|---|
| the +Drive library (MmcFs) singleton | getter `0x4018e0a8` (returns `*0x44648940`); its mutex at `lib + 0x1E030` (122,928), taken by `0x4018e83a`, released by `0x4018d316` inside every routine below | [R] |
| the project manager | getter `0x4018ac5a` (the reload/save lambdas pass it as the first argument) | [R] |
| the active pattern | `0x400f6fc4(0x4018ad00())` (the lambdas' pattern index) | [R] |
| the current project's slot | `0x4003eb8a(mgr)`: -1 when the project was never saved | [R] |
| a project slot's state | `0x4012d9da(lib, slot)`: stock saves/reloads only when it is **5**; else `Prj must be re-saved!` | [R] |
| write protect | `0x4012d888(lib, slot)` true: `N/A: Write-protected` | [R] |
| project sector write | `0x4012ee4c(lib, buf, slot, sector, len)`: 0 done, 1 bad args, 2 write error, 3 write-protected, 4 store not ready; under the mutex | [R] |
| project sector read | `0x4012db0e(lib, buf, slot, sector, len)` (0 = done) | [R] (call shape) |
| stock's notice | `0x4005628c(0x4018b2a4(), string)` (SAY); our own notices use `lc_msg_local` (the popup rule) | [R] / [D] |

### 1.2 Project pattern kits

| routine | address | what it does | grade |
|---|---|---|---|
| **SAVE KIT TO PROJECT** (the panel's YES) | `0x400441cc(mgr, 0, pattern, 0, 1)` (lambda `0x401a54ea`, dialog `0x401a5e70` "SAVE PATTERN KIT TO" + "PROJECT? CONFIRM Y/N") | checks unsaved (`N/A: Unsaved Project`), write-protected, state 5; calls the kit writer; shows `Kit saved to Proj` or `Save Error`; returns 1 / 0 | [R] |
| the kit writer | `0x4003ff02(mgr, temp, pattern)` | `0x400ddfa8(0x405cb3dc, KitActive[pattern], 0)` (the kit converter: the Wishes kit-save hook `0x400de0ce` runs here) then `0x4012ee4c(lib, 0x405cb3dc, slot, (0xAE0200 + 10,752 pattern) >> 9, 0x2A00)` | [R] |
| **RELOAD KIT FROM SAVED** (the panel's YES) | `0x400444da(mgr, 0, pattern, 0, 1)` (lambda `0x401a55ac`, dialog `0x401a5938`) | same checks; calls the reader; `Kit reloaded from Proj` or `Reload Error` | [R] |
| the kit reader / applier | `0x40040948(mgr, temp, pattern)` | `0x4012db0e(lib, 0x405c7ddc, slot, sector(pattern), 0x2A00)`, then `0x400dddb6(KitActive[pattern], 0x405c7ddc)` (the converter: the Wishes kit-load hook `0x400ddf52`), then `0x40191d98(mgr + 244, pattern, 0)` (KitActive's change notice) and, when the kit's word at `+23,770` changed, `0x40031834(...)` | [R]; what `+23,770` is [U] |
| a stored kit as a new object | `0x40044aa0(mgr, pattern)` | reads the stored kit and converts it into a freshly allocated kit (no pattern touched): usable for names | [R] (shape) |
| the `temp` argument | 1 = the "Temp Area", project slot 128 (`0x050000`) instead of the current project | [R] |

The writer and the reader take **one** pattern index: stock always saves pattern n's kit to n's slot and reloads n
from n. A load from slot N into pattern P (N != P) is a routine of ours: the reader's 12 instructions with two
indexes (read N, convert into KitActive[P], P's notice). A save of P's kit into N's slot is either the same in the
other direction or a copy KitActive[P] -> KitActive[N] (23,921 B through `wish_memcpy_stub`, which carries the
Wishes record) followed by stock's save of N. Both change what pattern N plays (open question 2).

### 1.3 Kit library (MmcFs's KitLibrary interface, vtable at `0x40208fac`, `this - 12` thunks)

| slot | thunk | implementation | what | grade |
|---|---|---|---|---|
| +16 | `0x401315fa` | **`0x4013151c(lib, index)`** | load kit `index` (0..1023, else empty): reads its 10,752 B (`0x40130be2`), converts it (`0x400e1d36`) into a new kit; returns a shared pointer through `%a0` | [R] |
| +20 | `0x401316f2` | **`0x40131604(lib, kit, index)`** | save: `0x400ddfa8(buf, kit, 0)` (the kit converter, so the Wishes hook) then `0x40130ff2(lib, buf, index)`. Returns 2 no kit, 6 no memory, 7 the converter refused, else the writer's | [R] |
| — | — | `0x40130ff2(lib, buf, index)` | checks the index (`0x400f7d9e`: `0 <= index < count`), write protect (vtable +132), writes 0x2A00 B (`0x4012e866`), marks the entry used (`0x40130c84`), vtable +128 (the change notice [I]) | [R] |
| +12 | `0x401314dc` | `0x401314a8` | count: 1,024 | [R] |
| — | — | directory: 1,024 x 32 B entries at `lib + 0x12E2C` | used flag and name, by analogy with the preset entries (+0 used, +8 name[16]) | [I] |

`Library::Fid` (the argument of every library lambda) is the plain index: `0x400f7d9e` compares it with the count
[R]. Bank b, slot s (1-based) = `b x 128 + s - 1` [I], to be checked against one known kit.

**LOAD TO PATTERN** (KIT MANAGER, dialog `LOAD KIT TO PATTERN?` at `0x40086b6c`, YES lambda `0x40087c78`, which
shows `LOADING %s`): the step that puts the loaded kit into the active pattern was not read through [U]. The
reading of the reload (1.2) says what it must do: the library's kit into KitActive[P], P's notice `0x40191d98`, the
`+23,770` follow-up. Stage 1b reads `0x40087c78` (calls `0x401a7a74`, `0x4008818c`) to the copy, so the command
calls stock's apply rather than a copy of ours. Whether `0x400e1d36` passes the Wishes kit-load hook
(`wishes-record.md` says the hook covers "kit library") is [U] here: `0x400dddb6`'s direct callers are only the
project reader and two project paths.

`PresetKitMenuView::kitSave` (lambdas `(KitLibrary*, Fid, weak_ptr<View>)` -> `(bool)` the overwrite question ->
`(string, int)` the name entry -> `map<Fid, unsigned long>`) is where stock gives the kit its name before
`0x40131604`. Where the name is written (into the live kit, so the pattern's kit is renamed too, or into the saved
copy only) is [U]; stage 1b reads the `(string, int)` lambda.

### 1.4 Preset library (MmcFs's SoundLibrary interface, `this - 8` thunks at `0x40208f4c`)

| what | address | grade |
|---|---|---|
| load preset (index 0..2047) | vtable +48 `0x4012f422` (doc 72 uses it) | [D] `preset-to-track.md` |
| **save preset** | vtable +64 / thunk `0x4012f60a` -> **`0x4012f530(lib, sound, index)`**: `0x400dd140(stored + 5, sound, 0)` (live -> stored sound converter; the Wishes sound hook) then `0x4012ef0c(lib, stored, index)`. Returns 2 no sound, 6 no memory, 7 the converter refused, else the writer's | [R] |
| the preset writer | `0x4012ef0c(lib, stored, index)`: index check `0x400f7304`, write protect (vtable +8), slot sector `0x4012e146`, write | [R] |
| directory | 2,048 x 36 B at `lib + 3628`: +0 used, +4 version, +8 name[16], +24 tags, +32 machine | [D] `engine-filter.md` |
| index | `bank x 256 + slot - 1` | [I] (`preset-to-track.md`; not yet checked against a real preset) |
| a track's live sound | `live_of(kit, t)` in `csrc/livectl/preset.c` (the model's vtable +40) | [D] |
| stock's SAVE refuses a MIDI track | type 4 or -1 from `0x4003134e(track, ...)`, popup `0x4021a18c` (in lambda `0x400b05a4`, which copies the track's sound out through `0x40043f5e`, 16-byte name + 101 parameters) | [D] `preset-to-track.md` "Firmware built" |
| the sound's name offset in the 1,163-byte live sound | [U] (stage 1b: `0x40043f5e`) |

## 2. Can each be called from our UI pass?

All of them are what stock's panel actions run, **in the UI task**, from a view's lambda. Our UI pass
(`page.c wr_poll`) is the same task, so the calls are made exactly where stock makes them.

| question | answer |
|---|---|
| task | the UI task (wr_poll), never the MIDI task: the MIDI task only checks and queues (as 88 MATRIX EDIT, 72 PRESET) |
| locks | each routine takes the MmcFs mutex itself (`lib + 0x1E030`) around the +Drive access; the block driver takes its own (`0x4667BD00`, [D] `install-pause.md`). The file worker (prio 2) takes the same; our UI pass waits for it as stock's panel would. We take no lock of our own around a stock call |
| dialogs | the project SAVE/RELOAD routines (`0x400441cc`, `0x400444da`) show stock's own notice (`Kit saved to Proj`, `Save Error`, ...) and no question. The library and preset save routines show nothing. The KIT MANAGER / PRESET views' questions and NAME screen are not used: the app asks the User and sends the name |
| shared buffers | `0x405cb3dc` (kit writer) and `0x405c7ddc` (kit reader) are static. In the UI task nothing else of stock's runs at the same time; the Overbridge/SysEx kit paths (`0x400d605e`, `0x400e4990`) use the converter too, into buffers not checked here [U] |
| the time | one kit: 21 sectors written (10,752 B), one preset: 2. The UI pass blocks for the write, as stock's panel save does (not measured) |
| when not | a stock dialog up (`wr_dialog_up()`), a stock menu or manager open (a new check: the top view must be a base page; [U] how, from the view stack `wr_saver_up` reads), a sample transfer, ERASE MOD DATA or a Multitone install running, a 72 PRESET preview pending, the project not saved (project store only) |


## 3. Decisions (the User, 2026-12-20)

1. **Both kit stores, with a toggle** in the app: the project's pattern kits and the kit library (`where` 0 / 1).
2. **A project "save as" another pattern also replaces that pattern's working kit** (what it then plays = what was
   saved): the own kit is copied into pattern N's live kit (through `wish_memcpy_stub`, so the Wishes record goes with
   it), N's change notice runs, then stock's writer saves N.
3. **Live names** for the project's kits in LIST (KitActive's names, unsaved edits included; no +Drive read).
4. **Our notice box after every remote save or load** (`lc_msg_local`, never stock's SAY): `KIT SAVED A01`,
   `KIT SAVED H:128`, `KIT LOADED A06`, `PRESET SAVED B:017`, or `KIT NOT SAVED` / `KIT NOT LOADED` /
   `PRESET NOT SAVED` (the outcome is in STATE).

## 4. Stage 1b results

Read in the disassembly [R], or measured in the emulator on `sandbox` [M] (`scripts/emu_kitcmd.py`, ui1200M snapshot,
the +Drive as a logged sector store, 2026-12-20).

| question | answer |
|---|---|
| the kit library's interface slots (corrects 1.3) | count +12 (`0x401314a8`, 1,024), **load +16** (thunk `0x401315fa` -> `0x4013151c`), **save +20** (thunk `0x401316f2` -> `0x40131604`) [R] |
| stock's SAY in the project routines | `0x400441cc` / `0x400444da` show SAY, so the command calls their inner routines: writer `0x4003ff02(mgr, 0, k)` and reader `0x40040948(mgr, 0, k)`, after the same checks (slot >= 0, state 5, not write-protected) [R] |
| one kit for every pattern | `0x40046dce(mgr + 48)` bit 0: every pattern plays kit 128; stock's index is then 128. The command saves / reloads 128 and refuses another pattern (outcome 11) [R] |
| a stored project kit into the active pattern | `0x40044aa0` reads from the TEMP slot (128) only, so the command does its steps from the project's own slot: read 0x2A00 B (`0x4012db0e`), new kit (`0x401981ee`, result at %a0), convert (`0x400dddb6`), apply (`0x40031cd6`), release (`0x401883ac`) [R]; round trip [M] |
| KIT MANAGER's LOAD TO PATTERN (`0x40087c78`) | loads through +16, then posts the job "Kit Load" whose work (`0x400846f2`) is `0x40031cd6(model, kit)`: copy into the active kit, notice (model vtable +80), the +23,770 follow-up, kit sync `0x40025af4` [R]. The command calls the same pair; bit-exact round trip [M] |
| the word at kit +23,770 | the synth / MIDI track mask; `0x40031834` tells its listeners (old, new) [R] |
| names | live kit: +0, 16 B (stock's rename strncpys there, then model vtable +92); stored kit +8. Live sound: +4, 16 B. Stock's SAVE KIT names the pattern's live kit, then saves; the command does the same [R] |
| library directories | kit i: `lib + 77,356 + 32 i` (+0 used, +8 name); preset i: `lib + 3,628 + 36 i` (+0 used, +8 name, +32 machine). LIST equals them [M] |
| bank / slot | kit index = bank x 128 + slot - 1: index 1,023 writes sector `0x11FC0` = `0x2000 + 64 x 1,023` [M]. Preset index = bank x 256 + slot - 1: index 2,047 writes sector `0x1FFE` = `0x1000 + 2 x 2,047` [M] |
| what a save writes | library kit: **21 sectors** (10,752 B) at the start of its 32 KiB slot, nothing else (the directory is not written) [M]. Preset: **1 sector** [M]. Project kit: **21 sectors** in one run, 21 sectors a pattern apart (pattern 5 is 105 sectors after pattern 0) [M] |
| a menu open | the screen's view list (as `wr_saver_up`): none of PresetKitMenuView `0x401e71b8`, KitManager `0x401e6700`, SoundManager `0x401effc8`, KitBrowser `0x401e6a88`, SoundBrowser `0x401ee08c` on the idle page; the KIT MANAGER's vtable found [M] |
| write-protect | `0x4012d888` is hooked by Multitone's LOCK (`mt_ro_wp_hook`): the command calls it, LOCK included. In the snapshot kit 0 and preset 0 are write-protected [M] |
| the time | not measured as time: the emulator's +Drive answers at once. On the unit a save is one eMMC write of 21 (or 1) sectors, as stock's own panel save |

Still [U]: whether `0x400e1d36` (the library's converter) passes the Wishes kit-load hook. The round trip in the
emulator gave the saved live kit back byte for byte [M], so the record survived save + load there.

## 5. The wire (version 1, final)

Commands **92 KIT** and **93 PRESET STORE**, free on every branch (checked 2026-12-20). Through `link.c smp_rx`, the
88/90 framing, big-endian:

    request  seq(2), cmd, op, args
    reply    seq(2), cmd | 0x80, status, data

**Statuses:** 0 ok (a write: queued, the data holds its ticket), 2 bad arguments, 5 ask again (the UI pass is making
the snapshot: same request in ~100 ms), 6 not now (a job is queued or running; data = its ticket).

**One job at a time.** A write's outcome comes later, in STATE's last 4 results, by ticket (1..255). A job the UI
pass cannot start (a stock dialog or menu, a transfer, ERASE, a 72 preview) waits up to 10 s, then ends with
outcome 10; nothing runs later behind the User's back.

### 92 KIT

    op 0 STATE   -
       -> ver, 0, slot (0xFF never saved), flags, pattern, kit name[16], 4 x result         (53 B)
          flags: bit0 project saved (slot ready), bit1 project write-protected, bit2 a stock view open or busy,
                 bit3 a job pending
    op 1 LIST    where (0 project, 1 library), u16 first, count 1..7 (wire 2: 1..99, section 9)
       -> ver, 1, where, u16 first, n, n x {u16 index, flags, name[16]}                      (19 B an entry)
          flags: bit0 used, bit1 the active pattern's, bit2 write-protected
          project: first 0..128; the live names; index 128 only when the project plays one kit for all
          library: first 0..1023; stock's directory
    op 2 SAVE    where, u16 target, flags (bit0 OVERWRITE), base_pattern (0xFF: no check), name[16]
          project: target 0..127, or 0xFFFF the active pattern's own. Another pattern needs OVERWRITE (every
                   pattern has a kit) and replaces its working kit too. name ignored
          library: target 0..1023 (bank x 128 + slot - 1). name all zero: the kit's own; else the pattern's live
                   kit is renamed first (as stock's SAVE KIT)
       -> ver, 2, ticket
    op 3 LOAD    where, u16 source, base_pattern
          project: source 0..127 or 0xFFFF (own = stock's RELOAD); library: 0..1023
          always into the active pattern
       -> ver, 3, ticket

### 93 PRESET STORE

    op 0 STATE   -   -> ver, 0, 0xFF, flags (bit2, bit3 as 92), active track, its sound's name[16], 4 x result
    op 1 LIST    bank 0..7, u16 first slot 1..256, count 1..7 (wire 2: 1..99); + u8 2 (2026-12-25): ver 2, each entry with its
                 u32 tags after the name, 24 bytes, as many as fit (82): read on from the last slot + 1
       -> ver, 1, bank, u16 first, n, n x {u16 slot, flags, machine, name[16]}               (20 B an entry)
    op 2 SAVE    track (0..15, 255 the active), bank, u16 slot 1..256, flags (bit0 OVERWRITE), name[16]
          name all zero: the sound's own; else the stored preset gets it (the live sound keeps its name)
       -> ver, 2, ticket

**A result** (8 B): ticket, cmd, op, where (92: 0 / 1; 93: the bank), u16 target, outcome, code.

| outcome | meaning |
|---|---|
| 0 | done |
| 1 | the project is not saved, or its slot is not ready |
| 2 | write-protected (the project slot, LOCK, a kit or preset) |
| 3 | the target is in use and OVERWRITE was not set |
| 4 | a stock dialog or menu is open (only as a dropped job's code) |
| 5 | +Drive error; code = stock's (the writer's 2/3/4, the converter's 6/7; 6 also: no memory or no kit read) |
| 6 | the source is empty |
| 7 | the active pattern is not base_pattern |
| 8 | busy: a transfer, ERASE, a 72 preview (only as a dropped job's code) |
| 9 | a MIDI track (stock refuses it too) |
| 10 | dropped after 10 s; code = what held it (4 or 8) |
| 11 | the project plays one kit in every pattern: only its own kit |
| 0xFF | pending |

The app asks the User before every write ("Replace pattern N's kit?", "Overwrite H:128 MY KIT?", "Replace the
active pattern's kit? Unsaved changes are lost") and sends OVERWRITE only after a yes. The DN2 checks again at the
write: used, write-protected, the pattern.

The host side: `tools/dn2tools/src/dn2tools/kitstore.py` (requests, replies, outcome texts; 92 / 93 are not in the
test channel's allow list), tests `tools/dn2tools/tests/test_kitstore.py` (the numbers read from `kitcmd.c`).

## 6. The queue and the UI pass (built: `csrc/kitcmd/kitcmd.c`)

The MIDI task (`kc_rx` / `ps_rx`) checks ranges, queues one job (interrupts off) and answers STATE from the UI pass's
snapshot (fresh for 0.5 s, else status 5 and the UI pass makes one). LIST (wire 2, section 9) is answered by the MIDI
task itself from RAM. The UI pass (`kc_poll`, in `wr_poll`,
one compare when no host is talking) runs the job when no stock dialog / menu / jank page is up and nothing is busy,
records {ticket, outcome, code}, and shows our notice.

| operation | what runs |
|---|---|
| project SAVE own | checks (slot, state 5, write-protect), then the writer `0x4003ff02(mgr, 0, k)` (k = the pattern, or 128) |
| project SAVE AS N | the checks, OVERWRITE, then copy the own live kit into N (`wish_memcpy_stub`), N's notice (model vtable +92), the writer for N |
| project LOAD own | the reader `0x40040948(mgr, 0, k)` (stock's RELOAD without its SAY) |
| project LOAD N | read N's stored kit from the project slot, new kit, convert, `0x40031cd6` (as KIT MANAGER's load), release |
| library SAVE | write-protect, used + OVERWRITE, the name into the live kit (if sent), kit + 16 = 0 (`0x40031508`, as stock), `0x40131604` |
| library LOAD | used, `0x4013151c` (result at %a0), `0x40031cd6`, release |
| preset SAVE | MIDI track refused, write-protect, used + OVERWRITE, the sound (a named copy in our buffer when a name is sent), `0x4012f530` |

The stock routines' first bytes are checked at build time (`KC_GUARDS` in `coldfire.py`; `0x4012d888` is not, as
Multitone hooks it).

## 7. Risks

| risk | what happens | stock does the same? |
|---|---|---|
| power cut during a save | the slot's 21 (or 1) sectors are written in place, no journal [R]. Emulator [M]: a library SAVE cut after 1, 10 or 20 of its 21 sectors leaves the other library kits loading as saved; the cut kit refuses (its directory entry as before). What the boot-time scan makes of a torn kit is [U] | yes: the panel's saves are the same writes |
| a write to the wrong place | every sector comes from stock's routines; the emulator logs every write: only the target's sectors [M] | — |
| a stock view holding kit state | a KIT / SOUND manager, browser or the PRESET/KIT menu open: the job waits, then is dropped | — |
| the UI pass blocks during the write | the screen stalls for one eMMC write (not measured on the unit) | yes |
| the save-as target's derived words | after the copy, stock's notice refills derived words in N's live kit (82 bytes differ from the own kit's in RAM); the stored images are identical [M] | — |

## 8. Tests

### 8.1 Emulator: gate step `kitcmd` (`scripts/emu_kitcmd.py`, ~16 s, 2 GB)

STATE / LIST against the directories and live kits; bad arguments; a second job (6); the project not saved (1);
write-protected kit and preset (2); an empty source (6); another base pattern (7); a 72 preview pending 10 s
(dropped, 10, code 8); no refusal writes a sector; the menu test; library SAVE (only its 21 sectors, the name in LIST
and in the live kit, the notice box) and LOAD (bit-exact); preset SAVE (1 sector, the name stored, the live name
kept); a cut library SAVE; the project modelled as saved in slot 1 (the slot getter hooked, slot 1's entry ready):
SAVE own (21 sectors), SAVE AS without / with OVERWRITE (the stored image = the own kit's, 21 sectors a pattern),
LOAD of N, RELOAD; stock's SAY never shown. Not covered: a MIDI track (none in the snapshot), a used preset without
OVERWRITE (none unprotected in the snapshot), one-kit mode, a real stock menu open during a job.
Wire 2 (case `wire2`, section 9.4): whole kit and preset banks and the project's kits in pages of 99 against stock's own
used / write-protected answers; STATE v1 / v2; the serials steady over UI passes and moved by their own change only; the
cost of each request; never in the audio interrupt.

### 8.2 On the DN2 (after the 2.0 build is CLEARED, with the User, on a scratch project)

The User makes a throwaway project and a scratch kit bank first; nothing runs on the User's real projects.

1. STATE / LIST match the KIT MANAGER, the PATTERN menu and the PRESET list.
2. SAVE own, edit a knob, RELOAD from the panel: the saved values come back.
3. SAVE AS pattern N; switch to N: it plays the saved kit; LOAD N into another pattern.
4. Library SAVE to a free slot with a name; the KIT MANAGER shows it; LOAD TO PATTERN from the panel loads it.
5. PRESET SAVE to a free slot; the PRESET list shows it; 72 PRESET loads it into another track.
6. With the KIT MANAGER open, a SAVE is dropped after 10 s and nothing is written.
7. Power off and on: the saved kits and presets are there.

## 9. Wire 2: big pages and directory serials (2026-12-20)

The app's preset browser (the User: fast, no CPU cost on the DN2) keeps the lists itself and filters them on the Mac;
the DN2 does no search. Two additions, and every wire 1 request answers as before, byte for byte (an old app keeps
working; a v1 LIST of 7 gives exactly the first bytes of a page of 99 [M]).

### 9.1 The reply size limit

The link's replies go out through stock's `SYSEX_SEND` `0x401236d2` [R]: it sends any length, in pieces of 144 B, each on
one of stock's 32 USB transfer descriptors, into the USB IN ring: 4,091 B of 4-byte USB MIDI events, 3 SysEx bytes each
(`usbbox.c ubx_send_ok`, which leaves a reply out when it would not fit the ring's room at that moment, rather than let
stock's sender spin). Live control's pushes leave 1,024 B of that ring to stock's own senders (`live.c USB_HEADROOM`),
and the longest reply now does the same: a reply of R bytes is 6 + R + (R + 6) / 7 + 1 SysEx bytes, taking
(that + 2) / 3 x 4 ring bytes, at most 4,091 - 1,024 = 3,067. **99 presets** (R = 4 + 6 + 99 x 20 = 1,990: 2,282 SysEx
bytes, 3,044 ring bytes, 17 descriptors) fit; 100 would take 3,076. So `PAGE_MAX` = 99 for every list, `link.c RP_MAX`
= 1,992 (its `tx` 2,284), checked by `_Static_assert`s in `link.c` and `kitcmd.c` and by `test_kitstore.py`. A preset bank
(256) is 3 requests (99, 99, 58), a kit bank (128) or the project's 128 kits 2, all 1,024 library kits 11. The buffers
cost 3,760 B of the C chunk (19.5 KB left in `C_SPAN` after it, measured on this build).

### 9.2 The serials

Stock 1.12 changes an entry of a library directory in RAM in **one routine per directory**, which re-reads the entry from
the drive [R]:

| directory | routine | callers |
|---|---|---|
| library kits | `0x40130c84(lib, index, flag)` | `0x400ee0ca`, `0x40130eba`, `0x40130f6a`, `0x40130fbe` (the scan, a loop), `0x4013108e` (the writer `0x40130ff2`), `0x40131160` |
| presets | `0x4012e288(lib, index, flag)` | `0x4002b6cc`, `0x400ecb22`, `0x4012e58c`, `0x4012e618`, `0x4012e666` (the scan), `0x4012e742`, `0x4012efa6` (the writer `0x4012ef0c`) |

Every instruction of section 3 that names the directories' offsets (3,628, 77,356) is in one of these two routines or in
the library's constructor `0x4012d614` (called once, by the singleton getter `0x4018e0a8`) [R]: after power-on they are
the only writers, so SAVE, delete, rename, a kit or preset received over USB and the scan all pass there. Each routine's
first 8 bytes jump to a shim (`csrc/kitcmd/hooks.S`, `coldfire.py KC_DIR_SITES`) that adds 1 to a counter (`kc_kser`,
`kc_pser`), calls the routine with the caller's three arguments, and adds 1 again, then returns the routine's d0. The
flags differ from stock's on return; no caller tests them (each one's next instruction is a move or a lea) [R]. The
routines take the library's mutex: never in the audio interrupt [M: section 9.4].

The write-protect bits are not part of the entries: stock's answers (`0x401311ac` kits, `0x4012d05a` presets) are the store
ready flag (`lib + 122,488`), else the entry used and its bit (`lib + 122,761` kits, 128 B; `lib + 122,505` presets, 256 B;
entry i: bit i & 7 of byte i >> 3) [R]. The serial a host gets is the counter XOR an FNV-1a hash of the ready flag and the
bits, computed when STATE is asked. The project's kits (LIST where 0) are KitActive's live names: their serial is an
FNV-1a hash of the 129 names (KitActive's kit k at `0x4210d08c + 23,921 k`, which the model's vtable + 48 answers for k =
0..128 [M]) and one-kit mode. A serial is compared for equality only.

**How a host uses them:** STATE (v2), then the pages, then STATE again. The same serial both times: the pages are one
directory (a change that overlapped them moved the counter at its start or its end). Then it polls STATE only and fetches
a list again when its serial moved.

### 9.3 The wire, version 2

    92 / 93 op 0 STATE   ver (2)
       -> 2, 0, (as version 1: slot or 0xFF, flags, pattern or track, name[16], 4 x result),
          u32 preset serial, u32 library kits serial, u32 project kits serial, page max (99)          (66 B)
    92 op 1 LIST   where, u16 first, count 1..99     (entries as version 1: 19 B)
    93 op 1 LIST   bank, u16 first slot, count 1..99 (entries as version 1: 20 B)

Byte offsets of STATE v2: 0 ver = 2, 1 op = 0, 2 slot (93: 0xFF), 3 flags, 4 pattern (93: the active track), 5..20 name,
21..52 the four results, 53..56 preset serial, 57..60 library kits serial, 61..64 project kits serial, 65 page max. Both
commands answer the same three serials. LIST replies keep version 1 (their layout is unchanged).

**How the app tells:** it sends STATE with the extra byte 2. A wire 2 firmware answers version 2, 66 bytes; a wire 1
firmware reads only the op and answers version 1, 53 bytes: the app then keeps pages of 7 and has no serials. A STATE
without the byte (an old app) answers version 1, 53 bytes, as before.

LIST is answered at once by the MIDI task (no status 5) from stock's directories in RAM: used = the entry's first byte,
write-protected as stock's answer above, the machine and the name from the entry; no stock routine is called, no lock
taken, no file read. The project's kits need the active pattern and one-kit mode from the UI pass's snapshot: status 5
while it is older than 0.5 s (as version 1). A page may be torn by a SAVE that runs while the MIDI task copies it; the
serial shows it (above).

### 9.4 Measured (emulator, `scripts/emu_kitcmd.py` case `wire2`)

See the gate step's log for the numbers of the build at hand; on the build of this change (2026-12-20):

| request (the MIDI task's `kc_rx` / `ps_rx`, every instruction counted) | reply | instructions | stock code, +Drive, lock |
|---|---|---|---|
| LIST library kits, 99 | 1,891 B | 14,028 | none |
| LIST presets, 99 | 1,990 B | 14,977 | none |
| LIST the project's kits, 99 | 1,891 B | 12,216 | none |
| STATE v1 | 57 B | 345 | none |
| STATE v2 (the three serials hashed: 2,448 bytes) | 70 B | 25,282 | none |

link.c's packing of a reply (`pack7`, about 8 B out for 7 in) and stock's `SYSEX_SEND` come on top, in the MIDI task;
not counted here. A whole preset bank is 3 LIST requests, about 45,000 instructions; a host that polls STATE v2 once a
second spends about 25,000 instructions a second of the ColdFire's time (the job results alone: STATE v1, 345). Nothing
runs in the UI pass for a LIST any more, and nothing in the audio interrupt: the case watches kc_rx, ps_rx, kc_poll and
both shims over 188 audio interrupts and finds none of them inside one. The serials: steady over 30 UI passes; a
library SAVE moved the library kits' serial (and the project's, as stock's SAVE KIT names the pattern's live kit), a preset
SAVE only the presets', a live kit renamed only the project's.

Host side: `kitstore.args_state(2)`, `Serials`, `State.serials` / `page_max`, `page_spans`; tests in `test_kitstore.py`.
