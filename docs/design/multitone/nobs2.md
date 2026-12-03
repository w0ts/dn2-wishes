# MULTITONE: the chain without the reset, again (nobs2): stage 1 decides before stock starts

Study of 2026-11-28 (branch `claude/nobs2`), stage A: the root cause, the design, the proofs, a staged plan. Nothing
built, the DN2 not touched. The User's conditions for bringing the route back (2026-11-28): the format guard (being
built on `claude/format-guard`), a full quiet-down of every peripheral, each proven, long tests on the DN2. The User's
decision the same day, after a first comparison: **"we should still do it: less drivers => less problems. faster."**
Stage 1 decides **before stock's own start-up**, with minimal drivers of its own for the panel, the keys and a
read-only +Drive path (section 2). The quiet-down of a fully started stock (the first nobs) is compared briefly in
section 3.

Marks: **[R]** read in code (stock 1.12 MAIN OS `scratch/dup-study/stock112.dis`, base `0x40000400`; the 1.12
bootstrap `scratch/sec112/section_2_bootstrap.aplib.bin`, disassembled at `0x800003fc` with the bench image's
`m68k-linux-gnu-objdump -m m68k:cfv4e`; digikit's emulator models in the bench image, `/opt/dk/emu`; ours); **[E]**
seen in the emulator (stock 1.12 from its entry, digikit `emu.dspboot` with its `SdGate` and `Esdhc` models, the bench
container on the Mac); **[U]** seen on the DN2 as a repo document or the coordinating session reports it; **[I]**
inferred, not measured; **[O]** open.

Read first: `docs/research/storage/drive-wipe-2026-11-27.md`, `docs/design/multitone/multitone-nobs.md`,
`docs/research/coldfire/guest-hang-2026-11-27.md`, `docs/design/multitone/format-guard.md` (on its branch).

## 0. The short answer

**Status (2026-11-28):** B0 and B1 done (B1 17/17 on the DN2, section 8); **B2 built and passed its emulator steps
(section 9)**, not yet on the DN2 (the stage-1 gate and the User's flash come next).

- **Why the old route's guest had no +Drive: found** [R + E; the part's pin behaviour I]. Stock's start-up checks a
  pin loop (`0x4012bddc`: drive port D bit 4, read port C bit 3) **before** its eMMC init. Port C bit 3 is also the
  IRQ3 pin, which that init then hands to the EPORT (`0xEC09404D |= 0x30`, `0x4012beec`) to wait for the card's busy
  on DAT0 (handler `0x4012bc48`, armed by the TRIM at `0x4012c80c`). At the decision point the host has run the init:
  `0xEC09404D` = `0x3C`, where a cold boot's check finds `0x0C` [E]. The old `nobs.c` left it, so the guest's check
  read a pin its GPIO no longer owned: `0x4243989C` = 1, `MT_READY` 0, as the DN2 showed twice [U]. Stock itself
  switches a pin back to GPIO before reading it (its power-fail handler, `0x40001a1c..0x40001a36`) [R]. The emulator
  missed it: its `SdGate` makes C3 follow D4 whatever the pin assignment [R `/opt/dk/emu/gpio.py`].
- **The +Drive and the SPI NOR share three pins** [R, new]: stock's `0x401328c4(sel)` takes a semaphore, then routes
  the bus to the eMMC (port E bit 4 low, `0xEC09404E` fields 2-7 = `01`) or to the NOR (bit 4 high, `11`, DSPI0)
  before every eMMC command and every NOR read. An external switch on port E bit 4 [I: the board]; the pin check is
  its continuity test. The bootstrap leaves the bus on the NOR's side (`0xEC09404E` = `0xFC`, `0x8000240a`) [R].
- **How sector 0 lost its header: not found** (section 1). No software path can write the card in the failed guest
  (the driver refuses everything while `MT_READY` is 0) [R]. Leading candidate [I]: the card left live (selected,
  4-bit high speed, clock running, never reset) under a guest with no driver, through a session, bus switches and a
  power-off. A cheap DN2 test is given (1.3); the early design does not depend on its answer, because it never leaves
  the card or the controller as a running stock left them.
- **The design (section 2)**: stage 1's decision moves from `0x400cf0f2` (stock's RTOS and drivers up) to the
  platform loader's call at `0x4000053E` (before stock's data init, BSS clear and `main`; interrupts masked; the data
  cache off), where `mt_init` already runs today. Three polled drivers of ours: **panel out** (UART8 transmit),
  **keys in** (UART8 receive), **+Drive read** (eSDHC by polling). Each saves the registers it will touch at entry and
  puts them back at exit, so a chain is a jump into a machine the bootstrap left, and "stock goes on" is a cold stock
  start. Both routes use it: the jump (the new default once proven) and our soft reset (the fallback).
- **The root write**: the one write stage 1 needs (pending, tries before a chain; the pick from the menu). Two
  options (2.5): **D** defer it to the guest's own boot through stock's driver (the early path stays read-only; a
  guest that hangs before its eMMC is up is not counted, STOP is the way out), or **W** one fixed-sector write of our
  own with read-back. Recommended: D for stage B1-B2, W only if the User wants the automatic fallback for early hangs.
- **Saving** [I, to measure]: the soft reset and the bootstrap's second pass (~1.2 s on the DN2), stock's start-up
  to the decision point (its BSS clear dominates: ~26 M instructions), stock's eMMC init on the host, `mt_init`'s two
  CRCs: **about 1.4-1.7 s per chain**, and the PLAY menu shows right after the bootstrap's logo. The reset route gains
  the same except the bootstrap pass (~0.3-0.5 s).
- **Plan and estimate** (section 5): B0 emulator models (1.5 days), B1 the three drivers in a Wishes TEST guest as a
  read-only probe on the DN2 (no flash, 3 days + 1 h DN2), B2 stage 1 early (2.5 days + the stage-1 gate + the User's
  flash), B3 soak (3 h DN2). **About 7-8 days of agent work.** Stop points after B1 and B2.

## 1. The root cause of the sector-0 damage

### 1.1 The facts

- 11-26: route on, several Wishes guest boots; 16:40 a guest with no +Drive (`MT_READY` 0, receiver status 4) [U].
  11-27 power-on: stock installed factory content, the +Drive emptied [U].
- 11-27, on the DN2 [U, CHANGELOG `v0.76.1-f2`]: route on, a Wishes 0.76.1 guest: pin check `0x4243989C` = 1,
  `MT_READY` 0, twice; the next STOP-held stock boot installed factory content.
- Stock formats at boot only when sector 0's first word is not `0xBEEFBACE` or flags bit 4 is set [R drive-wipe 1];
  the factory content alone (flags bit 1) overwrites presets, kits and project 0 without a format [R format-guard 8].
  **Which of the two ran in the 11-27 test is not recorded** [O]; the 11-27 power-on that emptied samples did format.
- The reset route: 50/50 overnight soak, 63 RESTARTs healthy, 2,048 presets identical (11-28) [U].

### 1.2 The candidates

| # | candidate | evidence | verdict |
|---|---|---|---|
| a | a write while the eSDHC or the card was half-initialised | the guest's init never started; the driver refuses every command while `MT_READY` is 0, after selecting the eMMC side (`0x4012cac0` then `0x4012cac8`) [R] | no software write [R]; a command formed by line glitches needs a valid CRC7 on CMD, and the check toggles DAT0 [I: negligible] |
| b | the card left mid-command at the jump | stage 1's last command is the root write (`0x4012CA60`: CMD23 reliable, CMD25 by eDMA 59, waits for command, transfer and DMA done) [R]; it returns early only on an error (`0x4012cc0a`, `0x4012cc1e`) [R]; the root writes worked (tries 2) [U]; `nobs.c` never read `PRSSTAT` [R] | possible only on an error path; the card's state at the jump was never read [O] |
| c | a DMA still running into the card | `nobs.c` stopped all requests and waited for channel 59 [R]; a stopped CMD25 would leave the card in RCV for the session [I] | as b |
| d | stock's init writing on a bad read | its init writes nothing to the user area; the format is the only sector-0 writer [R] | only as e |
| e | the mount read other bytes, the card fine | the STOP boot was a power-on, CMD0 first, the same code as every boot [R] | unlikely [I] |
| f | **the card lost data itself**: left in TRAN, 4-bit high speed, clock on (`SYSCTL` `0x000e010c` [E]), never reset, for a session with no driver; its lines switched to the NOR and back by the guest's NOR reads (the three COKi probes when the record read fails: `mt_read` passes them to stock's routine, which selects the NOR) [R]; its DAT0 driven by a GPIO after the failed check (field 2 of `0xEC09404E` left GPIO, port D bit 4 an output) until the next bus select [R]; then a power-off | each ingredient differs from a cold boot and from the reset route [R/E]; the eMMC's reaction is not in the repo [I] | **leading** [I], unproven |
| g | boot flags bit 4 or 1 | armed only by the service code and FUNC + 3 [R]; the guest could not write the record [R] | unlikely [I] |
| h | the eMMC's SLC set-up `0x4012c640` (CMD6 to EXT_CSD 141, 140, 156, 155) | only from the service menu and `0x4010c1c6`; the boot shows "MMC NOT IN SLC MODE" only (`0x4002f054`) [R] | ruled out [R] |

### 1.3 The cheapest DN2 test (optional now)

On the format guard's stage 1, a TEST build: (i) the old route back behind a test bit; (ii) at every decision point
sector 0's first 8 bytes and a CRC-32 of sectors 0, `0x800`, `0x40000`, `0x48000` and the flags word into the
stamps. One old-route boot; in the guest PEEK read-only `0xEC09404D/4E`, ports D and E, eSDHC `PRSSTAT`
(`0xFC0CC024`), `XFERTYP`/`CMDARG` (`0x0C`/`0x08`), `CMDRSP0` (`0x10`, the card's state), `SYSCTL`, `IRQSTAT`,
`0x402A12F0`, `0x4243989C` (never `0xFC0CC020`, DATPORT). RESTART: the record (changed in the session?). The User
powers off 10 s and on with STOP: the record (changed by the power-off?). Once more with a power-off during the guest.
~0.5 day + the stage-1 gate + 30 min of DN2; the card holds factory content and the guard asks before any format.
The early design does not need this answer; it explains 11-27 for the record and the release note. The User's call.

## 2. The design: stage 1 decides before stock starts

### 2.1 Where to hook

The platform loader replaces stock's `jsr data_init ; jsr bss_clear` at `0x4000053E` with one call
(`csrc/runtime/loader.S`): it runs `data_init`, places the chunks, zeroes each chunk's BSS, **calls each chunk's init
(here `mt_init`) before stock's BSS clear**, then stock's BSS clear [R]. `mt_init` runs there today on the reset
route (the MBHO mark). The early decision is `mt_init` itself:

```
mt_init (0x4000053E, SP 0x48000000, SR 0x2700, data cache off):
  a valid MBHO mark (the reset route's second half)  -> boot the window (today's code, unchanged)
  else: e_save()                      the registers our drivers will touch, read once
        e_keys_start(); e_mmc_init()  (bounded; any failure -> e_restore(), return: stock starts cold)
        the decision (stage 1's logic, moved): STOP / PLAY menu / root / pick / slot read, CRC, depack
        chain -> e_mmc_park(); e_panel_drain(); e_restore(); boot the window (jump)   [the default once proven]
              or the mark + our soft reset (the fallback)                              [the reset route]
        no chain -> e_mmc_park(); e_panel_drain(); e_restore(); return: stock starts cold
```

Stage 1's late hook at `0x400cf0f2` stays for what needs stock running: the format guard's question and check,
`mt1_member_late`, the receiver (`mt1_rx_hook`, `mt1_poll`), the DSP upload order. It no longer chains.

What is set up at that point [R unless marked]:

| item | state at `0x4000053E` | source |
|---|---|---|
| PLL, clocks, SDRAM controller, FlexBus | the bootstrap's; MAIN OS never writes them before the decision point | `multitone-nobs.md` 2.3 [E 11-25] |
| DDR | running: the bootstrap depacked MAIN OS into it | |
| stack, SR, VBR | SP `0x48000000`; SR `0x2700` (the bootstrap's hand-off); vector table filled with stock's default handler, VBR set (`0x40001992`, `0x400019b0`) | stock's entry `0x400004e8..0x4000053e` |
| caches | CACR `0x0008C000` (data cache off), ACR0/1 0; `mt_init`'s `cache_on`/`cache_off` turn write-through on and off | `multiboot.md` U1, `kernel.c` |
| module clocks (PPM) | the bootstrap's + 17-20, 32, 36, 37 (stock's entry); **eSDHC (51) off**: stock enables it in its init (`0x4012bf10`) | `0x400004f8..0x4000051a`, `0x4012bf10` |
| UART8 (panel) | set up by the bootstrap exactly as stock sets it (UMR `0x13`/`0x07`, UCSR `0xDD`, UBG2 `0x1A`; UIMR `0x02`); the panel controller answered the bootstrap's query (`F0 00`, reply tagged `0xF_`, `0x80000ff8`) and drew the logo; receive was by interrupt into the bootstrap's ring (`0x80001098`), now masked | `multitone-nobs.md` 8.2; bootstrap `0x80000926`, `0x80000ff8`, `0x80001136` |
| eSDHC | **never touched by the bootstrap** (no access to `0xFC0CC000..`): reset values; its clock gated | bootstrap scan [R] |
| the card | power-on: idle after power-up; RESTART or our soft reset: as the last session left it (TRAN) | |
| the shared bus | NOR side: `0xEC09404E` = `0xFC`, `0x4F` = `0x80`, DSPI0 set (MCR `0x80030C00`, CTAR0 `0xBE010020`); port E bit 4 an input | bootstrap `0x8000240a` |
| pins of the check | `0xEC09404D` = reset `| 0x0C` (C3 GPIO), port D bit 4 an input | bootstrap `0x80005538`, stock `0x40001c14` |
| EPORT | IRQ2 edge and enable (the power-fail line), set by the bootstrap and again by `0x40001c14` | |
| interrupts | INTCs masked by the bootstrap (`0x80000d7e`) [R]; level 7 (IRQ2) can still come: the power-fail handler is stock's at its vector | |
| DTIM0 | free-running (the bootstrap's): stage 1's clock (`DTCN0`) | |

### 2.2 Driver 1: panel out (UART8 transmit)

- **Does**: frames as stock and the bootstrap send them: a group `0x10|page`, column, 8 bytes; a show `0xB8`
  [R bootstrap `0x80001136`, `display-path.md`]. Polled: wait for TxRDY (USR bit 2), write UTB (`0xEC07000C`), as the
  bootstrap's `0x80000fda`. msg.c's and menu.c's drawing kept; only the bottom layer changes (today: stock's group
  sender `0x40131F04` and its ring).
- **Touches**: UTB only (writes), USR (reads). Never UMR, UCSR, UBG, UIMR, UCR.
- **Leaves**: TxEMP (USR bit 3) set: every frame whole, the show sent (`e_panel_drain`, bounded 150 ms as
  `mt1_panel_quiet`); the panel controller between frames, as after the bootstrap's logo.
- **Emulator proof**: a UART8 transmitter model (the one `emu_panel_quiet.py` added) on our path: every group whole
  at exit, TxEMP; the frames byte-equal to today's stage-1 frames for each screen (golden from the current gate).
- **DN2**: the screens look as today (camera); a RESTART right after a frame: no mixed pages (the guest-hang test).

### 2.3 Driver 2: keys in (UART8 receive)

- **Does**: polls RxRDY (USR bit 0) and reads URB, parses the panel's messages: header `(tag << 4) | channel`; tag
  `0x2` a button state bitmask of one channel (1 byte), tag `0x3` an encoder delta (1 byte), tag `0x7` 8 bytes, other
  tags skipped [R digikit `emu/panelin.py`, `display-path.md`]. Keeps the 7 channels' state; STOP, PLAY, YES, NO
  from stock's control table (today's `0x445A2E30` bit mapping) [R].
- **The open point** [O]: today stage 1 reads the keys held since power-on from stock's state at the decision point;
  stock sends `60 02 70 00` by polling (`0x400dba28`) before it sets UART8 up, and receives through its ring. Whether
  the panel controller reports keys already held without a prompt, on a prompt (`F0 00` as the bootstrap, or stock's
  four bytes), or only on a change, and how soon after the bootstrap's logo, is not in the repo. The bootstrap reads
  FUNC for its Early Start-up Menu, so the panel reports early at least to it [R strings, I]. **First DN2
  measurement of B1** (4.2): the raw bytes with `DTCN0` times for 500 ms, keys held and not.
- **Touches**: URB (reads: they pop bytes), USR (reads), UCR "reset error status" (`0x40`) if an overrun is flagged.
- **Leaves**: the receiver enabled, its FIFO as we left it (stale bytes are dropped by stock's own reset of the
  receiver at its UART8 set-up, and the guest's); UIMR untouched.
- **Emulator proof**: the parser fed byte streams: each key alone held from the start, two keys, a key pressed late,
  encoder noise, a partial message at the window's end, nothing at all; the decision table (STOP, PLAY, none) as
  today's `emu_multitone_s1` cases. A bound on the wait (the measured report delay + margin).
- **DN2**: STOP held, PLAY held, none, 10 power-ons each (the User) and the menu's keys (the coordinating session by
  the User's hand or the camera).

### 2.4 Driver 3: +Drive read path (eSDHC, polled)

- **Does** (stock's own sequence, `0x4012be52..0x4012c3b4`, seen command by command in the emulator [E]): the bus to
  the eMMC side (port E bit 4 low as an output, `0xEC09404E` fields to `01` as `0x401328c4(0)` and the init's
  `0x55`, `0x50`/`0x54`/`0x4D` as the init writes them **except `0x4D`'s IRQ3 field: we never use IRQ3**), the eSDHC
  clock gate on (PPMCR0 = 51), RSTA, 400 kHz, INITA, CMD0, CMD1 (`0x40FF8000`, until not busy, bounded 1 s),
  CMD2, CMD3 (RCA 2), CMD7, CMD6 BUS_WIDTH 4-bit (`0x03B70100`) and HS_TIMING (`0x03B90100`) with the clock raised,
  CMD16 512, CMD8 EXT_CSD (the size). Reads: CMD18 + CMD12 (or CMD23 + CMD18), **by polling DATPORT** (BRR, the
  watermark), no eDMA, no interrupts. **No write, TRIM, erase or EXT_CSD change other than the two volatile switches**
  (BUS_WIDTH and HS_TIMING reset at power-off and on CMD0). Stock's driver is not used: it needs its semaphores and
  interrupts.
  Skipped from stock's sequence: the pin check (ours is not needed; stock's own runs later on a pin we put back),
  CMD10/CMD9 (CID/CSD: not needed), CMD19/CMD14 (bus test), CMD6 ERASE_GROUP_DEF (`0x03AF0100`, erase only).
- **Touches**: eSDHC (all of it), PPM (gate 51), `0xEC09404E`, `0x50`, `0x54`, `0x51` (port E bit 4 to GPIO),
  port E direction and output, nothing of DSPI0.
- **Leaves** (`e_mmc_park`): the card idle: PRSSTAT inhibits clear and DAT0 high, CMD13 = TRAN (bounded), then
  **CMD0** (the card back to idle, as after a power-on except its supply; stock's init and the guest's start with
  CMD0 anyway); RSTA; the clock gate off; then the pins and the bus back to the saved values (2.6), **in that order**
  (no clock can reach the card while its lines move). A failure on the way -> the same park, then stock starts cold.
- **Emulator proof**: digikit's `Esdhc` model, extended in B0: the card's states (IDLE, READY, IDENT, STBY, TRAN,
  DATA, RCV, PRG) and DAT0 busy; PIO reads of CMD17/18 data (the model serves DATPORT reads for CMD8/CMD14 today,
  CMD18/25 by eDMA only [R `esdhc.py`]). Steps: the reads equal the card image (root, slot headers, a v1 and a v2
  slot, sector 0); **no write-class command ever reaches the model** (CMD24/25/35/36/38/6 other than the two
  switches: a hard fail); faults (no response, CRC error, busy stuck, a short card) bounded and parked; at exit the
  card IDLE, the controller at reset values, the gate off; then stock's own pin check passes and its init brings the
  drive up (`MT_READY` 1) with the honest `SdGate` (B0).
- **DN2**: our read of sector 0, the root and a slot header equal what stock's driver reads in the same boot
  (B1 probe, 4.2); stock's pin check 0 and `MT_READY` 1 after every probe boot (the 11-27 canary); read speed.

### 2.5 The root write

The root holds pick, pending, tries. Today stage 1 writes it before every chain (pending 1, tries + 1, so a guest
that hangs is counted and dropped after `MT1_TRIES_MAX`) and when the menu picks; the guest clears pending when
healthy (`mt_healthy`, stock's driver).

| option | how | for | against |
|---|---|---|---|
| **D: deferred** | the early path writes nothing. The kernel's patch in the guest (beside R1, U and the format guard's `0x4002ED5E`) writes pending/tries through **stock's** driver as soon as the guest's +Drive is up (its decision point `0x400cf0f2`); the menu's pick is written the same way by the guest it starts | the early drivers stay read-only; every write goes through stock's proven driver on a properly started controller | a guest that hangs **before** its +Drive is up, or comes up without one, is not counted: it is chained again at every power-on, and STOP held at power-on is the way out (the User's recovery since 11-25) |
| **W: one write of ours** | `e_mmc_root_write()`: no address argument (`MT1_DRV_BASE` inside), CMD23 reliable + CMD25 of one block as stock writes, CMD13 until TRAN and DAT0 high, read back and compared; only on the chain and pick paths | the automatic fallback after two failed tries stays for every hang | a write command in our new driver, on the User's card |

**Recommended**: D for B1-B2 (the User's "less drivers"); W as a separate, small step if the User wants the
automatic fallback back for early hangs, proven alone (the model sees exactly one write command, to `MT1_DRV_BASE`).

### 2.6 What every driver leaves, and the closed proof

`e_save()` reads, before anything else, every register in the drivers' declared write set (UTB excepted: write-only
data) and keeps the values in the kernel's RAM; `e_restore()` writes them back in a fixed order (eSDHC first, then the
bus pins, then port E) and reads each back, comparing. The proof is closed: **the registers written between
`mt_init`'s entry and its return or jump are a subset of the declared set, and each one ends at its saved value**,
except the declared consumable state (UART8's receive FIFO, the eSDHC after RSTA, which equals its entry values since
the bootstrap never touched it).

| driver | declared write set | ends as |
|---|---|---|
| panel out | UTB | TxEMP; nothing to restore |
| keys in | UCR (reset error status only) | receiver and transmitter enabled, as found |
| +Drive read | eSDHC `0xFC0CC000..0xFC0CC0FF`; PPM gate 51; `0xEC09404E`, `0x50`, `0x51`, `0x54`; ports E (direction, output); the card | reset values; gate off; the saved pin and port values; the card IDLE |
| caches (`mt_init` today) | CACR, ACR0, ACR1 | the bootstrap's (`cache_off`) |
| the decision's RAM | the window, the mark, the stamps, the kernel's own memory | above stock's image (`0x47800000..0x47F10000`) |

Interrupts are never enabled; no eDMA channel is used; DSPI0, the timers (DTIM0 read only), the INTCs, the SHARC,
USB and the watchdog are not touched at all. A level-7 power-fail (IRQ2) during the decision is taken by stock's
handler as at any cold boot moment (it parks the pins and waits for the power to go).

### 2.7 The two routes

| | today | early |
|---|---|---|
| decide, menu, root, slot read | after stock's start-up and eMMC init, stock's driver | at `0x4000053E`, our drivers |
| **jump** (nobs2) | - | `e_restore`, then the kernel's `boot()` (copy over `0x40000400`, patches, `go()`): the same code the reset route's `mt_init` runs after the reset, without the reset in between |
| **reset** (fallback) | mark, our soft reset, bootstrap again, `mt_init` boots | the same, decided earlier: no stock start-up, no stock eMMC init before it |
| guest sees | the bootstrap's state (reset route) | the bootstrap's state, plus nothing (every touched register restored, the card IDLE) |
| route chosen | root bit (withdrawn 11-27; back 11-29 under an early stage 1, 9.4) | the root's `MT1_ROOT_NOBS` again (default: reset), plus automatic fallback to the reset route when a park or restore read-back fails, recorded in the stamps |

Guests: the jump needs nothing of the guest's start-up beyond what the reset route needs (the machine is the
bootstrap's on both), so `nobs_ref.h`'s byte-for-byte start-up check can go [I: to confirm in B2 with a stock 1.11
guest in the emulator].

The format guard is unaffected: a boot that does not chain returns, stock starts, and the guard asks at the late
decision point as designed.

## 3. Brief comparison: quieting a fully started stock

The first route (and a "nobs2" built the same way) stops what stock 1.12's start-up and drivers started: about 150
registers, three interrupt controllers, five eDMA channels, four timers, two UARTs, DSPI0/1, the eSDHC and the card,
the pins and the caches; its guarantee is "nothing we did not list", and that list missed the pin that cost the
User's data. The early design leaves a running stock behind only when it returns (then stock simply goes on); on a
chain nothing of stock's has run. The quiet-down approach would need a DN2-measured reference for every register the
guest reads before writing (a test guest snapshotting them at `0x4000053E` on the reset route, compared word for word
with the quieted jump; about 4 days); the early design needs a closed write set (one emulator step) and costs more to
build because of the three drivers.

The inventory work still applies where it found facts: the shared bus, the IRQ3 pin, `nobs.c`'s UART8 and cache tail
(reused), the eSDHC state a running stock leaves (`SYSCTL` `0x000e010c`, `PROCTL` `0x22`, `IRQSIGEN` `0x00310003`,
last command CMD8 EXT_CSD in a plain stock run, CMD25 after stage 1's root write) [E].

## 4. Tests

### 4.1 Emulator (gate steps, stage-1 profile)

- **B0 models**: `SdGate` honest (C3 follows D4 only while C3 is a GPIO input, D4 a GPIO output on field 2 of
  `0xEC09404E`, and port E bit 4 low); **control: the old route's build (`e11c7ccc^`) fails its guest's pin check**,
  as on the DN2. `Esdhc` with card states, DAT0 busy and PIO CMD17/18. The UART8 transmitter of `emu_panel_quiet.py`
  plus a polled receiver fed by the harness.
- `early:writeset` the closed proof of 2.6, on every case below (a register outside the set, or one not back to its
  saved value, fails).
- `early:mmc` reads equal the image; no write-class command (D) or exactly one, to `MT1_DRV_BASE` (W); faults bounded;
  the card IDLE at exit.
- `early:keys` the byte-stream cases of 2.3.
- `early:panel` frames golden, TxEMP at exit.
- `early:stock` STOP held / no root / no +Drive: stock starts after `mt_init` returns and equals a plain stock boot
  (block order, MMIO writes and RAM to its decision point; P1's method), its pin check 0, `MT_READY` 1.
- `early:jump` and `early:jump2` (v1, v2 slots): the guest equal to its direct boot (P-N2's method: block order, MMIO,
  SHARC bytes, flash requests, RAM); stock 1.12, Wishes, and stock 1.11 as guests.
- `early:reset` the fallback: the mark, our soft reset, `mt_init` boots (the existing `s1:` cases, moved).
- `early:menu` the PLAY menu's cases (`s1:fm_*`) on the new layers.
- The existing hostile marks and images (P4), the update refusal (P8), `s1:panelquiet`, `s1:guest2x`, kept.

### 4.2 DN2

- **B1 probe (no flash)**: a Wishes TEST guest whose own loader-time init (the same point, `0x4000053E`, reached
  after stage 1's reset route, so the same bootstrap state as a cold boot) runs the three drivers read-only and
  records, for PEEK: the raw panel bytes with times for 500 ms; the parsed keys; the eMMC init's steps and times;
  sector 0's first 8 bytes and CRC, the root, slot 1's header; the saved and restored registers side by side. Then
  the guest's own stock start-up runs: **its pin check 0 and `MT_READY` 1** (the canary of 11-27), and its MmcFs
  sector-0 bytes (`obj + 0x1de70`, PEEK) equal ours. Guest quick checks only (the three rules); installed into a slot;
  50 boots by PICK and RESTART, 10 power-ons by the User (keys held and not). About 1 hour.
- **B2 (stage 1 flashed by the User)**: the stamps of every boot (route, why, each driver's result and time, the
  restore read-back), the camera stopwatch against the reset route (5 boots each, stock 1.12 and Wishes as guests).
- **B3 soak**: 200 chains by the jump (PICK once, RESTART every ~40 s after healthy); after each: the stamps, the
  guest's `0x4243989C` 0 and `MT_READY` 1, its sector-0 bytes `BEEFBACE`, stage 1's CRC of sectors 0/`0x800`/record
  unchanged at the next boot; every 20th boot the User powers off **during** the guest (the 11-26 case); every 50th a
  project saved and loaded, the presets' checksum through the web manager. PASS = 200/200, no record changed, the
  format guard never asked. About 3 hours.

## 5. Staged build plan and estimate

| stage | what | stops for | effort |
|---|---|---|---|
| **B0** | emulator models (honest `SdGate` + the old-route control, `Esdhc` card states and PIO, UART8 receive) | - | 1.5 days |
| **B1** | `csrc/multitone/early/` (`e_save.c`, `e_panel.c`, `e_keys.c`, `e_mmc.c`, read-only) + `early:mmc/keys/panel/writeset` steps; a Wishes TEST guest with the probe | **the User: install the probe guest; the B1 DN2 run** (keys' report timing decides 2.3's bound) | 3 days + quick checks + 1 h DN2 |
| B1.5 (optional) | the root-cause test of 1.3 | the User's call | 0.5 day + gate + 30 min DN2 |
| **B2** | stage 1 early: `mt_init` decides; msg.c/menu.c/list.c on driver 1; slot read on driver 3; D (the kernel's patch writes the root in the guest); both routes; `early:stock/jump/jump2/reset/menu`; the stage-1 gate with `--guest` | **the User: the stage-1 flash** (after the format guard is on the DN2) | 2.5 days + 76 min gate |
| B2.5 (optional) | W: our one root write, alone, with its proof | the User's decision on D vs W | 0.5 day |
| **B3** | the soak of 4.2 | the result to the User | 3 h DN2 + 10 power cycles |

**About 7-8 days of agent work**, plus three DN2 sessions. Risks: the panel's key report (2.3, measured in B1
before anything is flashed); PIO read speed (if too slow, eDMA channel 59 by polling, which adds it to the write
set); a guest whose start-up is not stock 1.12's (B2's 1.11 case).

## 6. Go / no-go and the User's questions

- **Go for B0-B1** now: nothing is flashed, nothing writes the card, and B1's DN2 run answers the two open points
  (the keys, our eMMC path on the real card) with stock's pin check as the canary.
- **B2 only after** the format guard is on the DN2 and B1 passed. **Release only after** B3 passes; with 1.3 run, the
  release note can say what wiped the +Drive on 11-27.
- Questions for the User (multiple choice in the coordinating session):
  1. The root write: **D** deferred to the guest (recommended; early hangs need STOP) / **W** one write of ours.
  2. The root-cause test 1.3: run it in B1.5 / skip it.
  3. The jump's default once B3 passes: on for every chain, the reset route as the automatic fallback (recommended) /
     off, the User turns it on.

## 7. Stage B1 as built (2026-11-28)

The User's decisions of 2026-11-28: the early decision point with three minimal drivers of our own; **option D** (the
early path never writes the +Drive); B1 first on the DN2, B0 (the emulator models) built in parallel for stage 1's
later gate.

### 7.1 What is in the guest

- `csrc/multitone/early/`: `e_panel.c` (UART8 transmit, polled; stock's frame bytes), `e_keys.c` (UART8 receive,
  polled; every byte logged with its `DTCN0` time, parsed by tag), `e_mmc.c` (the eSDHC by polling, read only),
  `e_save.c` (the declared registers read at entry, the pins and port E written back, read again and compared),
  `e_probe.c` (the B1 probe). The same files go into stage 1's kernel in B2.
- The probe runs at the Wishes guest's own loader-time init: SAFE MODE's kernel init (`sm_init`, the first chunk
  init the platform loader calls at `0x4000053E`), only in builds whose `scripts/gen_safemode_code.py` has
  `EARLY_PROBE` (this branch). Order: `e_save`; the keys' log starts (polled inside every wait from then on);
  `e_mmc_init`; seven sectors read (0, `0x800`, `0x40000`, `0x48000`, the root `0x4D8000`, slot 1's and slot 2's
  headers: CRC-32 and the first 16 bytes each) and 64 sectors from slot 2's header (CRC, time); `e_mmc_park`;
  `e_restore`; one line on the bottom page, **EARLY OK** (every read clean and sector 0's first word `BEEFBACE`) or
  **EARLY ERR**; the keys until 500 ms after the entry; `e_panel_drain` (TxEMP, 150 ms at most); `e_check`. Then
  SAFE MODE's init and the guest's normal start-up, which redraws the screen at its decision point.
- `e_mmc.c` is stock's bring-up (`0x4012be52..`) with its own register values: the pins as `0x401328c4(0)` and
  `0x4012be7a..` (never `0xEC09404D`, the IRQ3 pin), the clock gate (PPMCR0 51), RSTA, 400 kHz, INITA, CMD0, CMD1
  (`0x40FF8000`, 1 s at most), CMD2, CMD3 (RCA 2), CMD10, CMD9, CMD7, CMD6 HS_TIMING + the clock raised as stock,
  CMD13, CMD6 BUS_WIDTH + DTW 4-bit, CMD13, CMD16, CMD8 (EXT_CSD). Reads: stock's CMD18 word with its auto CMD12
  (`0x123A0036`), the data from DATPORT four words on each BREN (as the eDMA takes them for stock, WML 4): the words
  land in RAM as stock's buffers hold them. Left out: the pin check, the interrupts, the bus test (CMD19/14), the
  erase-group switch. The park: DAT0 high and the inhibits clear, CMD13 (must be TRAN), CMD0, RSTA, then the clock
  off (PPMSR0 51, only when PPMHR0 was seen to follow PPMCR0; else the clock is left on, as stock's init wants it).
  Every wait is bounded (DTCN0; a poll count where the timer does not move).
- **No card write, proved statically**: the guard `allowed()` in `e_mmc.c` lets XFERTYP take only the exact words of
  CMD0 1 2 3 7 8 9 10 13 16 18 and CMD6 with `0x03B90100` or `0x03B70100`; `scripts/check_early_readonly.py` (in the
  gate's code-fresh step, after the check that the built chunk is these sources compiled) holds the sources to: one
  XFERTYP write, in `cmd()`, behind the guard; DATPORT never written; no eDMA or RCR address; the IRQ3 pin never
  written; every case label of the guard in the read-only set; ten mutants of the true sources each refused. The
  compiled chunk's disassembly (2026-11-28): one store to `0xFC0CC00C`, DATPORT only loaded.
- In the emulator (the bench, from reset, 450 M instructions; one-off, not a gate step) [E]: the probe's commands
  reach the `Esdhc` model in this order: CMD0, CMD1 `0x40FF8000`, CMD2, CMD3, CMD10, CMD9, CMD7, CMD6 `0x03B90100`,
  CMD13, CMD6 `0x03B70100`, CMD13, CMD16, CMD8, then the park's CMD0; nothing else, 0 refused; then stock's own init
  runs from its CMD0 and **its pin check reads 0 and MT_READY 1**; the guest draws its UI (the gate's boot step).
  The probe stops at CMD8's data there (a data timeout) because the model has no write-1-to-clear IRQSTAT, serves
  no DATPORT data by polling and does not model RSTA: B0's work. The model's UART8 always reports a byte ready, and
  DTIM0 does not run from reset (the spin bounds hold the 500 ms window to 120,002 polls).
- `scripts/nobs2_probe_read.py` reads it all over PEEK (addresses from `safemode_code.json`), with the canary
  (`0x4243989C`, `MT_READY`), stock's own mount of sector 0 (`*(*0x44648940 + 12) + 0x1de70`, 8 bytes) and stage 1's
  stamps, and prints PASS or STOP with the reasons.

### 7.2 What B1 cannot tell

- The keys at a **power-on**: the probe runs after stage 1's reset route, so the panel controller has already been
  running stock's session (and stock read its keys) before the soft reset; B2's decision point follows a power-on
  directly. B1 shows what the panel sends after a soft reset with no prompt of ours; a key held through a RESTART is
  the nearest case. The probe never sends the panel anything but a frame (stock's early `60 02 70 00` at
  `0x400dbbd8` belongs to the panel controller's firmware check and update path [R], so it is not used as a prompt).
- The card's state at the probe: TRAN, left by stage 1's root write and its soft reset (not a power-on's idle); our
  CMD0 comes first either way.
- Bytes the probe reads from UART8 are not seen by the guest's stock: a key message consumed in the 500 ms is not in
  stock's button state (only the probe's log).

### 7.3 The DN2 session (the coordinating session runs it; the User does the power cycles)

Before: stage 1 `f2c324b1` in the flash, slot 1 the `pq` guest, REMOTE CONTROL ON in the guest.

1. `python scripts/mt_cli.py info` (the receiver answers, the root's pick 1). Install the probe guest:
   `python scripts/mt_cli.py install DN2wishes_v0.76.1_11-27_b1_e3443256_TEST.syx --slot 2`, then `pick 2`, then
   `restart`.
2. After each boot, once the UI is up (about 10 s): `scratch/remoteui/venv/bin/python scripts/nobs2_probe_read.py
   --out scratch/nobs2-b1.jsonl` (add `--keys` for the raw panel bytes). Look at the screen (or the camera) during
   the boot: "EARLY OK" on the bottom rows for about half a second, then the guest's bar.
3. 10 RESTARTs from the Mac, one read each. Then 3 RESTARTs with a key held through the restart (a TRIG key: no
   meaning at power-on [I]; never FUNC, which opens the bootstrap's Early Start-up Menu, never STOP or PLAY).
4. The User: 5 power cycles (off 10 s, on, no key), one read each; then 2 with a TRIG key held at power-on.
5. After the last read: `pick 1`, `restart`; `mt_cli info` shows pick 1, and the guest boots (the canary there too).

**Pass**, every boot: the verdict PASS: the canary (pin check 0, MT_READY 1), the probe ran as a guest
(`guest 1`), the +Drive init clean, 0 commands refused, sector 0 `BEEFBACE` and equal to stock's own mount bytes,
the root `MTRO` and slot 2's header `MTSL` in their first words, the park TRAN then IDLE, nothing "not as found",
TxEMP at the end; "EARLY OK" on the screen; the guest healthy after 30 s (`mt_cli info`: tries 0).

**Stop at once** (no more boots; `pick 1` from the next guest or stage 1, else STOP held at power-on gives stock
1.12): the canary wrong (pin check 1 or MT_READY 0: the 11-27 failure), refused > 0, any "not as found", a guest
that hangs or does not reach its UI, "EARLY ERR" with the canary wrong, or stock's format question / "INITIALIZING
+DRIVE" at any boot. "EARLY ERR" with the canary right is a finding, not a stop: read the record (which step, which
command, IRQSTAT) and report.

What to bring back: the `.jsonl` (one record a boot); the keys' first-message times and bytes (the open point of
2.3); the init and read times (the saving and the PIO speed, 5); the CID/CSD/EXT_CSD.

## 8. B1 on the DN2 (2026-11-28, guest DN2wishes_v0.76.1_11-27_b1_e3443256_TEST.syx in slot 2, stage 1 f2c324b1)

- 10 RESTARTs from the Mac and 7 power cycles by the User (5 no key, 2 with TRIG 1 held): **17/17 PASS**
  (scripts/nobs2_probe_read.py): the canary normal (pin check 0, MT_READY 1), the early +Drive init 27 commands, 0
  refused, CMD1 x5, OCR c0ff8080, the park in TRAN then CMD0, every saved register back to its entry value, sector 0
  `beefbace 00000000 00010000 00000000` equal to stock's own mount bytes (MmcFs at *0x44648940, +0x1de70), the root
  MTRO and slot headers MTSL read, the 64-sector read 19.5 ms, the panel's 61 bytes drained (USR 0c), healthy each time.
- **Keys: 0 bytes from the panel in the 500 ms window, even with TRIG 1 held through the power-on.** The panel does not
  report held keys on its own after a reset: the early keys driver must ask (the bootstrap's start-up query is the lead).
- One intermittent messed screen on a stage-1 FAILED TWICE fallback right after a quick power cycle (not reproduced on
  the next fallback); suspected the panel controller not fully reset by a short power-off (unverified).
- The reader's first version took the MmcFs object at +12 (read text); fixed in 96789f5d.

## 9. Stage B2 as built (2026-11-28 evening, branch `claude/nobs2-b2`)

The User's GO for B2 the same evening. Stage 1 decides at the platform loader's call; the late hook stays as the
fallback. Nothing of the B1 probe (its hook in the Wishes guest) is on `main`.

### 9.1 What runs where

- `kernel.c mt_init`: no mark (or RAM with no MBHO magic, a power-on) -> `mt1_early()` (`s1early.c`). A mark of ours
  that failed its checks -> no early decision: the late hook decides, so the tries are counted through stock's driver
  and a chain the kernel refuses cannot come round at every boot.
- `mt1_early`, in order (every wait bounded, every byte polled):
  1. `e_save`; the keys: the panel asked as the 1.12 bootstrap asks it at every boot, **`60 01`**, then one tag-2
     report from each channel 0..6 (read in the bootstrap: `0x80001276` clears its table, sends `60 01`, reads the
     seven reports; its normal boot then sends `60 02` at `0x80000c68` before it hands over; its Early Start-up Menu
     sends `60 00` and reads change reports at `0x80002b1e` / `0x800013ac`) [R]. This answers B1's open point (8):
     the panel reports nothing unasked, it answers this request. No reply within 100 ms -> **DEFER (keys)**.
  2. STOP held -> **DEFER (stop)** before the +Drive is touched: recovery is the late hook's path, unchanged; the late
     hook also takes STOP from the early reading (`keys |= early STOP`), so a STOP seen either time gives recovery.
  3. The data cache on (write-through, the kernel's `cache_on`); `e_mmc_init` (B1's driver) -> **DEFER (mmc)** when it
     does not come up, **DEFER (drive)** on a card smaller than the Multitone range.
  4. What writes the +Drive stays late: the format guard's prediction (`fmtguard.c mt1_fg_predict`, now read through
     the early driver) -> **DEFER (guard)** on anything it would ask about (or a flags word it does not read clean);
     the scheduled erase's request (`MTER` at `0x4D80F0`) -> **DEFER (erase)**. A read failing anywhere -> **DEFER
     (read)**.
  5. `stage1.c mt1_decide`: the same decision code as late (PLAY's menu, the root, a pick, FAILED TWICE, a removed
     pick's SLOT EMPTY list), reading through `mt1_rd` (the early driver), drawing through `mt1_p_group/show` (the
     early transmitter; msg.c and menu.c unchanged above that layer; the bar sends only the groups whose columns
     filled), the menu's keys from the panel's change reports (`60 00` when the menu opens).
     **The menu's keys (fix 2026-11-29, the User: UP/DOWN did nothing on the DN2 with 3fd10aa9):** when the menu
     opens, the keys are asked again (`60 01`, then `60 00`), so a PLAY let go since the first ask counts; every key
     that goes down in a tag-2 report is latched by `e_keys.c` and the menu acts on each latched press, as the
     bootstrap's start-up menu acts on each report (no 20 ms level debounce early: a short tap or one between two
     passes is kept); `e_keys.c` skips one data byte after every tag but 7, as stock's parser (0x4011ffbc). The bit
     map was never the cause: the bootstrap's table (0x80006e9c) and stock's state (0x445A2E30, the raw byte) agree
     with menu.c (UP ch 1 0x04, DOWN ch 1 0x20). The DN2's read (PEEK after PLAY let go, UP x3, DOWN x3, NO):
     `mt1_fm` end HELD, t_release 0, presses 0; `e_keys_st` errs 0 (no receive overrun), 60 tag-2 and 159 tag-3
     messages, every header tag 2 or 3 (the parse in step), the last header 0x38 (channel 8), chan[2] still 0x08 at
     the end. So PLAY's release was overwritten: the parser kept `hdr & 7`, laying channels 8..15 over 0..7 (PLAY
     and the arrows on 2 and 1) [the channel-10 report itself is past the 32-byte log: inferred]. The channel is now
     the low nibble, as stock's; channels 8..15 are counted (`rep[]`, every channel's reports) and never kept; the
     last 32 bytes are kept (`tail[]`) for the next read, in place of the first 32 with their times (the kernel's
     room: the encoders' sums dropped too). The sender polls the receiver once a byte.
  6. A chain (`stage1.c chain_early`): the kernel's checks on the staged guest (`mt_check_staged`; a refusal ->
     **DEFER (check)**); the root's new value packed into the mark's `spare[1]` (s1.h `MT1_RW_*`: pick, pending 1,
     tries + 1, last why chained; a menu pick's GONE bit cleared). **The jump** when the root has `MT1_ROOT_NOBS`
     (`mt_cli route 1`): the glass cleared (a stock guest diffs its first frames against a blank BACK), every driver's
     put-back (below) checked, then the kernel's `boot()` without the reset; a park or read-back that is not clean
     takes the reset instead (route_why CHECK). **The reset** otherwise: the same put-back, then our soft reset
     (`mt1_panel_quiet` is early-aware: UART8 drained by polling).
  7. Stock goes on (pick 0, no root, a bad slot, the menu's NO / 1.12 + MULTITONE): **STOCK**; the late hook then
     replays what was drawn through stock's sender (so stock's BACK holds the glass), writes the root the menu chose
     through stock's driver, and records the why. Its format guard still runs first.
- The put-back (`mt1_early_leave`) on every exit: the panel `60 02` (the bootstrap's hand-over state), the card back
  to IDLE (CMD13 TRAN, then **CMD0**), the eSDHC RSTA and its control registers written to their reset values
  (SYSCTL 0x00008008, PROCTL 0x20, WML 0x08100810, BLKATTR 0x00010000, CMDARG 0: constants, never what was read at
  entry), its clock gate off, the bus pins and port E as found (only when the +Drive was started), UART8 empty,
  `e_check` read-back. Stamps: 4 words at `MT_MARK + 0x70` (s1.h `MT1_EARLY_STAMP_AT`; `scripts/mt_state_read.py`
  prints them), the full record in the kernel's `mt1_early_st`.
- **Option D, the root write**: never early. In a guest the kernel booted, `fgstate.c` writes the packed root at the
  boot task's state call (`mt_fg_state`, the call 0x4002ED5E already patched for the format guard) through **stock's**
  driver, once, only when stock's state is 2 (mounted, formatted), MT_READY is set and the two driver entries hold
  stock 1.12's bytes (`mt1_dfr`: rc 1 written). A guest that hangs before that point is not counted (the User's
  choice of D; STOP held at power-on is the way out).

### 9.2 What B2 changes for stage 1 in flash -> stock (pick 0), the case of 2026-11-28's losses

With pick 0 (or no root, or the menu's 1.12 + MULTITONE) stage 1 now decides before stock starts and stock then starts
cold: the early driver ends with the card in IDLE (CMD0), the eSDHC reset with its registers at reset values and its
clock gate off, the pins as the bootstrap left them; stock's own pin check and eMMC init then run exactly as at a
power-on (the emulator: stock's start-up from `mt1_early`'s return to the decision point is block for block and MMIO
write for MMIO write the boot with the early decision skipped). What B2 does NOT change on that path: from stock's
start onwards it is plain stock 1.12 with its own driver (stage 1's late hook only replays the frame and, for a menu
pick, writes the root through stock's driver), so a session of stock 1.12 followed by a power-off leaves the card as
stock leaves it today. What moves: stage 1's root and slot reads are taken before stock starts, by the early driver,
which hands the card back IDLE; at 0x400cf0f2 stage 1 then only runs the format guard's prediction (its reads of
sector 0 and the working-state banks, through stock's driver, as before), replays the frame, and writes the root only
when the menu changed it. B2 does not touch stock's running session or its power-off behaviour, and nothing in it
writes a slot header: whether the header losses of 2026-11-28 come from stock's session (a write in flight at the
power-off) or elsewhere is not decided by this stage [O]. On the chained paths (a pick booting a guest) B2 does change
the session's start: the guest starts with the card IDLE after CMD0, never in TRAN as stage 1's root write left it on
the reset route (candidate (f) of 1.2's ingredient "left in TRAN" is gone; the guest's own session and its power-off
are its own).

### 9.3 Tests (emulator, `scripts/emu_multitone_early.py`, the stage-1 gate's `early:*` steps; `early-ro` quick check)

The harness models the panel controller's side of UART8 while the early decision runs (it answers `60 01` with the
seven reports of the keys the case holds, sends the case's key changes after `60 00`, and parses every byte stage 1
sends into the glass), PPMHR0 following the clock-gate writes, and DMA timer 0 moving at the kernel's reads; the honest
eSDHC and pin models (B0) are strict from reset. Every early decision is checked for: no call into stock's code, every
MMIO write in the declared set, read-only eSDHC commands, nothing written to the card, no eSDHC rule broken, the pin
and port bytes as at entry, the card IDLE and the clock gate off at the end, the code's own park/e_check/drain record.

Sandbox, 2026-11-28 (stage 1 built from this branch merged with main dc647ea3; times are one run each):

| step | parts | result | s |
|---|---|---|---|
| `early:stock` | nopick (decided early, the frame replayed into stock's BACK; stock's start-up from `mt1_early`'s return to the decision point equal to the boot with the early decision skipped: 6,722,489 blocks, 287 MMIO writes), noroot, stop (deferred; the late hook's RECOVERY MODE), nommc (CMD1 busy: deferred, the late hook chains as before) | PASS | 497 |
| `early:menu` | fm_pick (our soft reset, the root's value in the mark, nothing written), fm_stock (pick 0 written late through stock's driver, the frame replayed), fm_no | PASS | 309 |
| `early:reset` | the Wishes build, v1: run 1 (our soft reset decided early, the card untouched, the mark with the root word); run 2 (the guest equal to its direct boot at main and the decision point, its pin check 0, MT_READY 1); run 3 to the guest's boot task (the root written by the guest through stock's driver: `MTRO`, pick 1, pending 1, tries 1, last why chained) | PASS | 2,295 |
| `early:jump` | stock 1.12, v1, NOBS: the jump; the guest equal to its direct boot at main and the decision point (instructions, block order), its pin check 0 and MT_READY 1, the root word in its kernel (stock 1.12 on this card first writes about 12.9 MB of its own new data and reaches its boot task only past 2.5 G instructions, so the write is proven with the Wishes guest) | PASS | 832 |
| `early:jump2` | the Wishes build, v2, NOBS: the same, run on to the guest's boot task, where the guest writes the root through stock's driver (rc 1, once) | PASS | ~2,900 |

Unchanged behaviour where the early decision defers (every other harness has no panel model, so its `60 01` gets no
reply and the late hook decides as before): the stage-1 profile's quick checks (preflight, code-fresh, reset-quiet,
early-ro, rebuild, coldfire, rammap, boot) and 75 emulator steps (`s1:*` with the PLAY menu's `fm_*`, `member:*`,
`s1:panelquiet:*`, `nobs:*`, `erase:*`, `lock`, `fg:*`, `s1:wishes`, `s1:wishes2`, `early:stock`) all PASS
(`ship_gate.py --profile stage1 --only ... --jobs 4`, 3,120 s), and the Wishes profile's preflight group with rammap and
boot on the Wishes build of this tree (181 s).

The first runs found, and the code now handles: digikit's eSDHC keeps SYSCTL's clock bits through RSTA (the store
lands after the model's reset), so the park writes the reset values back explicitly; stock 1.12 itself reads SYSCTL
before its own RSTA (`0x4012bf62`), and that read was the one difference from the skipped boot. And a STOP read early
but missing from stock's own key state at the decision point now still gives recovery.

Not measured here [O]: the panel's reply time to `60 01` on the DN2 (the bound is 100 ms; the bootstrap allows about
100 ms a byte), the PIO read speed of a whole slot (B1's 19.5 ms for 32 KiB included a bit-by-bit CRC of every word;
the slot staging computes no CRC while it reads), the timings of a chain and the camera stopwatch (4.2's B2 session).

### 9.4 The jump switched on from the guest (2026-11-29, the User: "switch it on, i want to test")

Stage 1 ba801720 (in the DN2's flash) takes the jump when the root has `MT1_ROOT_NOBS`, but every receiver refused to
set that bit since 2026-11-27. ROUTE 1 (`mt_cli.py route nobs`) is now taken only when the stage 1 in the flash decides
early; else status 5 (NOT EARLY), nothing written (`guestrx.c`, multitone's `docs/protocol-7d03.md` 2.6):

- the Wishes guest reads the kernel's head at `MT_LOAD` (`mt.h struct mt_head`, in the kernel's constant span): booted
  by the kernel (its state's why 1) AND either the new capability bit `MT_HEAD_EARLY` (`mt_head.spare` bit 0, set by
  `kernel.c` when built with `MT1_EARLY`, so every stage 1 built from now on) or a build id in `rx_early_builds`
  (`0x09A66287`: `mt_head.build` of `DN2multitone_s1_ba801720_TEST.syx`, read off the cleared file; f2c324b1's is
  `0xC88150EA`, not listed). Wishes flashed as the OS, or a guest of an older stage 1: status 5;
- stage 1's own receiver takes it when built with `MT1_EARLY` (the one in the flash, built before, still answers 1).

Tests (sandbox): `scripts/emu_mt_route.py` on the Wishes build (5 cases: no kernel, f2c324b1's head, not booted ->
status 5 and nothing written; ba801720's head and a head with `MT_HEAD_EARLY` -> status 0, the root written once with
flags 1; ROUTE 0 always taken), run by the stage-1 gate's `rx-checks` (`--guest`); `rx` now expects ROUTE 1 taken.
