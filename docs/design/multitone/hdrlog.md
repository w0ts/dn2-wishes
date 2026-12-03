# The slot-header recorder (MTHL)

The User, 2026-11-30. On 28 Nov three Multitone slot headers were found zeroed on the DN2 (the header sector only,
the payloads intact), each loss falling on a reset or power event. A static read found three code paths that zero a
slot header, all in the firmware receiver (`csrc/multitone/guestrx.c`, 7D 03): BEGIN (2), BEGIN2 (8) and FORGET (6),
plus Wishes' REMOVE FIRMWARE, which runs FORGET's code from the UI task (`mt_forget`). Nothing recorded which of them
did it, or when. The recorder does.

## What is recorded

Before a receiver clears a slot's header (BEGIN, BEGIN2, FORGET, REMOVE FIRMWARE) or writes it (END that passed), it
appends one entry to a ring in **sector 0x4D80E0** (Multitone's part 0, the free gap below MTER 0x4D80F0..F3), then
touches the header. A recorder read or write that fails never changes the command's outcome: it is counted, and the
next entry stored carries the count (`lost`).

Sector (512 B, big-endian):

| offset | size | field |
|---|---|---|
| 0 | 4 | `MTHL` |
| 4 | 2 | layout 1 |
| 6 | 2 | size 512 |
| 8 | 4 | next: the sequence number the next entry gets (entry k is at index k & 15) |
| 12 | 4 | lost: entries not stored (a failed read or write of this sector) |
| 16 | 16 x 24 | the entries |
| 400 | 108 | zeros |
| 508 | 4 | CRC-32 of bytes 0..507 |

A sector that does not check (never written, erased, damaged) is started afresh at sequence 0.

Entry (24 B):

| offset | size | field |
|---|---|---|
| 0 | 4 | sequence number (monotonic, kept in the sector) |
| 4 | 1 | the command: 2 BEGIN, 8 BEGIN2, 6 FORGET, 4 END, 0x46 REMOVE FIRMWARE's FORGET |
| 5 | 1 | the slot |
| 6 | 2 | the request's 16-bit seq from the host (0 for REMOVE FIRMWARE: no request) |
| 8 | 1 | who answered: 1 stage 1, 2 Wishes booted as a guest, 3 Wishes flashed as the OS |
| 9 | 1 | the registry number answering (0 stock 1.12 / stage 1, 3 Wishes) |
| 10 | 1 | the slot this firmware was booted from (a guest; else 0) |
| 11 | 1 | flags: bit 0 the slot's header was valid just before (magic MTSL, version 1 or 2, its CRC) |
| 12 | 4 | the stage 1 build id: the kernel's head at 0x47F00000 (`mt_head.build`), 0 when there is none |
| 16 | 4 | stock's frame clock 0x4058F8D4 (1,500 a second, from 0 at each power-on) |
| 20 | 2 | this boot's tag: DMA timer 0 at the boot's first entry, odd (never 0) |
| 22 | 2 | the entry's number in this boot (1, 2, ...) |

The DN2 keeps no boot count: the boot tag tells boots apart, the frame clock says how long after power-on.

## Where the code lives

- `csrc/multitone/hlrec.h`: the recorder (`hl_record`), one code for both homes.
- Wishes: `guestrx.c` includes it and records with the receiver's own sector buffer.
- Stage 1: the kernel's 64 KiB chunk had 112 bytes free on 2026-11-30, not enough for the recorder (~450 B). So the
  recorder lives in stage 1's debug chunk (`s1dbg.c`, its own buffer); the kernel's receiver calls it through the
  chunk's head, which went to version 2 for it (`s1dbg_head.hlog`; `s1rx.c` `hl_log`, about 50 bytes in the kernel).
  A stage 1 built without the debug chunk records nothing.

## Reading it

7D 03 command **15 LOG**, `u32 part` (0..3) -> 128 bytes of the sector (bytes 128 x part ..); status 1 for a part
above 3 or a failed read. INFO's capabilities (word 12) bit 4 says the receiver has it. No protocol bump: an older
receiver answers 2 (unknown command).

    python scripts/mt_cli.py hdrlog [--raw]

prints the kept entries oldest first (`mt_cli.hdrlog_parse` decodes the sector; `test/test_mt_cli_hdrlog.py`).

## Erase

Like MTER, MTHL is a kernel record inside the kernel's line (0x4D8000..0x5D7FFF) and not a line of the registry's
`formats.txt`: ERASE EVERYTHING (0x4D8000 .. END) erases it; SLOT n, SAMPLES and DATA never name it. Wishes' ERASE ALL
MOD DATA never reaches below 0x5D8000.

## Checks

- `scripts/emu_multitone_rx.py --checks` (the stage-1 gate's `rx-checks`): install, FORGET, install, FORGET in stage
  1's receiver -> six entries in order with their fields; LOG answers the sector; with the recorder's writes made to
  fail, an install still succeeds and the next entry counts the two lost; a broken sector starts afresh.
- `scripts/emu_mt_route.py` (run by `rx-checks --guest`): Wishes' receiver records a FORGET with who 2 (booted as a
  guest) or 3, number 3, and the head's build id; INFO capabilities 31 / 29; LOG.
- `scripts/emu_s1debug.py` (`s1debug`): the debug chunk's head, version 2, its three entries.
