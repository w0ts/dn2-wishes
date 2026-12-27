# The JANK menu host: what jank and Optimist send (LIVE STATUS protocol 23)

Wishes 2.0, 2026-12-22. The DN2 side is `csrc/livectl/jank.c` and `live.c`; the whole protocol is in
[`live-control.md`](live-control.md) ("44 LIVE", "Stage 9: JANK MENU"). This page is for the host sessions (jank,
Optimist) so they can do their part.

## What changed on the DN2

The User (2026-12-22): "could the jank menu entry only appear when a real yank or optimist (emulating jank) is
connected ?". From protocol 23 the JANK row in SETTINGS is there **only while live control is on with LIVE ON's
bit 6** (`0x40`, `LC_MENU`: "this host draws the JANK menu"). Without that bit there is no JANK row, even with live
control on. The row appears and goes away by itself, at once when SETTINGS is open (else the next time it opens). A
JANK page that is open when the host leaves or drops the bit closes (JANK OPEN push / LIVE STATUS: open 0, reason 3).

Fades (Launchpad, cue) and the Wishes app never set bit 6, so they never show the row.

## What the host sends

1. **Read the protocol first.** LIVE STATUS (`44 {0}`) answers before LIVE ON; its byte 0 is the protocol.
2. **From protocol 23 on, keep `0x40` in every LIVE ON** you send: `44 {1, what}` with `what = your usual bits | 0x40`.
   LIVE ON *replaces* the bits (it does not OR them): a LIVE ON without `0x40` (for example the one sent again when the
   Launchpad comes or goes, or when the DAC's VOL role changes) removes the row and closes an open JANK page.
   The usual bits stay as they are: `0x01` note push (with a Launchpad), `0x02` the DAC role, `0x04` step push,
   `0x08` the DAC follows VOL; jank and Optimist never set `0x10` (the Wishes app) or `0x20` (Fades' Overbridge cue).
3. **Below protocol 23 never send `0x40`.** An older DN2 answers a LIVE ON with an unknown bit with status 2 and does
   **not** turn live control on (the same trap as `0x08` before protocol 17; jank's `dacvol_refused` handling). If a
   LIVE ON with `0x40` is answered 2, send it again at once without it.
4. LIVE STATUS byte 1 echoes the bits the DN2 holds: `& 0x40` says the row is offered.
5. Nothing else changes: 62 JANK PAGE, 63 JANK KEY, 64 JANK OPEN, the lease (any live request within 10 s), LIVE OFF.

A host alone (no Launchpad, no DAC) used to send `what = 0x02` from protocol 15 (live control counts as on only while
`what != 0`); from protocol 23 it sends `0x42`.

## In the code today (read 2026-12-22, not changed here)

- jank: `core/jank_dn2live.c` `send_on()` builds `what` from `WHAT_PUSH_NOTES`, `WHAT_JANK_DAC` (from `DAC_PROTO` 15)
  and `want_vol()` (from 17). The new bit goes there, gated on `d->dn2_proto >= 23`, with a refusal fallback like
  `dacvol_refused`.
- Optimist: it builds the same driver from its copy of jank's core (`third_party/jank/jank_lpdn2.c` and the live
  control code with it), so it gets the bit when that copy is updated.

## How it was checked on the DN2 side

Emulator step `livectl-jank` (`scripts/emu_live_ctl9.py --part menu`): no host, no row (the SETTINGS walk equal to
stock's, pixel for pixel); LIVE ON `{1, 0x01}`: no row; LIVE ON `{1, 0x41}` with SETTINGS open: the row at once, JANK at
index 8; LIVE OFF, the bit dropped, and the lease running out while the page is open: the page closed and the row
gone; the host coming while SETTINGS is closed: the row there when it opens.
