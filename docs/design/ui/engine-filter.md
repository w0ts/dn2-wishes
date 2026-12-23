# The preset browser's ENGINE filter

2026-11-12. `csrc/presets/engfilt.c`, `csrc/presets/hooks.S`, `src/dnfw/waverider/engfilt.py`,
`test/test_engine_filter.py`. Built and run in the 1.12 emulator; not on the unit, not gated.

## What the User sees

PRESET > LOAD (or SAVE / MANAGE) > [LEFT] opens stock's SORTING menu. It now has its own **ENGINE** row
between FILTER and SEARCH. The User asked for "a separate engine filter" (the first design put the
engines inside FILTER's list).

- YES on ENGINE opens its own tick list, built the way stock builds FILTER's: `<CLEAR>`, then one row
  per MACHINE SEL engine, in MACHINE SEL's order and with its names. The rows are FM TONE, FM DRUM,
  WAVETONE, SWARMER, MACHINEDRUM, MONOMACHINE, SOPHIE, PLAITS, TB-303, DRONE, ANALOG, ONESHOT, WERP,
  STRETCH, REPITCH, SLICE and GRID, plus BOUNCE when it is listed. MIDI stays in stock's FILTER, as stock
  has it.
- YES on an engine ticks it and moves down, as on a tag. NO leaves, as from FILTER's list.
- Ticked engines are combined with **OR** (a preset has one machine). The engine set is combined with
  **AND** against FILTER (tags, MIDI, NO TAG), the bank and the search.
- ENGINE's `<CLEAR>` clears the engines only, and FILTER's `<CLEAR>` clears the tags only.
- The SORTING row reads `ENGINE *` while an engine is ticked, like `FILTER *`.
- MONOMACHINE is one row, because its five engines share type 6.
- After the engines: RIFT, while a RIFT machine's lamp is in (2026-12-18), then **OTHER** (2026-12-20, the User:
  "third-party lamps are grouped as ONE OTHER entry, not one entry per machine"; it was LAMPS before, for every wide
  byte).

## OTHER: third-party lamps' wide machines (2026-12-20)

- OTHER is one row for the wide machines of every installed lamp whose owner is not Wishes' own (Multitone's
  `registry/lamps.txt` 0x2000..0x2004: `engfilt.py` WISHES_OWNERS, checked against the registry). The test owner 0x3F7F
  (the lampised digikit machines, the gate's test lamp) counts as another's; so will TERRAIN.
- It is listed only while such a machine is in (lamps.c's runtime slots, `eng_other_in`), as RIFT's row.
- Ticked, it keeps a preset whose stored byte is an installed OTHER machine's. Stock's index holds only that byte,
  `0x80 | owner >> 7` (the machine is in the sound's record, which the filter does not read: no +Drive read is added), so:
  the presets of a lamp that is not installed are not kept; and one byte covers 128 owners, so a preset of another lamp
  sharing the byte (0xC0 is 0x2000..0x207F, Wishes' own included) is kept too while an OTHER lamp of that byte is in.
  Today no Wishes lamp has a wide machine (its genies keep narrow types), so this cannot happen yet.
- MACHINE SEL: every wide machine was already in ONE lamp there, the last (mgenie.c `new_lamp`), its machines listed
  inside; that lamp is now named OTHER too (`msel.WIDE_LAMP`, LAMPS before; the User: "OTHER"). It is also the lamp name
  kept in a wide sound's genie record (mgenie.c, `MSEL_WIDE_LAMP`).
- Checked: `test/test_engine_filter.py`; the gate step `engother` (`scripts/emu_eng_other.py`): the list opened with the
  keys with no wide machine, a Wishes-owned one alone (no OTHER), the test lamp's two (one OTHER row, last); OTHER ticked
  with the keys; stock's index made to hold a 0xFE, a 0xC0 and a stock preset: the 0xFE one alone kept.

## How (stock 1.12, measured)

- **The data is stock's.** The preset library (singleton `*0x44648940`, class vtable `0x40208ea4`) keeps
  2048 entries of 36 bytes at `lib + 3628`: +0 used, +4 version, +8 name[16], +24 tags, **+32 the
  machine**. Stock's indexer (`0x4012e2c0..`) reads one sector of each preset at boot and after each
  save, and stores byte 244 of the stored sound there, sign-extended (4 for MIDI, −1 if unreadable). The
  getter is the library's vtable +28 (`0x4012d1cc`). So the filter adds no +Drive read.
- **The test.** The preset view's rebuild (`0x400ac7xx`) tests each slot in turn: tags, NO TAG, search,
  show-all, bank, then MIDI (`0x400ac9a8`). `eng_test_hook` takes that spot. While engines are ticked it
  first applies `eng_match`; a preset that fails goes where stock's failed test goes (`0x400ac9bc`).
  Every other preset then gets stock's MIDI test as it was.
- **The row and the list.** The SORTING builder (`0x400acc9e`) makes each row as an item:
  `0x401173b8(item, label, action, f3, f4, -1, 8)`, added with `0x40116bee(view+448, item)`. The
  callbacks are std::functions: a heap closure, a manager and an invoker. `eng_sort_hook`
  (`0x400ad194`, after FILTER's row) adds ENGINE with FILTER's managers and our invokers. The list
  (`eng_list`) is built the way FILTER's builder `0x400ab908` builds its own:
  - the menu is cleared (`0x40116d10`);
  - `<CLEAR>` is added with stock's label (`0x400a8566`);
  - each engine row gets a closure {view, row} with the tag rows' manager (`0x400a9950`);
  - the cursor goes to the top (`0x401168b8(menu, 0, 0)`).
- **The constructor** (`0x400ac62c`) clears the engines when it clears stock's filters.

## Measured in the 1.12 emulator (this build's own snapshot, `scratch/be/emu.sh`)

| step | result |
|---|---|
| SORTING | ADD TO PRESET POOL, SEL BANK, SORT, FILTER, **ENGINE**, SEARCH |
| ENGINE | `<CLEAR>`, FM TONE … GRID; ticks drawn as stock's |
| FILTER | stock's again: … FAV, MIDI, NO TAG |
| ENGINE FM DRUM | PUNCHBASS, THE GRAND PIANO, THE CELLO … (the index's type 2; PUNCHBASS loads as FM DRUM) |
| a SOPHIE track (type 20 then, 53 since 2026-11-18) saved to B:172, ENGINE SOPHIE | FRAGILE BEINGS alone |
| + FILTER EVOL | FRAGILE BEINGS (it has EVOL); SORTING shows `FILTER *` and `ENGINE *` |
| + FILTER KICK | stock's NO MATCHES |
| ENGINE FM DRUM + SOPHIE | the FM DRUM presets, then B:172 FRAGILE BEINGS |
| FILTER BASS + ENGINE FM DRUM, SOPHIE, then ENGINE `<CLEAR>` | all BASS presets; `ENGINE` with no `*`, `FILTER *` kept |
| faults | none, every run |

Not verified: on the unit; with the User's own +Drive (DN1-imported presets carry the machine their
conversion gives); the ship gate.

## Bank step: FUNC + LEFT / RIGHT (2026-12-22)

`csrc/presets/bankstep.c`, `csrc/presets/hooks.S` (bks_left_hook, bks_right_hook), `scripts/emu_bank_step.py` (gate step
`bankstep`). The User: "in preset selector, could funct+left/right move bank per bank ?", banks only.

- In the preset list (PRESET > LOAD / SAVE / MANAGE), FUNC + ▶ moves stock's own bank filter (SORTING > SEL BANK) to the
  next bank, FUNC + ◀ to the one before: A..H, wrapping at the ends. ALL is not in the cycle: from ALL, ▶ gives A, ◀ gives H.
- The bank shows in our message box (msg.c lc_msg_local, "BANK C", 1 s): stock's list has no bank header (each row's
  `C:001` is the only sign).
- Plain ◀ still opens SORTING; SEL BANK's own mode (its SELECT PRESET BANK box: ◀▶, the knob, TRIG 9-16) is stock's.

Stock 1.12, measured (the emulator, stock's ui1200M): FUNC + ▶ did nothing in the list; FUNC + ◀ opened SORTING as plain ◀
does (FUNC ignored). Stock has 8 banks: the filter is the global `0x4028c654`, -1 ALL, 0..7 A..H, set by `0x400ac10e(view,
bank)` (out of -1..7: nothing; the bank already set: ALL, which the step never asks). That setter rebuilds the list and
places the cursor (each bank's last place kept at `0x4028c634`). The key switch `0x400b009a`: ◀ (code 13) at `0x400b0334`
and ▶ (15) at `0x400b0360` test the view's +1434 (SEL BANK's mode); off, they go to the base handler `0x40117a30`. The hooks
replace that test: in the mode stock's case goes on; outside it `bks_key` takes a fresh press with FUNC held (stock's
`0x4011638c`) and calls the setter, then `0x4011ca9a` / `0x4011cad2` on view +56 as stock's own mode does; that arrow's
repeats and release are then ours too (a FUNC let go first does not give stock a plain ◀ release).

Checked (`emu_bank_step.py`, 2026-12-22 on 8c9f9618): ALL → A; A → C in two steps, the list pixel for pixel as stock's
SEL BANK gives C on a fresh machine (the emulator's +Drive has no preset in C: stock's BANK C IS EMPTY); A ◀ H and H ▶ A;
FUNC let go before ▶: one step (B), nothing opened, the list pixel for pixel stock's SEL BANK B (presets there); plain ◀
opens SORTING, its panel as a fresh machine's but for SEL BANK's row. Not verified on the unit.
