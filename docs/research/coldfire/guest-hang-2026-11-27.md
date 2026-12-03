# Guests freeze under Multitone stage 1 (2026-11-27): resets that cut the panel link, and SAFE MODE's second counter

Study of 2026-11-27 (branch `claude/guest-hang`), stage A: the causes and the fix proposed; built the same day
(`claude/panel-quiet`, "The fix as built" below). The DN2
was not touched. Marks: **[R]** read in the stock 1.12 image (`scratch/sec112/section_3_MAIN_OS.bin`, base
`0x40000400`) or in our code; **[E]** seen in the emulator; **[I]** inferred, not measured; **[O]** open.

## The facts (handed to this study)

Stage 1 `DN2multitone_s1_a1d1937d` (reset route only), guests Wishes 0.76.1-f2 (`5a02b95e`, slot 1) and 0.72.1-mtN
(`a19e069d`, slot 2):
1. the first two guest boots after the flash: very unresponsive, pages mixed up, no healthy report; then FAILED TWICE
   and 1.12 came up "half locked, screen messed up";
2. a later boot of f2: healthy (`healthy_state 5`: 30 s of UI passes, the root cleared), but froze about 10 s right
   after its UI appeared;
3. mtN freezes the same way;
4. a fresh PICK 2 and ONE power-on: the root reads pick 2, pending 1, tries 2 (the guest restarted by itself once),
   then FAILED TWICE, then 1.12;
5. a STOP-held boot (a power-on, plain 1.12 + Multitone) is always fine.

## Summary

Two causes, both in code that runs only around our own soft resets, so no emulator step saw them:

- **A. Our soft resets cut the panel link mid-command** (stage 1's chain reset, every time; Wishes' SAFE MODE reset;
  RESTART). Stock's own reset waits for UART8's transmitter to empty first; ours do not. The panel controller survives
  SOFTRST and is left parsing the stream off by a byte or more until a power cycle [R + E timing; the panel's
  reaction I].
- **B. SAFE MODE still counts failed boots inside a Wishes guest, beside stage 1's root** [E]. A guest boot that does
  not reach 30 s of UI (a freeze from A, a power-off) leaves SAFE MODE's record pending; the next chain of that build
  resets at its decision point (`sm_reset_safe`: the "restart by itself", cutting its own 1,281-byte frame), stage 1
  chains again (tries 2), and that boot runs in **SAFE MODE** (stock code put back, an empty project, no Wishes UI,
  never healthy). Next pass: FAILED TWICE. Fact 4, measured.

The guest's own code, run long and compared with its direct boot, is clean [E].

## A. Our soft resets cut the panel link

The panel controller is not reset by SOFTRST [R `docs/design/multitone/multitone-nobs.md` section 2]. A group is 10
bytes (`0x10|page`, the column, 8 bytes), a show is `0xB8` [R `docs/research/coldfire/display-path.md`]. Cut inside a
group, the controller parses what comes next off by the bytes it lost: the bootstrap's panel query, stock's
`60 02 70 00` at `0x400dba28`, then every frame [I]. Only a power cycle restarts it.

- **Stock waits; we do not [R].** Stock's soft reset `0x40005608` calls `0x400023f6` first: queued (`0x4058E5D8`)
  0, the 1 KiB ring's count (`0x4058E5E8`) 0, then **UART8's USR (`0xEC070004`) bit 3, TxEMP**. Its second reset path
  (`0x401391f0`) does the same. The no-reset route's quiesce waited for TxEMP too (`csrc/multitone/nobs.c` line 138,
  "the panel's last bytes out"). Stage 1's `reset_with`, Wishes' `sm_reset_safe` ("stock's own ... without its wait",
  its comment), `mt_rx_poll` (RESTART) and SAFE MODE's `question.c` never read TxEMP.
- **Stage 1, every chain [R, E].** `chain()` (`csrc/multitone/stage1.c`) queues the bar's last update,
  `mt1_bar(MT_PROG_S1_END)` (141 bytes: 14 groups and a show), then `mt1_show_drain()` and `reset_with()`.
  `mt1_show_drain` (`csrc/multitone/msg.c`) waits for busy (`0x4058E5BC`) and queued only; busy is cleared by the
  TX-done interrupt (`0x40001e7c`) when the eDMA has handed UART8 its last byte, not when it is out (a byte is 64 us at
  156,250 baud). `scripts/emu_reset_cut.py` [E] (stage 1 a1d1937d chaining f2, the eDMA completed the moment anything
  waits on it, the unit's best case): the last update ends `12 70 81 81 ff 00 00 00 00 00 b8` (page 5's last group,
  column 112, the show); the show byte is queued **5,866 instructions** before the RCR write, `mt1_show_drain`
  returns **767 instructions** before it, and nothing reads `0xEC070004` after stock's start-up polls (`0x400dba2e`,
  `0x400dba48`, 26.9 M). At stage 1's 106 to 224 M instructions a second [R multiboot.md] 767 instructions are 3 to
  7 us: well inside the byte time of what UART8 still holds (the byte being shifted at least; the buffer's depth is
  not in the repo [O]).
- **The guest's SAFE reset [E].** Boot B below: `sm_late` draws the guest's whole frame (`mt_prog_guest(0)`, 1,281
  bytes, 82 ms on the wire), reads and writes SAFE MODE's record, and `sm_reset_safe` writes RCR within the same
  million instructions as the frame's show (5 to 10 ms at those rates [I]): most of the frame is cut.

## B. SAFE MODE's counter inside the guest [R, E]

`csrc/safemode/normal.c`: `sm_late` writes the record with pending 1 at every boot; `healthy()` (from `sm_poll`,
after `SM_HEALTHY` = 3,630 panel ticks, 30 s of UI passes) clears it and calls `mt_healthy` (which clears the root).
At `sm_late`, a pending record with `safe_tries` < 2 means: `safe_tries` + 1, a SAFE mark at `0x476F8000` (RAM,
kept through SOFTRST), our soft reset. Stage 1 never reads that mark; its root is still pending, so it chains again;
the guest's SAFE MODE kernel (`csrc/safemode/kernel.c`) finds the mark and turns that boot into SAFE MODE.

`scripts/emu_guest_long.py --mode safe` [E] (f2 under a1d1937d, each boot with the +Drive the previous one left, the
mark's RAM carried across the reset as the DDR keeps it; stage 1 not reading `0x476F8000` is [I]):

| boot | root before | what happened |
|---|---|---|
| A, an earlier unhealthy boot | pick 1, pending 0, tries 0 | chained; `sm_late` wrote SAFE MODE's record (pending 1); cut off at 300 M (a freeze, a power-off) |
| B, a fresh PICK and a power-on | pick 1, pending 0, tries 0 | chained (tries 1); `sm_late` -> `mt_prog_guest(0)` -> 3 reads, 1 write -> `sm_reset_safe` -> RCR at 48 M, stock's ring busy with the frame's DMA; the mark: `SMMK`, kind 1 SAFE, why 1, stock 1 |
| C, the same power-on | pick 1, pending 1, tries 1 | chained (tries 2); SAFE MODE applied (`sm_why` 1): no `sm_late`, no Wishes UI (`wr_poll`, `sm_poll`, `mt112_*` never ran in 1.2 G), stock's own whole-frame draw, never healthy |

The next stage-1 pass reads tries 2, pending 1: FAILED TWICE, 1.12. The guest recovers only after `safe_tries` is
spent (two more PICKs) and a normal boot then reaches 30 s of UI (fact 2's healthy boot fits that) [I].

`healthy()` is reached only while the UI task keeps calling `wr_poll` for 30 s of panel ticks (a timer's, not the
panel controller's [R display-path.md]); a SAFE MODE boot never reaches it [E]. Fact 2 (healthy, yet frozen) means the
UI task ran on: the freeze was on the panel's side [R + I].

## How the facts fit

| fact | explanation |
|---|---|
| 1 | each chain cuts the panel (A): mixed pages, the keys through the same controller (unresponsive) [I]; the unhealthy boots leave SAFE MODE pending (B), so the next chain resets and runs SAFE MODE, then FAILED TWICE; 1.12 runs on a panel cut several times in that power-on [I] |
| 2 | a boot after `safe_tries` was spent: normal, healthy after 30 s of UI; its panel cut by stage 1's reset (A) [I] |
| 3 | A and B do not depend on the guest's build: mtN the same |
| 4 | B, as measured: boot B and C of the table [E] |
| 5 | STOP is held at a power-on: a fresh panel controller, no reset after stage 1's STOP frame, no guest [R] |

## Why it started now [R]

- `2706dd8d` (11-25 16:50, boot messages): stage 1's frame went out when the slot's header was read, hundreds of ms
  before the reset: the wire was idle at the reset. Reset-route guests worked.
- `5efdbfff` (11-25 23:32, the progress bar): `mt1_bar(MT_PROG_S1_END)` just before the drain and the reset (A on
  every chain), `mt_prog_guest(0)` just before `sm_late`'s SAFE reset.
- 11-26 morning, the fast-menu stage 1 with the bar: "0.72.1-mt restarted to stock (an untested pairing)" on the reset
  route (CHANGELOG): the same symptom.
- 11-26 ~14:10 to 11-27: the no-reset route (TxEMP waited): guests fine. a1d1937d withdrew it (the +Drive wipe), so
  every chain is back on the reset route, now with the bar.
- The gate: since `5efdbfff` a Wishes guest's chain compares only main and the decision point with its direct boot
  (its draws are MMIO a direct boot does not make); the end differed yesterday too
  (`worktrees/mt-agents/mtname/gate_logs_a19e069d/s1_wishes2.log`). Nothing new differs today. No step models UART8's
  transmitter; the chain's run 2 boots the guest **with no +Drive** (`emu_multitone_s1.run2` passes no card), so
  SAFE MODE's record, `mt112_boot` and `mt_healthy` never ran there, and no step chains twice.

## The guest run long [E]

`scripts/emu_guest_long.py` (the build server, 4 CPUs, peak 1.75 GB a run): stage 1 a1d1937d's chain2 run 1, then
the guest booted by the kernel with run 1's +Drive, stock's panel ring drained as its TX-done interrupt does; the
control is the same guest booted directly on the same card.

| run | to | faults | soft resets | UI passes | panel frames | shows | +Drive reads/writes | end |
|---|---|---|---|---|---|---|---|---|
| f2 chained | 3.0 G | 0 | 0 | 8 | 9 | 37 | 9,505 / 239 | idle; the glass = the direct boot's, byte for byte |
| f2 direct | 1.5 G | 0 | 0 | 8 | 9 | 11 | 9,505 / 239 | idle (`mt112_state` 1: compatible, no question) |
| mtN chained | 1.2 G (stopped) | 0 | 0 | 8 | 9 | 13 | 9,505 / 239 | idle |
| stage 1 FAILED TWICE | 1.2 G (stopped) | 0 | 0 | - | 1 | 3 | - | idle |

"Idle" is the boot task's `bras .` at `0x400cf246` after it started the UI task: nothing left to do with no key and no
timer item. The 26 extra shows are the guest's bar steps. Not modelled: the panel controller (its parser, its keys),
UART8's transmitter, real time, the +Drive's real contents (a sparse card).

## The fix as built (2026-11-27, branch claude/panel-quiet; the User's decision: this fix alone)

- **A.** `mt1_panel_quiet()` (`csrc/multitone/msg.c`, declared in `csrc/multitone/guest.h`), linked into stage 1,
  Wishes' page chunk and SAFE MODE's kernel chunk (`gen_safemode_code.py`): stock's `0x400023f6` bounded. With
  interrupts as the caller had them (on) it waits for busy 0, queued <= 0, the 1 KiB ring's count <= 0 and UART8's
  TxEMP; then masks interrupts and tests again (so nothing is queued between the test and the reset; else unmasked
  and waited again); at most 150 ms by DMA timer 0 and 2,000,000 polls, then the reset anyway (masked). It records
  `mt1_quiet` (calls, polls, end: 1 quiet, 2 timed out). Called before every RCR write of ours: stage 1's
  `reset_with` (`mt1_show_drain` is gone), `normal.c` `sm_reset_safe`, `guestrx.c` `mt_rx_poll` (RESTART, in
  stage 1 and Wishes), `question.c` `normal_once`. Those four are every RCR access in `csrc/`
  (`scripts/check_panel_quiet.py`, in both gates' quick steps).
- **B.** `mt_guest_booted()` (`guest.h`, msg.c's test of the kernel's head and state, the state pointer held inside the
  kernel's RAM). In a guest: `sm_late` reads and writes no record and makes no reset (`sm_state` 10), the STOP
  entry is off, `healthy()` reports to `mt_healthy` and writes no record; the SAFE MODE kernel's init ignores a SAFE
  mark (`sm_why` 6). A Wishes flashed as the OS keeps SAFE MODE as before (`safeboot` parts a to s4 unchanged).
- **Gate.** Stage-1 profile: `reset-quiet` (the static check), `s1:panelquiet:chain|chain2|fm_pick` (UART8 modelled,
  `scripts/emu_panel_quiet.py`) and `s1:panelquiet:cut` (the control), `s1:guest2x` (`emu_guest_long.py --mode
  guest2x`), `--guest` required, `s1:wishes`/`s1:wishes2` with run 2 on run 1's +Drive (`--drive2`: no soft reset
  in the guest's boot, `sm_state` 10). Wishes profile: the static check in `code-fresh`, `safeboot` part g (a
  guest boot: no reset, no record write, an old mark ignored).
- **Measured** (emulator, stage 1 of this branch chaining stock 1.12): with the model, `mt1_panel_quiet` polled
  130,968 times (2.1 M instructions: the bar's 141 bytes at 15,000 instructions a byte) and the reset found the ring
  idle and UART8 empty; the control without the wait cut 141 bytes (busy 1, 139 queued).

## The fix (proposed, not built)

**A.** One routine in `csrc/multitone/msg.c` (linked into stage 1 and Wishes' page chunk), `mt1_panel_quiet()`:
stock's `0x400023f6`, bounded and called with interrupts still on:
1. wait until busy = 0, queued = 0 and the 1 KiB ring's count = 0 (the TX-done interrupt moves queued bytes on);
2. then until UART8's USR (`0xEC070004`) has TxEMP (bit 3);
3. at most 150 ms by DMA timer 0 and a count of polls (the drain's bounds today); on time-out reset anyway.

Called before the `move.w #0x2700,sr` of every SOFTRST of ours: stage 1 `chain()` (replacing `mt1_show_drain`, whose
`shown` shortcut goes), `normal.c` `sm_reset_safe`, `guestrx.c` `mt_rx_poll`, `safemode/question.c`. The smallest
stage-1-only change: steps 2-3 added to `mt1_show_drain`.

**B.** SAFE MODE stands down in a guest: in `sm_late`, when the Multitone kernel booted this firmware (its head at
`MT_LOAD`, state "booted", as `guestrx.c` `booted_as_guest()` and `msg.c` `guest()` test it), no record and no
reset (a new `sm_state`, e.g. 10 "a Multitone guest"); stage 1's root is then the one failed-boot counter and STOP at
power-on the recovery (the User's design, 2026-11-25: "a guest that fails to boot is dropped after two tries"). The
SAFE MODE kernel should also ignore a SAFE mark on a guest boot (a mark left by an older guest build). `healthy()`
keeps calling `mt_healthy`. Direct (flashed) Wishes boots keep SAFE MODE as today.

Recovery on the DN2 today: a power cycle (the panel controller restarts); a guest stuck in B needs two fresh PICKs
(its `safe_tries` spent) and then 30 s of UI, or stays on STOP-held 1.12.

## The gate steps that would have caught them

- `s1:panelquiet`: in `scripts/emu_multitone_s1.py`'s chain cases (and the fast menu's pick) and in a guest case
  that takes `sm_reset_safe` and RESTART, UART8's transmitter modelled (the eDMA moves a byte per 64 us of DMA-timer
  time into a buffer and a shifter; TxEMP only when both are empty); at every RCR SOFTRST write the ring idle and no
  byte in UART8, else FAIL naming the bytes cut. Plus a static check (code-fresh): every write of `0xEC090000` in
  `csrc/` is preceded by `mt1_panel_quiet`.
- `s1:guest2x`: `emu_guest_long.py --mode safe` as a step: two chains in one power-on with the +Drive and the RAM
  kept; PASS only when the second chain boots the guest normally (no SAFE reset, no SAFE MODE).
- **`--guest` mandatory** for the stage-1 clearing, and the chain's run 2 boots the guest with run 1's +Drive. On its
  own `--guest` would not have caught A (stage 1's cut needs the UART model), but B needs a Wishes guest and a card.

## Builds to gate again

- Stage 1: a new build with `mt1_panel_quiet` and the new steps: the full `ship_gate.py --profile stage1 --guest`.
- Wishes guests: rebuilt with the A calls and B (f2 and any other guest in a slot): the guest quick checks, the
  SAFE MODE steps (`safeboot`) and the new guest cases. Old guests (f2 5a02b95e, mtN) keep B and their SAFE-reset cut
  under a fixed stage 1.

## Open [O]

- UART8's transmit buffer depth and whether the panel controller ever re-synchronises short of a power cycle: only the
  DN2 shows it. A unit check with the fixed builds: ten chains in one power-on (PICK + RESTART), the screen clean.
- The SAFE MODE record on the DN2 for f2 and mtN (Wishes' INFO / PEEK of `sm_state`: 3 = went SAFE) to confirm B
  there; that stage 1 leaves `0x476F8000` untouched (the emulator carried it by hand).
