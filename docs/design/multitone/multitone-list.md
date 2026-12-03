# Multitone stage 1: the PLAY firmware list

Status 2026-11-26: **the fast menu (section 9, branch `claude/mt-fastmenu`) replaced the stock-UI list of sections
1..8: PLAY held at power-on now shows the list at stage 1's decision point, before stock's DSP upload and UI, and a
pick is chained there and then. Proven in the emulator only; nothing is flashed, the DN2 is not touched.** Sections
1..8 stay as the record of the stock-UI list (built on `claude/mt-list` / `claude/mt-ui`, seen on the DN2 closing at
once, section 8); its code (`list.c`'s UI half, the third edit at `0x4002e464`, `scripts/emu_multitone_list.py`) is
gone. Stage 1 = stock Digitone II OS 1.12 + the Multitone kernel only (`docs/design/multitone/multiboot.md`, "Stage 3
decisions (the User, 2026-11-25)"). The User: *"PLAY held: it shows the list of firmware, and recovery/safe mode."*

**The User's answers to the design (2026-11-25):**

- Remember: *"just always remember for now and voila"*: no question after a pick. A pick writes the root (pick = the
  slot, pending 0, tries 0) and does our soft reset.
- Once: *"we always remember. we switch if we want with play and basta. simple."*: no once mark.
- The stock row: *"Last row"*, labelled `STOCK 1.12` (*"remembered, like others ones. but no need to name it
  'recovery'"*). Picking it writes pick 0 and closes the list; no reset (this boot already is stage 1).
- The stock row's name since 2026-11-26: `1.12 + MULTITONE`, for 1.12 + Multitone (Elektron OS 1.12 with the
  Multitone kernel): *"would not call it stock 1.12 it is not true. it is stock 1.12 + multitone support."* Sections
  1..8 below keep `STOCK 1.12` as the record of what was built then.
- The hook: the third static edit at `0x4002e464`, its stock bytes checked by the mod.

Marks used below: **[R]** read in stock 1.12's code (static: the disassembly, the RTTI names); **[E]** measured in
the emulator; **[U]** seen on the DN2; **[I]** an inference, not read or measured.

How the stock facts were read: stock 1.12's MAIN OS (`scratch/sec112/section_3_MAIN_OS.bin`, base `0x40000400`)
disassembled whole with binutils' `m68k-linux-gnu-objdump -m m68k:cfv4e` in the bench container (through
`worktrees/mt-agents/emu.sh`); the class names from `dnfw.image.symbols` (the RTTI type names); a type name's
typeinfo found as the word that points at the name, a vtable as the word that points at that typeinfo, a
constructor as the code that stores that vtable, and its callers by scanning for `jsr`/`bsr` to it. The method
was checked first on a known class: it gives ConfirmWindow's vtable `0x4020671c` and constructor `0x40112d0e`,
the two addresses `csrc/safemode/question.c` uses and `scripts/emu_safemode_question.py` proved [E].

## 1. The flow

```
power-on, PLAY held
  stage 1 at the decision point 0x400cf0f2 (mt1_late, stage1.c)
    STOP held                -> recovery: stock goes on (as before)
    PLAY held                -> mt1_list_scan: the root and the headers of slots 1..62 into the table; stock goes on
    otherwise                -> the root's pick, as before
  stock 1.12 boots completely (its DSP program, its UI)
  the UI loop's redraw test (0x4002e464, now jsr mt1_poll) sees the list wanted and MainScreenView up
    -> opens the list (stock's VerticalMenuView) over MainScreenView: the firmwares, then STOCK 1.12
       UP / DOWN / encoder      -> stock's own cursor and scrolling
       NO                       -> the list closes; stock 1.12 stays; nothing written
       YES on a firmware        -> the root: pick = its slot, pending 0, tries 0; our soft reset; stage 1 chains it
       YES on STOCK 1.12        -> the root: pick = 0 when it held another pick (else nothing written); the list
                                   closes; no reset
```

A pick goes through a soft reset: stage 1 stages a guest only at the decision point, where nothing else uses the
eMMC driver (no DSP program, no UI, no stock +Drive task). The extra reset costs one bootstrap pass and stock to its
decision point (after a reset the decision point came at 1.67 s on the DN2 [U], the probe build `76515f21`).

## 2. The UI hook: the third edit

| | |
|---|---|
| site | `0x4002e464`, `jsr 0x4011d5d4` (`4eb9 4011d5d4`): the UI loop asks isDirty with the screen (`move.l %a2,-(sp)` = `2f0a` before it, `addq.l #4,%sp; tst.b %d0` = `588f 4a00` after it) [R] |
| new bytes | `jsr mt1_poll`; `dnfw.mods.multitone` writes it only over those six bytes, and refuses the build unless the two context runs are stock's too (`POLL_SITE`, `POLL_BEFORE`, `POLL_AFTER`) |
| who else uses it | SAFE MODE's O2 (`sm_isdirty`) and Wishes' `wr_poll`; the only caller of `0x4011d5d4` in 1.12 [R] |
| `mt1_poll(screen)` | stock's isDirty first, every pass; then, only while the list is wanted, the open; returns 1 on the pass that opened it (the screen is drawn now), else stock's answer |
| cost when not wanted | one load and one compare a UI pass, on stage 1's own boots only; a chained guest never runs it (its own image replaces stage 1's) [I, from stage 2b's copy over `0x40000400`] |

Not chosen: a run-time patch from `mt1_late` (no static edit): stock enables the caches once at start-up (`movec
%d0,%cacr` at `0x4000055a`, its only CACR write [R]), so the patch would need an instruction-cache invalidate no code
of ours has run on the unit.

## 3. The list: stock's VerticalMenuView with our rows

### 3.1 The candidates, read

| class (RTTI) | what it is [R] | fit |
|---|---|---|
| `17MultiChoiceWindow` (vtable `0x40206df4`, constructor `0x40118492`, block `0xe8` B) | a title and a `std::vector<std::string>` of choices; **no scrolling**: its draw `0x401182b0` puts every row at a y from a table inside the object, `+180..+211`, **8 rows at most** before it writes over its font pointer at `+212`. Stock uses it once: SYSEX SEND's "SELECT INTERFACE" (`0x400a412a`) | not for 62 firmwares |
| `13ConfirmWindow` (vtable `0x4020671c`, constructor `0x40112d0e`) | a title, a line, YES/NO | not needed (no question) |
| `16VerticalMenuView` (vtable `0x402076c8`, constructor `0x4011b8e0`) on `4Menu` + `8MenuItem` | stock's scrolling menu, the base of every SETTINGS and FUNC menu (13 constructor callers; each one read stores a subclass's vtable after it) | **the list** |
| `15MachineListView`, `17SoundSlotListView`, `15ModDestListView` | lists bound to their own data | not general |

### 3.2 VerticalMenuView, as read [R]

- **Layout:** a `Menu` at `+0` (vtable `0x402076c8`: slot 2 `Menu::add` `0x40116bee`, slot 31 the draw `0x4011bba8`,
  slot 32 the close `0x4011c5b6`), the `View` at `+56` (vtable `0x40207764`: slot 2 the keys, thunk `0x4011c2fa` to
  `0x4011bfd4`; slot 4 the draw), the title `std::string` at `+160`, an icon bitmap at `+164` (drawn at 1,1 when not
  0: `0x4011bbc0`), the title's font at `+168`. Its size: **0x1ac B**, what stock allocates for
  `PatternClearMenuView` (`0x400791d4`); the view's last member, at `+176`, is set up up to `+0x1ac` (`0x401134dc`).
- **Constructor** `VerticalMenuView(view, name, reserve, &title, icon, 1)`: `Menu(view, 5, 1, reserve, -1)`
  (`0x40116b32`: 5 at `+28`, 1 at `+32`, `reserve` the rows its vector is sized for), the View's name, the title
  copied.
- **A row:** `MenuItem(item, label, action, draw, value, -1, 8)` (`0x401173b8`, 0x54 B): four `std::function`s at
  `+12`, `+28`, `+44`, `+60`, -1 at `+4`, 16 at `+76`. The label's invoker returns a `std::string` through the address
  its caller passes in `a0` (stock's label invokers `0x401a3856`.. and their caller `0x4011713e`); the action is called
  with the item (`0x401171a4`); each of the four is called only when its manager is not 0 (`0x4011713e`, `0x401171a4`,
  `0x401171be`, `0x40117180`), so the draw and the value may be empty. Stock's `PatternClearMenuView` (`0x401a472e`)
  passes a label, an action, a draw and an empty fourth.
- **Keys** (`0x4011bfd4`): YES (10) and 49 run the current row's action; NO (12) runs the menu's close (slot 32)
  unless a row is being edited; UP 11, DOWN 14, LEFT 13, RIGHT 15, the encoder pushes 41..48. Measured in the emulator:
  DOWN moves and scrolls, YES and NO as read (section 7).
- **Close** (slot 32, `0x4011c5b6`): closes its child, then View::close (`0x4011cb3e`): a flag at `+48` and the screen
  marked dirty; the screen drops the view afterwards, so a close from inside the view's own key handler is safe (stock's
  NO does exactly that).

### 3.3 How `csrc/multitone/list.c` builds it

1. One `operator new` (`0x40120544`): a 16-byte `shared_ptr` block, then the view in place (0x1ac B). The block's
   vtable is stock's `_Sp_counted_ptr_inplace<ConfirmWindow>` one, `0x401dd7e4`, as SAFE MODE's question uses it: its
   dispose (`0x40195e22`) calls the object's slot 0 (its destructor) through the pointer at `+12`, its destroy frees the
   block; neither is ConfirmWindow's own.
2. `VerticalMenuView(view, "MultitoneList", rows, &title, 0, 1)`; the title `FIRMWARE` (its box holds about 8
   characters: a longer title runs into the rows, seen in the emulator's PNG).
3. Per row: `operator new(0x54)`, `MenuItem(item, label, action, empty, empty, -1, 8)`, `Menu::add`. The label and the
   action are our `std::function`s: the row's index in their 8 in-place bytes, a manager that copies those 8 bytes
   (as `question.c`'s), the invokers `mt1_label_inv` (`s1hook.S`, a0 kept for the string) and `mt1_act`.
4. `View::open(MainScreenView, shared_ptr{view + 56, block}, 0)` (`0x4011cb9e`), our count dropped (`0x401883ac`).

**The rows:** each slot 1..62 whose header is valid (magic, version, CRC, base `0x0112`, the container's length: the
checks a chain makes), in slot order: its name (printable ASCII up to the first NUL, cut to 22 characters; an empty
name shows `SLOT nn`; the screen shows about the first 16 characters, stock's row clips the rest), the root's current
pick marked `*`; then `STOCK 1.12` (marked `*` when the root has no pick).
Slot 63 is not listed: a root may pick 1..62 only (`stage1.c` `root_read`, `guestrx.c`).

**The action** (from inside the view's YES): a firmware -> `write_pick(slot)` (the scan's copy of the root, or a new
root when none was read; pick, pending 0, tries 0, last why PLAY; the CRC; one 512 B write through stock's block
driver, which takes its own lock, `0x400015a0` on `0x4667bd00` at `0x4012c8cc` [R]), then our soft reset
(`mt1_reset`: interrupts masked, the bootstrap's reboot word cleared, RCR SOFTRST; no mark). STOCK 1.12 ->
`write_pick(0)` only when the root held another pick, then the menu's close. A write that fails leaves the list open
(state `MT1_L_WRITE_FAIL`).

## 4. The scan and the table

- `mt1_list_scan` runs in `mt1_late` on the PLAY path only, at the decision point: the root, then the 62 slot headers,
  one 512 B read each, through the same `mt1_root_read` / `mt1_slot_read` a chain uses. Nothing is written.
- The table is at the window's start (`MT1_LIST_AT` = `0x47800000`: a PLAY boot never stages a guest): the count, then
  62 rows of 28 B (slot, name), 1,740 B. It is Multitone's reserved RAM (`ram()`), which `rammap` holds clear of stock.
- The state (`mt1_list`, in the kernel's `.data`): the list's state, the rows, whether the root was read and the root
  itself, the view, the pick, counters the emulator reads.
- No +Drive, no root, no valid slot: the list opens with its one row, `STOCK 1.12`; nothing is written.

## 5. Size

The kernel chunk: **6,656 B** (was 4,916 B: **+1,740 B**, the scan, the list, its invokers and the helpers made
shared), 0 B BSS, at `0x47F00000`; the limit is the mark at `0x47F0FF00`. The ColdFire check passes on its code and
constants after the 16-byte head (`mt_head`: magic, build id, a pointer; data the build fills, which a scan reads as
instructions; the gate's stage-1 coldfire step now starts after it, as `ship_gate.py` scans only SAFE MODE's kernel).

Since section 8 and the boot messages (`docs/design/multitone/multiboot.md`, "Stage 1: what it does, on the screen"): the
chunk is **13,072 B** (was 11,392 B on `claude/multitone-s1` bc3ecd38: +1,680 B; the font 320 B, the vtable copy 76 B),
0 B BSS.

## 6. Proof (emulator only)

All through `worktrees/mt-agents/emu.sh` (the bench container, 4 CPUs, 6 GiB, nice 19). The build: stock 1.12 +
`--mod multitone` from this tree, sha256 `b6453487afc68a71…`; `ship_gate.py --profile stage1` ran every step below on
it and printed CLEARED TO FLASH (a test build, made to prove the list; not published, not sent).

| step | what it shows | result |
|---|---|---|
| preflight, code-fresh, rebuild, coldfire, rammap | the third edit over stock's bytes, the chunk as compiled, the build reproducible, no scale-8 in the kernel's code | PASS |
| boot | the build from reset with an empty +Drive: stock goes on to its UI with `mt1_poll` in the UI loop (the list not wanted), the code guard on the kernel | PASS |
| s1: chain, stop, nopick, badcrc, fallback | the six cases of before, unchanged (chain: the guest equal to its direct boot) | PASS |
| s1: play, play0, play1, play3, play62, playbad | PLAY held from reset: stock's DSP upload reached, nothing written, the list wanted; the table = the valid slots in order with their names, the pick marked; no root (play0: 0 rows), an empty name (`SLOT 03`), all 62, a header with a bad CRC left out | PASS |
| list: pick | on the UI snapshot: opens by itself (a VerticalMenuView's View last on MainScreenView's screen, 4 rows, the labels ours), DOWN twice, YES: the root's sector = pick 5, pending 0, tries 0, last why 3, its CRC, the rest 0, nothing else written; SOFTRST | PASS |
| list: stock | DOWN 3 times to `STOCK 1.12`, YES: the root = pick 0 (was 2), the list closed, stock's own views back, no reset | PASS |
| list: no | NO: the list closed, no action run, nothing written, no reset | PASS |
| list: deep | 62 firmwares, names of 22 characters: DOWN 61 times (it scrolls; the screen shows `FIRMWARE 58 WITH` .. `62`), YES: pick 62 written over a root with pending 1 and tries 1 (now 0 and 0); SOFTRST | PASS |
| list: empty | no root, no firmware: one row `*STOCK 1.12`; YES: nothing written, closed, no reset | PASS |
| guest-p8: rpc, fuzz | the guest's protections, unchanged | PASS |

After the gate run, `emu_multitone_list.py`'s imports moved into its functions (no lint suppression); its five
cases ran again on the same build: all PASS.

The scan's cost at the decision point, from the play cases: 26,971,223 instructions to the upload with no root (play0)
and 27,034,506 with 62 slots (play62): about 63,000 instructions for the root and 62 headers (the emulator's card
answers at once; the eMMC's own time is not in it).

The emulator found one thing, fixed before the gate run: a title longer than about 8 characters (`NO FIRMWARE FOUND`)
runs into the first row; the title is now always `FIRMWARE`.

How the emulator stands in for the unit: the list's open, keys, scroll and writes run stock's own code on the UI
snapshot; the PLAY boot's state is written the way `mt1_list_scan` writes it, and that scan is proven from reset
separately. Stock's block driver copies through its own bounce buffer in the uncached alias (`0x4e6f9300`,
`dnfw.mods.stockram`), so the D-cache does not stand between our sector buffer and the card [R]; the emulator models
no cache, so this is read, not measured.

## 7. Still unverified (the DN2 only)

- **Whether stock 1.12 acts on the held PLAY when its UI comes up** (starts the sequencer): the boot probe saw PLAY
  still in stock's button state at the first UI pass [U]; what stock does with it is not read and not measured. The
  list opens either way; a pick resets the unit. The User sees it on the first PLAY boot.
- The list on the DN2's screen; the keys on the real panel.
- The root's write at UI time on the real eMMC (the emulator's card model takes it), and the time from YES to the
  chained firmware's main screen.
- The scan's time at the decision point (63 reads of 512 B) on the real eMMC.
- One PLAY boot from reset all the way to the open list has not been run in the emulator: the scan is proven from
  reset (it stops at stock's DSP upload) and the list on the UI snapshot with the scan's state written in; the two
  halves meet only in `mt1_list` and the table.
- ~~After NO the list's own state stays `open`~~ (since section 8: NO ends in `closed`, read by the list's own key
  entry).

## 8. The list on the DN2 closed at once; the fix (2026-11-25, branch `claude/mt-ui`)

**Seen on the DN2** (stage 1 s1c, the User): a power-on with PLAY held gave stock 1.12 (no chain, as wanted) but no
list stayed on the screen; the User saw "a top banner saying 'wishes' at the top for a bit" (the list's first row is
`Wishes mts1`, its cursor row drawn inverted [I]). The boot probe saw PLAY still held at the first UI pass [U].

**What PLAY does in the list, read and measured.** The menu's key handler (`0x4011bfd4`, reached from the screen at
`0x4011de02`) dispatches on the item's code (`+12`, `0x401162f8`; its flags at `+16`: bit 0 press, bit 3 repeat,
bit 4 release): YES 10 / 49, NO 12, UP 11, LEFT 13, DOWN 14, RIGHT 15, the encoder pushes 41..48, **codes 1..6 close
the menu on a press** (`0x4011c2c0`: Menu slot 32), anything else goes to the View's default `0x4011c954`, which on a
press sends 19, 20 (PLAY) and 21 (STOP) to the View's slots 12, 13, 14: in VerticalMenuView each answers 0 ("not
mine", `0x4011c948..0x4011c950`) [R]. In the emulator, on the UI snapshot, PLAY tapped on the open list and PLAY held
across the open, its repeats and its release, all reached the list (code 20, flags 0x1, 0x9, 0x10) and **the list
stayed open** [E]. So the held PLAY or its release alone does not close it in the emulator; what closed it on the DN2
is not found. The emulator's UI snapshot starts after stock's boot has finished (main screen up, no "Loading..."): what
stock does between its main screen (5.0 s) and the end of its loading bar (9.4 to 11.4 s, measured on the DN2, 1.7)
does not run there, and a stock path that closes or replaces the views of MainScreenView's screen at that time is the
open candidate [I, not read]. The fix therefore covers both causes:

1. **The list opens only after PLAY is let go**: stock's button state (`0x445A2E30`, channel 2 bit 3) clear for 36
   ticks of stock's panel tick (`0x466768B0`, 121 a second on the DN2: about 0.3 s), then on the next UI pass with
   MainScreenView up. Once settled it stays settled (`mt1_list.released` 2).
2. **PLAY items are the list's**: its View's vtable is Multitone's copy of stock's (`mt1_list_vt`: the
   offset-to-top, the typeinfo and the 17 slots of `0x40207764`), with the key entry (slot 2, stock's thunk
   `0x4011c2fa`) replaced by `mt1_key`: an item of code 20 is taken and dropped (`swallowed` counts them); every other
   item goes to stock's thunk unchanged. A press, repeat or release of PLAY still queued when the list opens never
   reaches stock (no sequencer start under the list).
3. **A list taken away by anything else comes back**: `mt1_key` marks a close made inside it (the View's closed byte,
   `+48`, set by `View::close` `0x4011cb3e`) as the User's (`CLOSED`: NO, or codes 1..6); every UI pass `mt1_poll`
   checks the list's View is still on MainScreenView's screen (the screen's list of views, as the emulator walks it);
   gone without a key of the list's, it is opened again on the next pass, at most 3 times (`reopens`; then `LOST`).
   Each opening builds a new view (stock frees the old one); YES and NO act as before.

Proof (emulator, the UI snapshot; `scripts/emu_multitone_list.py`, three new cases, all 8 PASS):

| case | what it shows | result |
|---|---|---|
| held | PLAY held 30 M instructions: the list does not open; let go: it opens after its settle (40.3 M instructions, 66 panel ticks from the start) and stays open 30 M more; NO: closed, stays closed, nothing written | PASS |
| playtap | PLAY tapped during the settle: the open waits; PLAY tapped twice on the open list: 4 items taken and dropped (press and release each), the list stays; DOWN twice, YES: pick 5 written, SOFTRST | PASS |
| reopen | the menu's close called once from the UI loop (a trampoline at the redraw test, outside the list's key entry, as stock code would): the list is opened again by itself (`reopens` 1, its 4 rows added again); NO: closed, not opened again, nothing written | PASS |
| pick, stock, no, deep, empty | as in section 6; the list's View now points at `mt1_list_vt + 8`; after NO the state is `closed` and stays so 20 M instructions | PASS |

Still unverified on the DN2: what closed the list there (not reproduced; the fix is built to cover the two
candidates, not proven against the real cause); whether 0.3 s of settle is enough on the unit; whether stock does
anything with the PLAY items that reach MainScreenView before the list opens (they are not the list's: the list is
not open yet).

## 9. The fast menu: the list at the decision point (2026-11-26, branch `claude/mt-fastmenu`)

The User: *"can the play menu stop or pause the boot of the firmware and appear as soon as possible? ... in play
mode, we have a different boot sequence to reach the menu as fast as possible"*.

### 9.1 What it does

```
power-on, PLAY held
  stage 1 at the decision point 0x400cf0f2 (mt1_late): the eMMC up, no DSP program, no UI
    mt1_list_scan: the root and the headers of slots 1..62 into the table (list.c, as before)
    mt1_menu (menu.c): the FIRMWARE list drawn at once, the cursor on the root's pick
      PLAY still held        -> the list stays; no key counts until PLAY is let go
      UP / DOWN              -> the cursor, the list scrolled to keep it in view
      YES on a firmware      -> the root: pick = its slot, pending 0, tries 0, last why PLAY; then the chain of a
                                power-on pick (stage1.c chain: BOOTING + name + the bar, read, check, stage, the root
                                pending 1 tries 1, the mark, our soft reset): no boot of stock in between
      YES on 1.12 + MULTITONE -> the root with pick 0 when it held another pick (else nothing written); screen blank;
                                stock goes on
      NO                     -> nothing written; screen blank; stock goes on
      60 s without a key after PLAY's release, or PLAY held 60 s -> as NO
```

The screen (128 x 64, 8 pages of 8 rows; one line a page): page 7 `FIRMWARE` at x 2, the cursor's row and the rows
(`3/4`) right-aligned, a rule on its last row; pages 6..1 six rows of the list from x 2 (31 characters of the 3 x 5
font, the text on the page's rows 2..6), the cursor's row inverted across the width; page 0 the cursor's note, whole
(layout D, the User, 2026-12-02, chosen from four drawn layouts; none for 1.12 + MULTITONE). The rows: first
` 0 1.12 + MULTITONE`, slot 0 (`*` when the root has no pick; `STOCK 1.12` until 2026-11-26; the last row until
2026-12-02, the User: "1.12 + multitone should be slot zero"), then the valid slots as the scan reads them (the root's
pick marked `*`): number, then the identity `<name> <version> <YYYY-MM-DD>` (the User, 2026-12-02: "we should display
the date of firmware also", "date in full ! with the year too please"; stage 1's label keeps `MM-DD`, the list takes
the whole date from the MTID record's bytes 48..57). No +Drive, no root, no firmware: the list is ` 0*1.12 + MULTITONE` alone. Screens: the gate's `screens/s1_*_open.png`, `_last.png`, `_end.png`.

**Drawing.** As `msg.c` draws the boot messages: each group (8 columns of a page) through stock's group sender
`0x40131f04`, then stock's show `0x40131eec`, each group also written into stock's BACK buffer (`*0x402a10cc`) so
stock's next diff starts from the glass. The whole frame first (8 pages, 1,281 bytes on the wire, about 82 ms at
15,625 bytes a second); then only the pages a key changed: the title page (the `N/T`) and the two rows the cursor
left and reached, or every page when the list scrolls. The bottom line (page 0, the note) is not part of a move:
it is drawn once no key came for 300 ms (`MT1_FM_NOTE_MS`), so a press sends no more pages than before it (a scroll
sends it with every page). An update is sent only when stock's 4 KiB UART ring has room
for all of it (stock's own test from `0x4000220c`, as `msg.c`'s `ring_room`): one that does not fit waits for a
later poll (counted in `deferred`), so the menu never blocks in stock's sender. On a return the screen is blanked
(8 pages; it waits up to 200 ms for ring room, else leaves it to stock's next draw).

**Keys** [R]. Stock's button state `0x445A2E30`, a byte a panel channel, bit set = held (`0x4011fac4`, "is this key
down", reads it). Codes and bits from stock's table `0x401f3d10` (code = bit number + 1): YES 10 = channel 1 bit 1,
UP 11 = channel 1 bit 2, NO 12 = channel 1 bit 3, DOWN 14 = channel 1 bit 5, PLAY 20 = channel 2 bit 3; the codes
are the ones the stock VerticalMenuView dispatches (section 3.2). The menu polls channels 1 and 2 each pass; a change
counts once the state stayed the same for 20 ms of DMA timer 0 (`MT1_FM_DEBOUNCE_MS`); only presses act, one move a
press (no repeat while held). Time is DMA timer 0's counter (132 MHz; it wraps every 32.5 s, so the menu adds the
differences of successive reads, a few microseconds apart). A bounded count of polls (`MT1_FM_SPINS`, 2^30) ends the
menu as NO should the counter ever stand still: it never hangs. **The encoder is not used**: stock's per-encoder
counter `0x445a1dc4[n]` adds the size of each turn (`0x4017d184` is `abs`), and the signed turn (`0x46676814 + 8n`)
is taken and zeroed by the panel tick of the timer wheel (`0x4011f9f6`): neither is a plain counter of the turns.

**Size:** the kernel chunk 15,452 B (was 13,072 B with the stock-UI list: the menu +2,380 B, the list's UI half
removed), 0 B BSS.

### 9.2 Waiting at the decision point: what in stock could mind it

Marks: [R] read in stock 1.12's code (the disassembly `scratch/mixer-overview/main112.dis`, the bootstrap disassembled
from `section_2_bootstrap.aplib.bin`, stored raw, at `0x800003fc`) or in NXP's MCF54418 reference manual (rev. 5);
[E] measured in the emulator; [I] inferred.

| what | finding | mark |
|---|---|---|
| a watchdog | The MCF5441x has one: the core watchdog of the SCM (CWCR `0xFC04_0016`, CWSR `0xFC04_001B`); its CWE is 0 at power-on reset (RM table 13-1, reset value `0x0000`; 13.2.1 "At power on reset, the software watchdog timer is disabled"). The memory map has no other watchdog module (RM tables 1-3, 1-4). Neither MAIN OS 1.12 nor the bootstrap writes CWCR or CWSR: no absolute access to `0xFC040010..1F` in either, no load of the SCM's base; their only SCM writes are PPMCR0/1 (`0xFC04002D/2F`, clock gating) and, in MAIN OS, BCR (`0xFC040024 = 0x3FF`, bursts, `0x400cefc4`). | [R] |
| the panel's keys | Stock's panel UART receives by eDMA channel 34; its interrupt (vector 154 at `0x40000268` -> `0x40001f1a`, INTC1 source 26, level 3, `0x40002584`) hands each byte to `0x4011ffbc` (registered at `0x400ceeaa`), which updates the button state (`0x4011fc8c`) and the encoders (`0x4011ff0c`): all in the interrupt. The interrupt mask at `mt1_late` is 0 (SR `0x2004`) | [R] [E] |
| stock's UI seeing the menu's keys | `0x4011fc8c` posts a key item to the queue `*0x4029f0d0`; at the decision point that is `0x4664bce8`, a null queue (a ring of one: mask 0, `0x40186fb2`), until the UI's set-up installs its own (`0x4002ee9c` -> `0x4011fa7c`). So the menu's presses are dropped, never delivered to stock's UI. `*0x4029f0d0` read at `mt1_late`: `0x4664bce8` | [R] [E] |
| the tasks | Created before the decision point: `main` (`0x400ced18`, priority 0: it ends in an endless `bra .`, so 0 is the lowest), the boot task (`0x400cedfc`, 1: it runs `mt1_late`), a deferred-call task (`0x40000ea0`, 9: calls posted to `0x4058e138`) and the timer wheel's task (`0x40002a46`, 10: it waits on `0x4664bd08` and runs the wheel's callbacks: the panel tick `0x4011f8bc`, the 64-bit uptime from DMA timer 0 `0x400cece6`). Both outrank the boot task, so the menu's loop does not hold them off | [R] [E: the four task creations dspboot logs], [I: the RTOS switches to a higher task when an interrupt posts it] |
| the uptime | `0x400cece6` adds DMA timer 0's difference since its last call (64 bits at `0x424398a0`): it must run at least once a wrap (32.5 s). It runs in the wheel task, above the boot task | [R], [I] as above |
| USB | No write to the USB controllers (`0xFC0B0000..0xFC0B7FFF`) before the decision point | [E] |
| the SHARC | Not uploaded yet: the upload runs after `mt1_late` returns (`s1hook.S`). DSPI1 (`0xFC03C000`, the SHARC's link) is set up just before (`0x400cf018..`); its interrupt (`0x400cec1c`) only calls a one-shot callback, none set before the upload. What the SHARC does while it waits longer for its program is not known | [R], [I] |
| the panel's own controller | It gets the menu's frames and nothing else; whether it minds a long gap without stock's traffic is not known (stock's own boot leaves gaps of about a second) | [I] |
| the eMMC | Set up and idle; the menu reads nothing after its scan, and a pick writes one sector before the chain's reads, with no other user of the driver (no UI, no +Drive task yet) | [R] |

**Measured after a wait [E]:** in the emulator stock goes on to its UI (its first panel frame, no fault) after the
menu returned, both after NO (fm_no) and after the full 60 s timeout (fm_timeout), with the same number of
instructions from the menu's return to that frame in both runs (see 9.4). The emulator runs no interrupt there,
so this shows that stock's code after the decision point does not depend on how long it waited (the timer's counter
jumped by 60 s in one run and not in the other); the interrupts during the wait are covered by the reading above, not
by a measurement.

### 9.3 The stock-UI list: dropped

Decided from what was read and measured: the fast menu covers every case the stock-UI list did, and needs nothing
the decision point lacks. PLAY seen held at `mt1_late` means stock's panel receive path runs, and its send path was
opened by the same block of the boot routine (`0x400ceeaa..0x400ceef4`, skipped only in a mode where neither runs,
bit 6 of `0x40287a60`); with no +Drive the menu shows `1.12 + MULTITONE` alone, as the list did. The stock-UI list on the
other hand was seen closing at once on the DN2 (section 8, cause not found), needed a third edit of stock's UI loop
and ran inside stock's UI. Removed: `list.c`'s UI half (`mt1_poll`, the view, its vtable copy, the key entry, the
label and action invokers), `mt1_label_inv` in `s1hook.S`, `mt1_reset`, the edit at `0x4002e464` in
`dnfw.mods.multitone`, `scripts/emu_multitone_list.py` and the gate's `list:*` steps. Kept: the scan (`list.c`) and
its table.

**Merged with shared data (2026-11-26, `claude/shared-s1`):** stage 1 as a member needs a UI-loop pass of its own
(A1's LOAD / NEW question and stamps, A2's slot LOAD after its YES, the cells; the shared-data plan 14.2), so the edit
at `0x4002e464` comes back in that build as `jsr mt1_poll` in `s1member.c`: stock's isDirty, then the member's work
only; it opens no list. The save question the shared-data branch had built over the stock-UI list ("SAVE THE
PROJECT / BEFORE SWITCHING?", `s1ask.c`, the gate's `list:saven` / `list:savey`) is dropped with that list: the fast
menu runs before stock's UI, where no ConfirmWindow can be shown, and the switch is safe without it. The previous
session's working project, its unsaved byte included, is in the +Drive bank stock wrote at power-off, and the next
firmware's power-on check holds it and warns UNSAVED when it cannot open it (the same decision as for a USB PICK).

### 9.4 Proof (emulator only)

All through the bench container (`emu_multitone_s1.py`, from reset with a +Drive image; the stage-1 gate runs every
case). The emulator runs no interrupt, timer or eDMA completion at the decision point, so `scripts/emu_multitone_fm.py`
stands in for exactly three things: DMA timer 0's counter moves 0.25 ms at each read stage 1's own code makes (a menu
poll; stock's reads see it stand still), the case's key script writes stock's button state as the clock passes each
event (as `0x4011fc8c` would), and a DMA in flight on stock's UART ring completes as stock's TX-done interrupt
(`0x40001e7c`) does it, at each poll and whenever stock's sender waits for room. Everything else is stock's and stage
1's own code. Each case checks every update the menu sends against the frame its key script must give (the layout of
9.1 rendered from the chunk's own font), and the glass after the last.

| case | what it shows | result |
|---|---|---|
| play, play0, play1, play3, play62, playbad | the scan as before (the table: the valid slots in order, names, `*` on the pick; no root: 0 rows; `SLOT 03`; all 62; a damaged header left out); the list drawn at once with the cursor on the pick (play62: scrolled to slot 62), NO: the screen blanked, stock goes on (the DSP upload reached), nothing written, no mark | PASS |
| fm_move | 12 firmwares, the pick slot 3: DOWN x6 (scrolls), UP x9 (scrolls back; the last UP at the top moves nothing), NO: 15 frames as the script gives, nothing written | PASS |
| fm_pick | slots 1, 2, 5 (5 holds stock 1.12's real container), the pick 2: DOWN, YES: the root written (pick 5, pending 0, tries 0, last why PLAY), then the chain at once: BOOTING / the name with the bar at 30 %, slot 5 staged (the window = stock's MAIN OS unpacked and its container), the mark (slot 5, CRC, build), the root pick 5 pending 1 tries 1 last why chained, our soft reset; the progress record for the guest | PASS |
| fm_stock | UP x2 to 1.12 + MULTITONE (row 0 since 2026-12-02; DOWN x2 before), YES: the root = pick 0, pending 0, tries 0, last why PLAY (was pick 2); blanked; stock goes on; no reset | PASS |
| fm_no | DOWN x2, NO: nothing written; then stock run on: it draws its UI (its first panel frame), no fault | PASS |
| fm_timeout | PLAY let go at 0.3 s, no key: the menu ends 60 s later (60.0 to 60.1 s), blanked, nothing written; stock run on to its UI, no fault | PASS |
| fm_held | PLAY never let go: the menu ends after 60 s (240,000 polls), blanked, nothing written, stock goes on | PASS |
| fm_deep | 62 firmwares, the pick slot 1: DOWN x61 to slot 62 (rows 56..62 on the screen), DOWN to 1.12 + MULTITONE, NO: 63 frames as the script gives | PASS |
| fm_bounce | DOWN bouncing 8 ms on its press and 5 ms on its release (each edge shorter than the 20 ms debounce): one move; NO | PASS |
| chain, chain2, stop, nopick, badcrc, fallback, badimg2, badhead2 | unchanged | PASS |

**The wait does not change what stock does next [E].** From the menu's return (stock's DSP upload) to stock's first
panel frame: **288,825,958 instructions in fm_no and in fm_timeout alike**, although DMA timer 0 stood 60 s further on
in fm_timeout. At the decision point, in every case: SR `0x2004` (interrupt mask 0), stock's key queue the null queue
`0x4664bce8`, no USB write before it, four tasks created (9.2).

### 9.5 Still unverified (the DN2 only)

- The menu on the DN2's screen and the keys on the real panel: that the button state changes at the decision point
  when a key is pressed after PLAY (read: the panel's receive interrupt writes it; measured on the DN2 only for PLAY
  held from power-on), the 20 ms debounce against the real contacts, the drawing speed (1,281 bytes a whole frame,
  about 160 bytes a page, at 15,625 bytes a second).
- What the SHARC, the panel's controller and the timer wheel's task do through a long wait on the unit (9.2: read,
  not measured; the emulator runs no interrupt and no other task there).
- The time from YES to the picked firmware's UI on the unit (the chain itself is the one measured on the DN2 for a
  power-on pick, plus one sector written).
- The time from power-on to the list: the decision point came at 1.52 s on the DN2 (stage 1 s1d), plus the scan (63
  reads of 512 B; not timed on the unit).
