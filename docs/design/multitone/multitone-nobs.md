# MULTITONE: chaining a firmware without the second bootstrap pass

Study of 2026-11-25 (sections 0-7), then **built the same day** on the User's decisions (section 8: what was built,
the emulator proofs, what stays for the DN2). Nothing flashed, the DN2 not touched. The study's base:
`claude/multitone-s1` `bc3ecd38` (`docs/design/multitone/multiboot.md` "Stage 1", "Stage 2b", "Stage 1 speed";
`csrc/multitone/stage1.c`, `kernel.c`).

Marks: **[V]** measured here in the emulator (stock 1.12, digikit `emu.dspboot`, the bench container on the Mac);
**[D]** read here from the image (objdump `m68k:cfv4e`); **[R]** from a repo document, cited; **[I]** inference, not
measured; **[O]** open.

## 0. The short answer

- Today a chain is: stage 1 decides at `0x400cf0f2`, stages the guest in the window, **our soft reset**, the
  **bootstrap runs again** (flash read and depack of the host's MAIN OS, its fixed 300 ms wait, the panel query), the
  host's start-up reaches the loader, `mt_init` checks the window again (two CRCs) and copies the guest over
  `0x40000400`. The chain costs +2.9 s over a direct boot on the DN2 (the brief's measurement); the second bootstrap
  pass is about 1.2 s of it (the brief's measurement; the emulator estimate was 0.8 to 1.6 s, multiboot.md "Stage 1
  measurements").
- **Without the reset**, stage 1 would quiesce what the host started, put the caches back as the bootstrap leaves
  them, copy and patch the guest (kernel.c's code) and jump. Saving: **about 1.3 s** [I]: the bootstrap pass (about
  1.2 s) and `mt_init`'s two CRCs (21.6 M instructions, 0.1 to 0.2 s at the stage-1 rates), so the chain would go from
  +2.9 s to about +1.6 s.
- **What the host has running at the decision point** (section 2, [V]): three interrupt controllers with 14 sources
  unmasked, **one of them at level 7** (EPORT IRQ2, which the SR mask cannot hold off); four eDMA channels with their
  requests on, **two writing RAM whenever a byte arrives** on the panel UARTs; two PITs and two DMA timers counting
  with interrupts; UART8 and UART9 running; DSPI1 configured; the eSDHC in 4-bit high-speed mode; the data cache on
  in copyback for `0x40000000..0x47FFFFFF`; the vector table filled with the host's handler addresses.
- **Every item can be put back from software** (section 3): mask and stop at the source, wait for the eDMA to go
  idle, invalidate the caches with `movec` (no geometry needed). None needs the real reset **for a guest built on the
  same stock start-up**, because the guest's own start-up rewrites every register the host wrote (same code)
  [I, proof P-N2]. What the reset gives that software cannot is "whatever we did not list": a register written by a
  path the emulator does not show (its HLE blind spots, section 2.3) stays as the host left it.
- **Recommendation** (section 4): build it as an **option of the same stage-1 build** (a bit in the root record:
  chain with or without the reset), so the DN2 compares the two on one flash, and keep the reset as the default until
  the emulator proofs and the DN2 tests in section 5 pass. Risk: no new brick risk (the flash, bootstrap and updater
  are untouched exactly as today); the failure mode is a guest that hangs or misbehaves at start, which the root's
  `pending`/`tries` already turns into a stock boot at the next power-on.

## 1. Where the chain's time goes, and what a jump saves

| step of today's chain | saved by the jump | why |
|---|---|---|
| stage 1: the +Drive read, CRC + uncached copy, depack, image CRC (62.3 M) | no | the staging stays |
| our soft reset | yes | |
| **the bootstrap's second pass**: the host's section 3 read from the NOR (1.13 MB), its depack (57.75 M), the fixed `delay_us(300000)` at `0x80000AAE`, the panel query `0x80001C48` [R multiboot.md] | **yes, about 1.2 s** | the bootstrap never runs |
| the host's start-up to the loader (`0x400004E8` -> `0x4000053E`, about 1,350 instructions [V]), the loader placing the chunks | yes (small) | |
| `mt_init`: container range CRC (8.02 M) + image CRC (13.58 M) | **yes, 0.1 to 0.2 s** [I] | they guard the staged bytes across the reset; with no reset, stage 1's own CRCs (computed while it wrote the words to RAM through the uncached alias) already cover the bytes in RAM |
| `mt_init`: the copy over `0x40000400` (1.20 M), the patches | no | stage 1 does them |
| the guest's own start-up (26.2 M to `main`, mostly its BSS clear) and boot | no | |
| **added**: the quiesce and cache steps (section 3) | cost: a few hundred instructions, plus the wait for a UART's transmit FIFO and the eDMA to go idle (microseconds) [I] | |

The kernel's CRCs ran before stock turns the data cache on (multiboot.md "Stage 1 speed": "not measured"), so on the
DN2 they may cost more than the instruction count says; the 0.1 to 0.2 s is a lower bound [I].

## 2. The inventory: what stock 1.12 has set up by the decision point

### 2.1 How it was read

- **Emulator** [V]: stock 1.12 (`Digitone_II_OS1.12.syx`, its own MAIN OS) from its entry `0x400004E8` with the
  bootstrap's flags word, the call to the DSP uploader at `0x400cf086` skipped (stage 1's order), stopped at
  `0x400cf0f2`: **26,913,429 instructions** (main at 26,242,496). Every write and read in `0xEC000000..0xEFFFFFFF`,
  `0xFC000000..0xFFFFFFFF`, `0x8C000000..` (rapid GPIO), `0xC0000000..0xDFFFFFFF` (FlexBus) was logged with its PC and
  instruction count, every `movec`, every write to the internal SRAM, every vector raised, and at the stop the vector
  table, SR and SP. **147 MMIO registers written, 41 read.** A second run with the upload kept (stock's order) shows
  what the uploader adds (2.4).
- **Static** [D]: the start-up `0x400004E8..0x40000570`, its calls `0x40001992`, `0x40001c14`, `0x400019b0`, the
  default handler `0x40001252`, the EPORT IRQ2 handler `0x40001a10`, the uploader's head `0x400cf3f4..0x400cf4f4`,
  the polled UART8 writer `0x400dba28`.
- Register names: digikit's `docs/contracts/mcf5441x-reference-v1.json` (INTC, PIT, DTIM, UART8/9, GPIO, eSDHC,
  eDMA bases and vectors) and `early-init-v1.json` (PPMCR0/1); the rest from the MCF5441x memory map as Linux's
  `m5441xsim.h` lays it out, **recalled, not checked against the reference manual** [I] (EPORT `0xFC090000`, CCM
  MISCCR `0xEC09000E`, DSPI1 `0xFC03C000`, DSPI2 `0xEC038000`).

### 2.2 The CPU and memory

| item | host at the decision point | a fresh guest start expects | evidence |
|---|---|---|---|
| SR | `0x2004`: supervisor, **IPL 0** (interrupts on), in the prio-1 boot task (SP `0x42441940`, its stack `0x4243d954..`) | `0x2700` (the bootstrap's, and the emulator's start) | [V] |
| SP and the flags word | a task stack | the start-up sets SP = `0x48000000` itself (`0x400004F2`) and reads the flags word at 4(sp) at its first instruction (stores it at `0x40287a60`) | [D] |
| VBR | `0x40000000` (the only VBR write, `0x400019b0`) | the guest's start-up sets it itself, after filling the table | [V] [D] |
| the vector table `0x40000000..0x400003FF` (RAM, just below the image, not overwritten by the copy) | the host's handlers: 66 `0x40001a10` (IRQ2), 67 `0x4012bc48`, 97 `0x401348fc`, 154..157 `0x40001f1a/1e7c/21a0/2102` (eDMA 34..37), 180/181 `0x40001d00/1f86` (UART8/9), 182 `0x400cec1c`, 192 `0x4012bd64`, 205 `0x40000410` (PIT0, the RTOS tick), 207 `0x40002a18` (PIT2), 221/222 `0x400019bc/19e6` (software IRQs), 223 `0x4012bc7e` (eSDHC); the rest `0x40001252` | the guest's start-up writes all 256 entries with `0x40001252` (`0x40001992`, its second call) and then its own handlers. Before that, an interrupt taken goes through the **host's** addresses into the **guest's** code | [V] [D] |
| CACR | `0xa50ce100`: data cache on, ACR0 region copyback; written once at `0x4000055a` with the "invalidate" bits | the bootstrap's `0x0008C000` (data cache off) [R U1]; the guest's own `0x4000055a` write invalidates the data cache **without pushing** it, 26 M instructions after its entry | [V] [R digikit finding 01] |
| ACR0..ACR3 | ACR0 `0x4007e020` (`0x40000000..0x47FFFFFF` copyback); no ACR1-3 write | ACR0 = ACR1 = 0 (the bootstrap clears them) [R U1] | [V] |
| MMU, RAMBAR, RGPIOBAR | no `movec` to them before the decision point (RGPIOBAR `0x8c000035` is written by the uploader, after it) | the bootstrap's (unchanged by the host) | [V] |
| EMAC (MACSR, ACCx) | not seen (not a `movec`; not traced) | reset values if the guest's code reads them before setting them | [O] (digikit notes stock uses EMAC instructions) |
| internal SRAM `0x80000000..0x8000FFFF` | all 64 KiB written by the data init (`0x4000045c`: copies `0x402fd000..` and `0x40305000..`, clears the rest) | the guest rewrites all of it at the same point | [V] [D] |
| DDR | the host's RAM | as the reset path today: P1 and P3 already showed a guest boots equal over a stock host's RAM | [R Stage 2/2b] |

### 2.3 The peripherals the host started

| block | written by the host before the decision point [V] | live? | the guest's start-up [V same code / D] |
|---|---|---|---|
| **PPM** module clocks (PPMCR0/1 `0xFC04002D/2F`) | clocks on for modules 17-20, 32, 36, 37, then UART8/9's | no (configuration) | sets the same; setting a clock that is on is harmless [I] |
| **CCM MISCCR** `0xEC09000E` | bit 11 cleared at `0x4000052a` | no | the same `bclr` |
| **SCM** `0xFC040024` (not identified) | `0x3FF` at `0x400cefc4` | ? | the same write [O: what it is] |
| **INTC0** `0xFC048000` | ICR2 = 7, ICR3 = 3, ICR33 = 2; CIMR unmasks sources **2 (EPORT IRQ2, level 7)**, 3 (IRQ3), 33 (DTIM1) | **yes** | unmasks with CIMR only: it expects every source masked as at reset |
| **INTC1** `0xFC04C000` | ICR26/27 = 3, ICR28/29 = 4, ICR52 = 3, ICR53 = 4, ICR54 = 2; unmasks 26-29 (eDMA 34-37), 54 (vector 182, `0x400cec1c`, beside the DSPI1 code: DSPI1 [I]) | **yes** | the same |
| **INTC2** `0xFC050000` | ICR0 = 3, ICR13 = 1 (PIT0), ICR15 = 3 (PIT2), ICR29 = 6, ICR30 = 5 (software-forced, callbacks `0x4058e570/574`), ICR31 = 3 (eSDHC); unmasks 0, 13, 15, 29, 30, 31; INTFRCL cleared by the context switch (`0x4000043e`) | **yes** | the same |
| **EPORT** `0xFC090000` | EPPAR `0x70` (IRQ2/IRQ3 edges), **EPIER `0x04`: IRQ2 on**; handler `0x40001a10` reads GPIO `0xec09401a` bit 2 and clears EPFR (`0xfc090006`) | **yes, level 7: not held off by SR `0x2700`** | `0x40001c14` ORs the same bits in, 1,300 instructions after its entry, before VBR and the data init |
| **eDMA** `0xFC044000` | CR `0x6`; TCDs 34 (UART8 receive `0xec07000c` -> `0x4E6CA000`), 35 (UART8 transmit, `0x4E6CB000`), 36 (UART9 receive -> `0x4E6C0000`), 37 (UART9 transmit, set, not enabled), 59 (eSDHC data port -> `0x4E6F9100`); SERQ 34, 35, 36, 59 | **yes: 34 and 36 write RAM (`0x466CA000..`, `0x466C0000..`, the uncached alias) on every received byte** | writes each TCD in full, then SERQ; CR by OR |
| **UART8** `0xEC070000` (the panel link [R U13]) | UCR reset rx, tx, mode pointer, then enable; UMR, UCSR `0xDD`, UIMR 3, UBG2 `0x1A` | **yes** (receiving, through eDMA 34) | the same; **but first** `0x400dba28` writes four bytes (`60 02 70 00`) to UTB by polling, at 26,910,659, before its UART8 set-up at 26,911,068: it relies on the UART8 the **bootstrap** left (the bootstrap's panel query) |
| **UART9** `0xEC074000` (what it talks to: not read) | the same shape, UBG2 `0x84` | **yes** (eDMA 36) | the same |
| **PIT0** `0xFC080000` (the RTOS tick, vector 205) | PMR `0xa121`, PCSR `0x53f` | **yes** | writes PMR, then PCSR |
| **PIT2** `0xFC088000` (vector 207) | PMR `0x4323`, PCSR `0x63f` | **yes** | the same |
| **DTIM1** `0xFC074000` (vector 97, in the NOR driver's area) | DTRR 1,000, DTMR `0x841b` | **yes** | the same |
| **DTIM2** `0xFC078000` | DTMR `0x7` (`0x400cedf4`) | yes [I] | the same |
| DTIM0, PIT1 | not written by MAIN OS: the bootstrap's (stage 1 reads DTCN0 as a free-running 132 MHz counter) | yes (counting) | the same as a direct boot |
| **DSPI1** `0xFC03C000` (a device the boot routine talks to just before the decision point: what it is, not read) | MCR, CTAR0/2/3, RSER `0x13030000`, five PUSHR frames | idle after the frames [I]; its interrupt unmasked | MCR (with FIFO clears), CTARs, RSER, the same frames |
| **eSDHC** `0xFC0CC000` + the eMMC card | **SYSCTL with RSTA** (software reset of the controller) at `0x4012bf6c`, then CMD0, CMD1, CMD2, CMD3, CMD10, CMD9, CMD7, CMD6 x2, CMD19/CMD14 (bus test), CMD16, CMD6, CMD8 (XFERTYP in order); PROCTL `0x22`; IRQSIGEN `0x310003` | idle between transfers (the driver waits for each) [I]; its interrupt unmasked | the same, **starting with RSTA and CMD0**: the controller and the card are put back by stock's own code |
| **GPIO** `0xEC094000` (PODR/PDDR/PPDSDR/PCLRR) and the pin-assignment/drive registers `0xEC09404A..0xEC094070` | 31 registers, most by read-modify-write; a pin toggled 10 times by the eMMC set-up (`0x4012be12/32`, the SdGate continuity check in digikit's notes) | outputs held at the host's levels | the same writes, the same final values [I]; the start of each sequence sees the host's pins, not reset's |
| not touched before the decision point | SDRAM controller, PLL, FlexBus chip selects, USB, SSI (audio), I2C, rapid GPIO, DSPI2 (the SHARC's), the watchdog registers | — | the bootstrap's, as in a direct boot |

**The emulator's blind spots** (so the list may be short [I]): the SPI NOR reads are played by Python (DSPI0's writes
are not seen); the eDMA and UART models are partial; the emulator raised only vector 32 (the context switch trap) in
the whole run: **no peripheral interrupt is modelled before the decision point**, so the run cannot show a pending
interrupt. A register written through a pointer the run did not take is not in the list.

### 2.4 What the DSP upload adds (not run in stage 1 before the decision; for the record)

With the upload kept, the uploader (`0x400cf4b0`, 26.9 M -> 64.8 M) adds [V]: `0x400cf3f4(1)` clears GPIO bit 7 at
`0xec094029` and makes it an output (`0xec094011`) before the stream, and `0x400cf3f4(0)` sets it (`0xec09401d`) at
the end: **it drives what looks like the SHARC's reset line itself** [I: the pattern, not a schematic]; DSPI2
(`0xEC038000`) carries the 836,957-frame boot stream; EPORT IRQ1 and IRQ4 (ICR 5), RGPIOBAR, rapid GPIO
`0x8C000000..06`. Stage 1 runs none of it before the decision point, so at a chain's jump the SHARC is exactly as the
bootstrap pass left it; the guest's own uploader resets it as on a direct boot. (Also an answer to U6 for both
paths: the uploader resets the SHARC by a GPIO line itself, it does not rely on the ColdFire's reset [I].)

### 2.5 External chips (the same in both paths)

The SHARC, the eMMC card, the panel controller, the codec and the Outbox are **not reset by SOFTRST either** [R 1.4]:
today's chain already hands the guest these chips as the host left them, and stock's start-up re-initialises them
(CMD0 to the card, the uploader's reset line, the panel set-up). The jump changes nothing for them **except two
things the bootstrap pass did**: (1) its panel query (`0x80001C48`) and its UART8 set-up, which stock's polled
`60 02 70 00` relies on (2.3, UART8); (2) the boot logo the bootstrap shows (the screen is not redrawn: the "boot
screen twice" of multiboot.md 1.4 goes away) [I].

## 3. Putting each item back from software

The order matters: the level-7 source first, then everything that can raise an interrupt or move data, then the
caches, then the copy.

| # | item | how, from software | real reset needed? | risk only the DN2 can show |
|---|---|---|---|---|
| 1 | SR | `move.w #0x2700,sr` (as `reset_with` does today) | no | — |
| 2 | **EPORT IRQ2 (level 7)** | EPIER = 0, EPFR = all ones (clear the latched edges), EPPAR = 0; then INTC0 source 2 masked | no | an edge between the first two writes: the handler runs once through the host's table (still the host's code then: harmless) [I] |
| 3 | INTC0/1/2 | IMRH = IMRL = all ones (reset value), INTFRCH/L = 0, the ICRs written by the host back to 0 | no | a level-sensitive request still asserted by a source not in the list (2.3's blind spots): held off by the mask until the guest unmasks it, then taken through the guest's table |
| 4 | eDMA | CERQ "all" (stop the requests), wait until no channel's CSR shows ACTIVE (bounded wait; give up = no jump, stock goes on), CINT all, CERR all, clear DONE in the five TCDs | no | a UART byte arriving mid-stop; the wait's bound |
| 5 | UART8, UART9 | wait for the transmit side to empty (USR TxEMP, bounded), UIMR = 0, UCR reset rx, reset tx, reset error, reset mode pointer (stock's own commands) — **but leave UMR/UCSR/UBG as they are** (2.3: stock writes `60 02 70 00` through UART8 before configuring it) | no | whether the bootstrap's UART8 settings equal the host's (UBG2 `0x1A`): **to read in the 1.12 bootstrap** [O]; if they differ, put the bootstrap's back; the panel's own protocol state (a frame cut by the stop) |
| 6 | PIT0, PIT2 | PCSR = 0 (EN, PIE off), then PIF cleared | no | — |
| 7 | DTIM1, DTIM2 | DTMR = 0 (stops and resets the counter), DTER flags cleared | no | — |
| 8 | DSPI1 | MCR HALT + clear FIFOs, RSER = 0, SR flags cleared | no | the device on DSPI1 mid-frame (none expected: the frames end before the decision point) |
| 9 | eSDHC | IRQSIGEN = IRQSTATEN = 0, IRQSTAT cleared; leave the rest (stock starts with RSTA and CMD0) | no | the card after CMD0 with the bus in 4-bit high speed: **the same as today's chain** (SOFTRST does not reset the card) |
| 10 | GPIO, pin assignment, PPM, MISCCR, SCM `0xFC040024` | leave as they are: the guest's start-up writes the same values [I] | no | a pin whose host level differs from reset's for the time between the jump and the guest's write: a chip select or a reset line held, not floating. The list of such pins needs the schematic [O] |
| 11 | vector table, VBR | leave: the guest refills all 256 entries and sets VBR itself; with 2-3 done nothing is taken before | no | — |
| 12 | **caches** | at the very end, in a routine that uses no memory: `movec` CACR = the bootstrap's `0x0008C000` with the "invalidate data, branch and instruction caches" bits, ACR0 = ACR1 = 0. The dirty lines are **dropped, not pushed**: everything the guest needs (the window, the mark's stamps) is already in RAM, written through the uncached alias by stage 1 [R "Stage 1 speed"]; dropping them is what the guest's own `0x4000055a` write does anyway. Then the copy over `0x40000400` runs with the data cache off, as `mt_init` copies today, and the I-cache holds no host code | no (no CPUSHL, so the cache geometry, not documented in the repo, is not needed) | the exact CACR bit layout (from the MCF5441x manual, not in the repo; digikit's note: `0xa50ce100` = "enabled and invalidated in the same write") [O]; a dirty line written back before the invalidate (none: nothing between the stops and the invalidate writes cached memory, the routine keeps to registers) |
| 13 | the copy, the patches, `mt_state` | kernel.c's `copy`, `patch`, the `mt_state` ranges for `mt_read` — **written after step 12** (or through the uncached alias): written before, they would be dropped with the dirty lines | no | — |
| 14 | the jump | kernel.c's `go()`: every register but SP cleared, a return address and the flags word on the stack (the host's word at `0x40287a60`, maintenance bit cleared, as `mt_init` hands it today); SP anywhere valid (the guest sets `0x48000000` at once) | no | what the 1.12 bootstrap leaves in registers (U1: not read; `go()` hands zeros today, proven equal in P3) |
| 15 | EMAC | MACSR = 0, ACC0-3 = 0 (`move.l` to them) | no | whether stock reads them before setting them [O] |

Not listed because unchanged: DDR, PLL, FlexBus, RAMBAR, the watchdog (if the bootstrap starts one, a direct boot
inherits it the same way [I]), DTIM0 and PIT1 (the bootstrap's timers).

**What only a reset gives**: every on-chip register back to its reset value, including the ones this inventory does
not see. With the jump, the guarantee is "every register the host wrote is rewritten by the guest before use", which
holds by construction only for a guest whose start-up is stock 1.12's (stock 1.12, a Wishes or upstream build on
1.12). For **stock 1.11** the start-up has the same shape [I, not read]; P-N2 checks it. For a **Wishes host**
(stage 3: Wishes flashed, stock a guest) the host starts more (its own timers, meters, profilers): the inventory must
be re-run on the build that is flashed, and the quiesce list must cover it (P-N1 makes that automatic).

## 4. Recommendation

1. **Build the jump as a second route in the same stage-1 build**, chosen by one bit of the root record ("chain
   without the reset"; default: off). One flash gives the DN2 both routes, so the stopwatch and the failure tests are
   paired on the same build, and turning the jump off needs no flash (the receiver writes the root). The reset route
   stays as it is, `mt_init` included.
2. Stage 1's new tail, after the root write and the stamps (both through the uncached alias, as today): the quiesce
   (section 3, steps 1 to 11, each register from the inventory, each write checked against a table generated from
   the inventory run), the cache step (12), copy and patch (13, kernel.c's code reused), the jump (14). Any bounded wait
   that runs out (eDMA, UART) -> no jump, our soft reset as today (the reset route is the fallback).
3. **Expected saving: about 1.3 s of the 2.9 s** (the bootstrap pass about 1.2 s, the kernel's CRCs 0.1 to 0.2 s)
   [I]; the chain would cost about +1.6 s over a direct boot.
4. **Risk**: no new risk to the flash (no new NOR path; the bootstrap, updater and MAIN OS sections untouched; R1 and
   the update refusal as today). The new risk is a guest that starts on a peripheral left in a state its start-up does
   not expect: a hang, a dead panel or key, wrong audio, a +Drive error. A hang at start leaves `pending` set, and the
   next power-on boots stock after `MT1_TRIES_MAX` (as today). **A +Drive write by the guest on a misbehaving eSDHC is
   the worst plausible case** [I]: stock's start-up resets the controller (RSTA) and the card (CMD0) before any
   transfer, which is what keeps it unlikely; P-N2 and D4 check it.
5. **Not recommended**: a jump without the quiesce (relying on the guest's start-up alone): the level-7 IRQ2, the
   running eDMA rings and the data cache each break it on their own [I from 2.2/2.3].

## 5. Proof plan

Emulator first (the bench container on the Mac; the farm is not used), then the DN2.

| proof | what | passes when |
|---|---|---|
| **P-N1** inventory as a check | the run of 2.1 as a script in the tree: every MMIO register the host writes before the decision point, against the quiesce table | every written register is in the table as "restored" or "left: the guest rewrites it" (a new host build that writes a new register fails it); run for the stage-1 build and for any Wishes host |
| **P-N2** equality, as P1/P3 | on the **same** emulated machine (the peripheral models keep the host's state, unlike P1's fresh machine): stage 1 runs to the jump, the guest runs 150 M; compared with the guest's direct boot: block order, every MMIO write, SHARC bytes, flash reads, RAM at the end (a differing byte must be the host's or a patch byte); guests stock 1.12, stock 1.11 (`2af43e65…`, not the bench's misnamed copy), Wishes v0.71.1 | equal, as P3's table |
| **P-N3** write-before-read | in the guest's run, for every register in P-N1: is its first access a read (a read-modify-write that starts from the host's value)? List them; each must end at the same value as in the direct boot | every such register ends equal; the list goes in this document |
| **P-N4** interrupts | the emulator does not raise peripheral interrupts by itself (2.3), so inject them: at the quiesce, during the copy, at the guest's entry, during its start-up, assert each host-unmasked source (and an IRQ2 edge) | none is taken before the guest unmasks it; IRQ2 never taken through the host's table |
| **P-N5** DMA | with a panel byte injected into UART8/UART9 during and after the quiesce | no RAM write by eDMA 34/36 after CERQ; the guest's ring starts clean |
| **P-N6** the routine itself | the cache/copy/jump routine in unicorn: it touches no memory between the invalidate and the copy; `check_coldfire.py` passes | as stated |
| P4, P8 again | the hostile cases and the update refusal on the new route | as today |

**DN2 tests** (the User runs them; Claude only builds and gates, the User flashes):

| test | what | passes when |
|---|---|---|
| D1 stopwatch | the camera method of multiboot.md U5: the reset route and the jump on the same build, stock 1.12 and Wishes as guests, 5 boots each | the jump is about 1.3 s faster; no boot slower |
| D2 soak | 30 chained boots in a row through the jump (power-on and the list's pick) | every one reaches the main screen and reports healthy (Wishes) |
| D3 the guest works | after a jump: every key and encoder, LEDs, audio from every machine type (the SHARC), MIDI in/out, USB (Overbridge / Transfer), the display | as after a direct boot |
| D4 the +Drive | after a jump: save and load a project, a sample read; then a direct boot reads them | no error; the data identical |
| D5 the panel at the edge | PLAY and STOP held through the chain; keys pressed during the jump | no stuck or lost key after the guest is up |
| D6 fallback | a guest that hangs at start (a test guest): power off and on | stock boots after `MT1_TRIES_MAX`, as today |

## 6. Open questions for the User (multiple-choice candidates)

1. **Is about 1.3 s worth a second chain route?** (a) Yes: build it as an option of the stage-1 build, the reset
   stays the default until D1-D6 pass (recommended); (b) only if the DN2 shows the reset route above a given time
   (the User names it); (c) no: keep the reset route, 2.9 s is acceptable.
2. **Which guests may use the jump?** (a) Only guests on a stock 1.12 start-up (stock 1.12, Wishes and upstream on
   1.12) (recommended: the guarantee of section 3 holds by construction); (b) also stock 1.11 once P-N2 passes for it;
   (c) every guest.
3. **When the quiesce cannot finish (a bounded wait runs out):** (a) fall back to the reset route silently, counted in
   the stamps (recommended); (b) fall back and show it at the guest's UI; (c) stop and boot stock.
4. **The jump's default once proven:** (a) on for every chain, the reset route kept for one release as a fallback
   bit (recommended); (b) on, the reset route removed; (c) off, the User turns it on.
5. **Stage 3 (Wishes as host):** (a) the jump only after P-N1 covers the Wishes host's extra timers and meters
   (recommended); (b) the reset route only for a Wishes host.

## 7. Not done here, and the next reads

- ~~The 1.12 bootstrap's UART8 set-up against the host's~~ read: section 8.2.
- What DSPI1, UART9, INTC2 source 0, IRQ3 and `0xFC040024` are.
- The CACR bit layout and EMAC from the MCF5441x reference manual (`out/refs/` in digikit, if it holds it).
- Whether stock 1.11's start-up matches 1.12's: moot for now (8.1: only a start-up equal to 1.12's takes the jump;
  stage 1 stages only base 1.12 slots anyway).
- The inventory script of 2.1 was a temporary file (removed); P-N1 is its tracked form.

## 8. Built (2026-11-25, the User's decisions)

### 8.1 What the User decided, and what was built

- **A second route in the same stage-1 build**, beside the reset route. One bit of the root record picks it
  (`MT1_ROOT_NOBS`, bit 0 of the root's word that was `spare`; every writer keeps it as it read it); **default: the
  reset route**. `mt_cli.py route nobs|reset` sets it through Wishes' or stage 1's receiver (`guestrx.c` request 9
  ROUTE, protocol 3; it was 8 on the nobs branch alone, before the merge with BEGIN2; INFO's 12th word reads it back).
- **Which guests, by detection** (the User: "can we detect it?"): the kernel compares the staged guest's start-up with
  stock 1.12's, **byte for byte**, before it takes the jump: data_init and bss_clear (`0x4000045c..0x400004e8`), the
  entry through the return after main's call (`0x400004e8..0x40000572`), the vector table fill, VBR and the two
  software-interrupt handlers after it (`0x40001992..0x40001a10`), the EPORT/GPIO/software-interrupt set-up
  (`0x40001c14..0x40001cd4`): 596 bytes, in `csrc/multitone/nobs_ref.h`, generated from stock 1.12 by
  `scripts/gen_multitone_nobs_ref.py` (the stage-1 gate's `nobs-ref` step checks it). **The only difference allowed:
  the 8 bytes at `0x4000053e`**, stock's two calls or the platform loader's call (`platform_code.json` `hook`). Wishes
  v0.71.1 (`697cbd0b`, also `mts2`) differs from stock there and nowhere else [V]. Anything else, stock 1.11 included,
  takes the reset route.
- **Any wait that runs out falls back to the reset route** (the eDMA going idle, UART8's transmitter emptying:
  200,000 polls each, [I] about 1.5 ms).
- **Where it is recorded** (readable with PEEK): the kernel's `mt_state.route` (1 reset, 2 nobs) and
  `mt_state.route_why` (0 taken, 1 off, 2 base, 3 start-up, 4 check, 5 eDMA, 6 UART: `mt.h` `MT_NOBS_*`); stage 1's
  stamps (`mt1_state`, kept at `MT_MARK + 0x80`) carry the same two words and `t_nobs`; on the reset route the reason
  also rides in the mark's `spare[0]`, which `mt_init` copies into `mt_state.route_why`. The stamps, merged with the
  slot formats (Test B, 2026-11-26), 14 words from `MT_MARK + 0x80`: why, keys, pick, tries, t_start, t_read,
  t_depack, t_reset, img_len, cont_len, fmt (+0x28), route (+0x2C), route_why (+0x30), t_nobs (+0x34), then 'MTS1'
  (+0x38).
- **The boot message's last bytes** (msg.c, merged in Test B): stage 1 drains them (`mt1_show_drain`) once, after the
  root write and before `mt_nobs`, so both routes start with the panel's frame complete (the quiesce resets UART8 and
  stops the eDMA; it only waits for the transmitter to empty).
- **The data cache in the kernel's half** (Stage 1 speed, round 2, merged in Test B): `mt_init` turns it on (write-
  through) only on the reset route; the route without the reset reaches `boot` with it off (nobs.c's cache step), and
  `boot`'s `cache_off` before the jump then only invalidates the instruction and branch caches again.

Code: `csrc/multitone/nobs.c` (`mt_nobs`: the checks, the quiesce of section 3, the cache step on an uncached stack),
two small exports from `kernel.c` (`mt_check_staged`: the mark's checks without the two CRCs; `mt_boot_staged`: the
same copy, patch and jump as `mt_init`, which now shares it), one call in `stage1.c` (after the root write, before our
soft reset; `mt1_keep` writes the stamps). Chunk: 9,708 -> 14,180 B (code + the 596 B reference + a 1 KiB stack and
the mark's copy).

### 8.2 The UART8 catch, settled [D]

The 1.12 bootstrap (section 2 unpacked, load base `0x800003fc`) sets UART8 up at `0x80000926..0x80000958` and UART9
at `0x8000098e..0x800009c0`; stock MAIN OS (the host) at `0x40002482..` (UART8) and `0x40002898..` (UART9):

| register | bootstrap | the host at the decision point |
|---|---|---|
| UMR1, UMR2 | `0x13`, `0x07` | `0x13`, `0x07` |
| UCSR | `0xDD` | `0xDD` |
| UBG2 (UBG1 never written by either) | UART8 `0x1A`, UART9 `0x84` | `0x1A` (132,000,000 / (32 x baud), computed), `0x84` |
| UIMR | UART8 `0x02`, UART9 `0x00` | `0x03`, `0x03` |
| UCR | reset rx, tx, error, mode pointer; rx on, tx on | the same (without the error reset) |

So the line settings stock's four polled bytes go out with are **equal** on both routes. The quiesce still resets
both UARTs (to stop their receive DMA cleanly) and then **puts the bootstrap's set-up back exactly**, UIMR included,
so the guest's first UART8 bytes find what a direct boot finds. The bootstrap also masks every source of INTC1 itself
(`0x80000d7e`, SIMR `0x40`, the same idiom the quiesce uses), so "every source masked" is the state a direct boot
starts in [D].

### 8.3 The emulator proofs (`scripts/emu_multitone_nobs.py`, the bench container on the Mac)

One machine, no reset anywhere: stage 1 from its entry with a card holding the root (bit set) and slot 1, the guest
run 150 M instructions after the jump, then compared with its own direct boot. Two harness models were added for this
(both boots get them): the emulator has no DSPI1, so its SR is modelled as write-1-to-clear with EOQF/TCF set by a
frame pushed with EOQ (stock polls EOQF at `0x400cecb0`; without it the first try left the quiesce's clear word in the
register and the guest read it back); the P-N6 tracker counts a write as cached only after the host's own CACR write
(`0x4000055a`), since the loader places the chunk before the cache is on.

| proof | stock 1.12 guest | Wishes v0.71.1 guest (`697cbd0b`) |
|---|---|---|
| P-N1 every register the host and stage 1 wrote (147) put back or rewritten by the guest | PASS | PASS |
| P-N2 block order and instruction count at main, the decision point, 150 M; SHARC bytes; flash requests | PASS (equal) | PASS (equal) |
| P-N2 every register's last value at the decision point and at the end | PASS | PASS |
| P-N2 RAM at the end: a differing byte is the host's left untouched or a patch byte (or in mt_read's frame) | PASS: 0 divergent, 28 host bytes left | first run: 3 bytes at `0x424418b0/b1/de` in the guest's boot-task stack, the class Stage 2b found ("3 in mt_read's stack frame"); the check allows mt_read's frame (up to 256 B below the SP of each call of the read routine): PASS, 3 bytes there, 0 elsewhere, 14 host bytes left |
| P-N3 the 25 registers the guest reads before writing (GPIO and pin assignment, EPORT, MISCCR, eDMA CR, eSDHC, UART8 USR, DSPI1 SR, INTC2 INTFRCL) end as in the direct boot | PASS | PASS |
| P-N4 the quiesce's 15 writes made, in order, EPORT IRQ2 first; no peripheral vector raised meanwhile | PASS | PASS |
| P-N5 CERQ all before the jump; every channel the guest enables has its TCD written first | PASS | PASS |
| P-N6 no byte whose last write went through the data cache read after the cache step (5,684 such bytes; control: stage 1's own state is among them) | PASS | PASS |
| the kernel's state "booted", route nobs (mt_state and the stamps); flags `0x80008404`; no NOR program/erase; no read of the host's container | PASS | PASS |
| fallback cases (stock guest): `off` (bit clear), `startup` (one start-up byte changed in the window), `uart` (TxEMP never set), `edma` (channel 34 stays ACTIVE): our soft reset reached, the stamps and the mark say why | PASS, all four | |
| P4 again (`emu_multitone_p3.py --runs hostile`, kernel.c changed): 27 hostile marks/images/sites + the control | PASS, all 28 | |

The emulator's limits (2.3) stand: no peripheral interrupt model (P-N4 is a check of the writes, not of a pending
interrupt), partial eDMA/UART models, no cache model (P-N6 tracks which writes went through the cache; whether the
DN2's DCINVA drops them as the manual says is for the DN2).

### 8.4 The measured saving (instructions, emulator)

| part | reset route | the jump |
|---|---|---|
| stage 1, decision point -> its last step (unchanged) | 62.30 M | 62.30 M |
| the quiesce, the cache step, copy and patch (`mt_nobs` entry -> the guest's first instruction) | — | **1.21 M** (stock guest; 1.41 M for Wishes, a longer image) |
| our soft reset, the bootstrap's second pass: flash read of the host's section 3 (1.13 MB, 1.7 to 4 MB/s), its depack (57.75 M), the 300 ms wait, the panel query | not emulated; about 1.2 s on the DN2 (the brief) | **0** |
| the host's start-up to the loader, the loader, `mt_init` (its two CRCs, the copy) | **23.19 M** (the gate's `s1:chain`, run 2's `pre`; this count also holds mt_read's instructions during the guest, not split out) | **0** |
| **decision point -> the guest's first instruction, emulated parts** | **85.49 M** + the bootstrap pass | **63.51 M** (Wishes: 73.07 M) |

Saved per chain: **about 22.0 M emulated instructions** (85.49 - 63.51, an upper bound by mt_read's small share) [V],
**and the whole bootstrap pass** (57.75 M of depack, the 1.13 MB flash read, the fixed 300 ms wait, the panel query;
about 1.2 s on the DN2 by the brief's measurement). At the stage-1 rates (106 to 224 M instructions/s) the 22 M are
0.1 to 0.2 s, so the chain should cost about 1.3 s less, about +1.6 s over a direct boot instead of +2.9 s [I: not
measured on the DN2; D1 measures it].

### 8.5 The stage-1 gate

`gate_stage1.py` gained `nobs-ref` and `nobs:jump`, `nobs:off`, `nobs:startup`, `nobs:uart`, `nobs:edma` (stock 1.12
as the guest) and, with `--guest`, `nobs:wishes`. The full gate on this build, 2026-11-25 (the Mac's bench
container, Wishes v0.71.1 `697cbd0b` as `--guest`): **all 32 steps pass, CLEARED TO FLASH**, sha256 `288349ba…`
(preflight, code-fresh, rebuild, coldfire, rammap, boot, the 11 `s1:` cases, the 5 `list:` cases, `nobs-ref`, the 5
`nobs:` cases, `s1:wishes`, `nobs:wishes`, `guest-p8:rpc`, `guest-p8:fuzz`). The first run stopped at `coldfire`:
the 596 reference bytes, stock's own code, sat in the scanned code-and-constants span and decoded there as two
scale-8 forms; they moved to the chunk's `.data` (data, never executed). The route bit's default is the reset route,
so this build boots exactly as the stage-1 build before it until the User sets `route nobs`.

### 8.6 What stays for the DN2 (D1 to D6, section 5)

Only the DN2 can show: that DCINVA drops the dirty lines without harm and the copy runs right with the data cache off
(no cache model here); a pending interrupt or a DMA request at the moment of the quiesce; the panel's own protocol
state across the UART reset (a frame cut); the eMMC card after CMD0 without the reset (as today's chain: SOFTRST does
not reset it either); the device on DSPI1 (not identified) with its chip selects held inactive; EMAC state (not
traced). The tests, the User flashes the stage-1 build and sets the route with `mt_cli.py route nobs`:

- D1 stopwatch: the reset route and the jump on the same build (`route reset` / `route nobs`), stock 1.12 and Wishes
  as guests, 5 boots each; expected about 1.3 s less with the jump;
- D2 soak: 30 chained boots through the jump; each reaches the main screen, a Wishes guest reports healthy;
- D3 the guest works after a jump: keys and encoders, LEDs, audio (the SHARC), MIDI, USB, the display;
- D4 the +Drive after a jump: a project saved and loaded, a sample read; a direct boot reads them back;
- D5 the panel at the edge: PLAY and STOP held through the chain, keys pressed during the jump;
- D6 fallback: a guest that hangs at start, power off and on: stock after two tries. And PEEK of `mt_state.route` /
  `route_why` after each boot says which route it took.
