# MULTITONE: multi-boot and the shared data rule, a design study (not built)

**Multitone** is the name of the protocol (the User, 2026-11-22): the shared kernel that boots a firmware kept on
the +Drive, and the shared rule for each firmware's data.

2026-11-22. The User asked for a MULTI-BOOT that other Digitone II firmwares can plug into, as a shared kernel that
can be taken out of Wishes and used elsewhere, plus a shared rule for each firmware's extra data on the +Drive: a
firmware id, where each firmware stores its data, and how a project made with another firmware is recognised and
shown to the user.

This is a design study. Nothing here is built, no build was made, nothing ran on the farm or on the DN2. Every
address is stock Digitone II OS 1.12 unless a row says otherwise. Grades as in `docs/research/storage/drive-storage-research.md`:
**[V]** measured (emulator, script or unit), **[D]** read from the code or docs, **[S]** proposed or guessed.

It builds on:

- SAFE MODE: `docs/design/system/safe-mode.md`, `csrc/safemode/` (the kernel chunk, the unpatch table, the RAM mark, the boot
  record, the soft reset);
- the dual-boot work (branch `claude/dualboot`): `docs/design/system/safe-mode-stock-dsp.md` "Stage 1 design", `csrc/safemode/stock7*.c`
  (stock's section 7 on the +Drive, sent over SysEx `7D 02`, header written last);
- `docs/research/coldfire/memory-map.md` (the +Drive map; the rule "our +Drive data lives where upstream names nothing"; the RAM above BSS);
- `csrc/include/dmove.h`, `csrc/sampler/dmove.c` (the one-time moves);
- `docs/design/system/wishes-record.md`, `csrc/wishes/` (the link + record, TLV with `WT_MUST`);
- `docs/research/os-file/bootstrap.md`, `docs/research/os-file/firmware-sections.md`, `docs/research/os-file/usb-upgrade-limit.md`, `docs/plans/ideas-backlog.md` 1b/1c (the
  boot chain and the container);
- `docs/research/storage/drive-storage-research.md` (the stock slot store), `csrc/sampler/lib.c`, `csrc/sampler/erase.c`.

---

## 0. The short answer

1. **A "firmware" on the unit is three things:** its MAIN OS image (section 3, with the dnfw area appended), its DSP
   program (section 7), and its data ranges (RAM above BSS and +Drive sectors). Sections 2 and 4 (bootstrap, updater)
   and section 8 (Outbox) are the unit's, not a firmware's: multi-boot never writes or replaces them.
2. **The flashed firmware is the host.** It carries the kernel. Other firmwares (guests) are stored on the +Drive in
   a small directory (entries with id, version, CRCs, header written last). Nothing is ever written to the SPI NOR
   flash, the bootstrap or the updater.
3. **Booting a guest is a staged handover through a reset** [S]: the host, at its eMMC-ready point (before its own DSP
   upload, the +Drive driver up), reads the guest from the +Drive into a reserved RAM window, writes a RAM mark, and
   does the soft reset SAFE MODE already uses. After the reset the bootstrap loads the host again; the kernel's init
   (the first CODE chunk, before `main`, caches off) sees the mark, checks the staged image, copies it over
   `0x40000400` and jumps to the guest's entry. The guest starts on peripherals the reset made fresh. Its reads of
   "its" container (section 7 for the DSP, section 8) are redirected to the staged copy.
4. **Failure falls back to the host**, and the host's own failure falls back to SAFE MODE as today. A guest that
   never reports healthy is not booted again by default.
5. **The data rule:** a public registry gives each firmware a number and a 4-letter id, its machine-type block, its
   +Drive ranges and its RAM ranges. Data is owned by a **format**, not only by a firmware, so two firmwares that
   carry the same feature share its place (the rule Wishes already follows for upstream's features).
6. **Per-item records become one shared envelope**: the 14-byte link in the stored sound, kit, pattern, song and
   project settings points to one record whose top-level fields are one per firmware number. A firmware edits its own
   section and keeps every other section byte for byte (Wishes' `tlv.c` already keeps unknown tags). The kernel's own
   section says which firmware made the project and which last saved it.
7. **On open**, a project with sections or machine types of a firmware this one does not run gets a question
   (stock's own ConfirmWindow, as SAFE MODE's): open read-only (recommended) or open and accept that saving drops
   what this firmware cannot keep.
8. **The kernel is a C library + a dnfw build step**, version-independent C with a per-stock-version site table
   (1.11 and 1.12 to start). Its pre-main part stays small (about 2 to 3 KB more than SAFE MODE's 1,792 B of code [S]);
   the normal-boot part (directory, staging, menu, receiver, envelope) about 6 to 10 KB [S]. Licence: a question for
   the User (section 3.5).

What is proven today: nothing of the handover. SAFE MODE's parts it reuses are proven in the emulator (the mark, the
soft reset, the unpatch table, the update RPC in SAFE MODE) [V]. Section 1.6 lists what is known, what is not, and
the emulator proof for each.

---

## 1. Multi-boot

### 1.1 What a firmware is on the unit

| part | where it lives today | whose | multi-boot |
|---|---|---|---|
| bootstrap (section 2) | SPI NOR, from the flashed `.syx`; runs at `0x800003fc` [D] | the unit (Elektron's) | never touched |
| updater (section 4) | SPI NOR, runs from SRAM at `0x80000400` [D] | the unit | never touched |
| Outbox firmware (section 8) | SPI NOR; read at boot by `0x400f2934` (`find_section_by_id(8)`) [D] | the unit | the guest reads the host's copy, or its own staged copy (1.4) |
| meta (section 5) | SPI NOR, a build stamp | the firmware | stored with the guest |
| **MAIN OS (section 3) + the dnfw area** | SPI NOR (packed), depacked to `0x40000400` before MAIN OS runs; the area after stock's image (`0x4030C980` on 1.12) [D] | **the firmware** | stored in the guest's directory slot |
| **DSP program (section 7)** | SPI NOR; read by the uploader through `find_section_by_id(7)`, pushed to the SHARC at every boot [D] | **the firmware** | stored in the guest's slot; the guest's read is redirected |
| **RAM above BSS** | e.g. Wishes `0x4670c000..0x47800000` (`docs/research/coldfire/memory-map.md`) | **the firmware** | per-firmware, declared; the kernel's window reserved for all |
| **+Drive data** | stock below `0x5D8000`; Wishes `0x5D8000..0x5FFFFF`; upstream `0x600000..` | **the firmware (by format)** | per format, registered (section 2) |

The container's section table is looked up by id, and `dest` is never read (`docs/plans/ideas-backlog.md` 1b) [D]. The
container sits in SPI NOR at offset `0x80000`, read on demand through a flash read routine (DT2's at `0x401296fe`;
DN2 1.12's address: to find, see 1.6 U3) [D]. This is the seam multi-boot uses for a guest's own sections.

### 1.2 The +Drive firmware directory

**Where.** Two parts:

**Superseded 2026-11-24 (Q5, approved): Multitone has its own range, `0x4D8000..0x5D7FFF`, 63 slots of 8 MiB; see 1.7,
"Stage 1 measurements", the +Drive map.** The first proposal, kept for the record:

- **the kernel root**, a fixed place every kernel knows: proposed `0x5FFE00..0x5FFFFF` (512 sectors), taken from
  Wishes' free `0x5FFC01..0x5FFFFF` and given to the kernel [S]. It is below `0x600000`, where upstream names nothing,
  above the move record `0x5FFC00`.
- **the image store**, slots of a fixed size. Stage 1: Wishes' free `0x5EF200..0x5FEFFF` (past the dual-boot stock
  DSP copy `0x5EE800..0x5EF000`), **5 slots of 6 MiB** (12,288 sectors each, 61,440 in all, ending at `0x5FE200`) [S].
  6 MiB holds a guest's sections in stored form (stock 1.12's sections 3, 5, 7 and 8 together are about 1.9 MB) with
  room for a guest larger than the 2 MiB USB limit, which binds only a flashed firmware
  (`docs/research/os-file/usb-upgrade-limit.md`). Long term: see 2.3 (a store at the device's top needs upstream's library to agree on
  a ceiling).

**Root layout** (512 B sectors, big-endian words, each sector with its own CRC-32 over the bytes before it):

| sector | what |
|---|---|
| R+0, R+1 | the root header, two copies (A/B): `MBK0`, layout version, generation, `min_reader` (the lowest kernel version that may write here), the store's first sector, slot size, slot count. The valid copy with the higher generation wins; a write goes to the other copy |
| R+2, R+3 | the multi-boot record, A/B (1.5): default slot, one-shot slot, pending slot, tries, the last booted slot, why |
| R+16 .. R+47 | the directory: 32 entries, one sector each (up to 32 slots in a later, larger store) |
| R+64 .. R+191 | the range table: what each installed firmware declares on this unit (2.3) |
| the rest | spare |

**A directory entry** (one sector, `MBFE`):

| field | |
|---|---|
| magic `MBFE`, entry version 1 | |
| slot number, state | 0 empty, 1 valid (a state "writing" is never stored: the entry is written last) |
| firmware number (u16) and 4-letter id | from the registry (2.1) |
| firmware version | major, minor, build |
| name | 16 characters, as the UI shows it |
| stock base | stock OS version (e.g. 1.12) and the CRC-32 of that stock MAIN OS |
| build id | CRC-32 of its MAIN OS + area, as SAFE MODE's build id |
| sections | for each stored section: id, form (as in the `.syx`: aPLib/LZMA/raw), offset in the slot, stored length, CRC-32 of the stored bytes, unpacked length, CRC-32 of the unpacked bytes |
| needs | the kernel ABI it was built against; whether it carries a kernel (it can report healthy, 1.5) |
| the `.syx` sha256 | the file the page sent, so the page and the unit name the same file |
| CRC-32 of the entry | |

**Header written last** (the `stock7rx.c` rule, generalised): BEGIN zeroes the slot's entry first (an old guest in
that slot is dead from here); WRITEs fill the slot in order; END reads every sector back, checks every section's CRC
and **then** writes the entry. A cut anywhere leaves no entry: the slot is empty. A slot whose entry does not check
is empty.

**How a guest gets there.** A SysEx channel of the host's normal boot, like `7D 02`: proposed `F0 00 20 3C 7D 03`
with INFO / BEGIN slot id version lengths CRCs / WRITE off data / END / FORGET slot, one 512 B sector a message [S].
It runs only in the host's normal boot, never in SAFE MODE (SAFE MODE writes nothing to the +Drive). The builder page
sends the guest's sections from the guest's `.syx`, checked by its sha256 against the page's published list. At
about 600 B on the wire per 512 B sector, a 2 MB guest is about 4,000 messages; the time per message over USB with a
reply awaited each time is not measured.

**What may be stored.** Only a firmware whose `.syx` the page has from a published list (Wishes' builds, upstream's,
stock Elektron files the User already holds; registry members' releases). The unit checks the CRCs; it does not
check a signature, so the page is the gate on what is offered. Question Q4.

### 1.3 How the kernel picks and boots one

**Who decides, and when.** The host's normal boot, at the eMMC-ready point `0x400cf0f2` (where `sm_late` runs today,
after the eMMC's set-up, before the DSP upload, the UI, MIDI and any +Drive task) [D]. In this order:

1. the host's own SAFE MODE logic first, unchanged (its record, `pending`, `safe_tries`): a host that is failing goes
   to SAFE MODE, never to a guest;
2. the multi-boot record: a **one-shot** request (set by the menu), else the **default** (set in the host's
   settings);
3. the guarding rules of 1.5 (a guest that did not become healthy last time is not booted by default again);
4. if the choice is the host (or nothing valid): the normal boot goes on, no cost but one 512 B read;
5. if the choice is a guest: stage it (1.4), write the multi-boot record (pending = that slot, tries + 1, **the
   one-shot cleared in this same write**), write the handover mark through the uncached alias, soft reset (stock's
   `0x40005608` path without its wait, as `sm_reset_safe`). The one-shot is consumed before the reset on every path,
   never after the guest runs: a guest that crashes at start (and a kernel-less guest cannot report anything) must
   not be picked again by the next power-on.

**The record belongs to one host build** (as SAFE MODE's `DN2B` record): the multi-boot record carries the host's
build id, and a host that finds another build's record treats it as empty (default = the host, no one-shot, no
pending). So flashing a new host, the recovery route of last resort, always ends a guest choice, a bad default
included; the directory and the stored guests stay.

**The user's ways to choose** [S]:

- a **BOOT** page in the host's settings: the list of valid slots (name, version, stock base), DEFAULT and BOOT ONCE;
- **a key at power-on**: held in the first ~3 s of the host's UI, as SAFE MODE's STOP entry reads stock's button
  state (`0x445a2e30`), opens the boot list (stock's own list popup or ConfirmWindow, as SAFE MODE's question). The
  panel is not read by stock before the UI exists, so the key cannot be seen at the eMMC-ready point: choosing by key
  costs one host boot to the UI, then the staged reset. Which key: question Q6 (STOP is taken; FUNC never reaches the
  UI queue as a key item, measured for SAFE MODE). **Answered 2026-11-24: PLAY. Stage 1 measured (1.7, "Stage 1
  measurements") that the panel link IS up at the eMMC-ready point: a PLAY state byte that has arrived by then is in
  stock's button state there, so the key can be read at the decision point, without a UI boot;**
- from a computer: the page sends "boot slot N once" over the same channel, then the host resets.

**A default guest boots without the host's UI.** The decision is made before the host's DSP upload, so the host's
SHARC program is never sent on that boot; the cost is the host's start-up to the eMMC-ready point plus the staging
read (1.6 U5).

**Never touched:** the SPI NOR flash, the bootstrap, the updater, the Early Start-up Menu. Flashing a new host
replaces only the host; the guests stay in their slots.

**The OS update runs in the host only** [S]. Transfer's update RPC (`OsUpgradeStart / Write / End`) is the one path
left that writes the SPI NOR flash, and in a guest it would run that guest's MAIN OS against the unit's updater and
bootstrap (U7: a 1.11 MAIN OS over 1.12's sections 2 and 4 is not measured). So on a guest boot the kernel makes
`OsUpgradeStart` answer "refused" (one more site in the guest's patch list, checked against stock's bytes as the
others); the user flashes from the host (or SAFE MODE, or the Early Start-up Menu). A guest without a kernel gets
the override from the host's kernel at step 7 of 1.4. A guest whose site is not stock's is refused (1.5), so no guest
runs with an update path the kernel has not closed.

### 1.4 The handover: loading a whole OS from a running OS

This is the hard part, and the reason for the design: the +Drive driver exists only after stock's init, so the
kernel's pre-main code cannot read the +Drive, and a jump into a new OS from a running one would leave every
peripheral (eSDHC and its eDMA, timers, interrupt controller, USB, UARTs, the SHARC's SPI, caches) as the old OS left
it.

**The staged handover through a reset** [S]:

| step | where | what |
|---|---|---|
| 1 | host, eMMC-ready point, normal boot | read the guest's stored sections from its slot (64 KB driver calls, as `stock7load.c`) |
| 2 | host | depack section 3 (MAIN OS + area) into the **staging window** with stock's own aPLib (`0x40136820`, in the host's RAM) or the host's LZMA decoder, as the slot's form says; keep sections 7, 8 and 5 in stored form beside it; check every CRC (stored and unpacked) against the entry |
| 3 | host | the handover mark at the kernel's RAM: `MBHO`, the slot, the build id, the staged image's place, length and CRC, the staged sections table (id, place, length), a CRC of the mark; the multi-boot record written; soft reset |
| 4 | bootstrap | loads the **host** as at every boot (it reads only the flash) |
| 5 | host's startup, then the loader (`csrc/runtime/loader.S`) | the kernel is the first CODE chunk; its init runs before `main`, before the BSS clear, caches off |
| 6 | kernel init | reads and wipes the mark (a mark lasts one boot, as SAFE MODE's). A valid MBHO mark of this host build whose staged image's CRC checks: go on; anything else: a normal host boot |
| 7 | kernel init | copies the staged image over `0x40000400` (the host's MAIN OS, including the loader's cave and the call it returns to: this path never returns), patches the guest's site(s) (below), sets the stack and the boot-flags word as the bootstrap passes them, and jumps through the vector at `0x40000400` as the bootstrap does (`moveal 0x40000400,%a0 / jsr %a0@`, read on 1.10E) [D] |
| 8 | the guest's own startup | its data init, BSS clear, its own loader and area (its own kernel, if it has one, sees the MBHO mark the host's kernel left for it) |

Why this order:

- **Peripherals:** the reset (RCR SOFTRST) restarts the ColdFire and its on-chip peripherals, and the bootstrap runs
  its usual set-up. The guest starts as after a Transfer flash's reset. Only the copy and the jump run between the
  bootstrap and the guest, both with caches off, interrupts never enabled, no driver used.
- **External chips:** the SHARC, the eMMC card, the codec, the panel's controller and the Outbox are not reset by
  SOFTRST. Stock already copes: every soft reset (after a Transfer flash, SAFE MODE's own reset) restarts a ColdFire
  whose SHARC holds a running program, and stock's set-up re-initialises the card. How the uploader brings the SHARC
  back to its boot state (a reset line, a command) is to be read (U6).
- **The +Drive is read only by the host's normal boot**, with stock's driver, in the place where `normal.c` and the
  DSP copy already read it at every boot [V in the emulator, unit: the normal boot].

**The staging window.** The staged image must sit where neither the bootstrap, the host's startup up to the loader,
nor the guest's own startup and loader write before the guest is done with it:

- section 3 + area: needed only until step 7's copy;
- section 7 (and 8): needed until the guest's uploader (and Outbox loader) read them, after the guest's BSS clear and
  area load.

So the window must be outside every firmware's BSS and RAM claims: **a RAM range reserved by the registry for the
kernel, which no firmware may use** [S]. Candidate: `0x47800000..0x47FFFFFF` (8 MiB, the top of the 128 MiB DDR).
On 1.12 Wishes' highest claim ends at `0x47800000` (the CPU profiler from `0x47700000`) [D]. Stock 1.12 writes above
its BSS end `0x466b84d0` too (its +Drive bounce buffer at `0x466f9300`, 64 KiB, measured) [V]; that the window is free
of every stock write is for `rammap` to show, on 1.11 and 1.12 (P2). 8 MiB holds a depacked MAIN OS + area (stock
3.19 MB; Wishes' area: to measure) and the stored sections 7 and 8 (under 0.8 MB). The kernel's mark and code stay at
`0x476F8000..0x47700000` (SAFE MODE's `SM_RAM`), which every member must also leave alone.

**Redirecting the guest's own sections.** The guest's uploader reads section 7 from the flash through
`find_section_by_id` and the flash read routine (stock), so on a guest boot it would read the **host's** DSP program.
A MAIN OS with another firmware's DSP program is the mismatched pair: no brick (the flash is untouched), but wrong or
loud audio is possible. Two ways out, both a single override over stock bytes the kernel checks first (as SAFE MODE's
O1..O4):

- **R1 (preferred)** [S]: the flash read primitive behind `find_section_by_id` / `section_data_address`
  (`0x4013459a` / `0x4013458a` on 1.11) answers from the staged container table for the guest's section ids, and from
  the flash otherwise. One site per stock version. The guest's own code (stock's uploader, Wishes' `dn_depack7`, the
  Outbox loader) then runs unchanged and reads its own sections.
- **R2**: the uploader's depack call (`0x400cf73a` on 1.12, SAFE MODE's O1 site) answers from the staged section 7.
  Narrower, but it leaves section 8 and any other section read on the host's bytes, and it is a different site for a
  guest that already moved its own depack (Wishes' `dn_depack7`).

For a guest without a kernel (stock Elektron, an upstream build), the host's kernel patches the guest's site in RAM
after the copy (step 7), by the guest's stock version, after checking the site holds stock's bytes; if it does not,
the guest is refused (the host boots normally and says why). For a guest with a kernel, the guest's own kernel does
it from the MBHO mark: each firmware patches only code it was built from.

**Caches.** The copy runs with the caches off (the kernel's init runs before `0x4000055a` turns them on [D]); the
reset invalidated whatever the old run cached. No cache maintenance is needed, as for the loader today.

**What is lost against a direct boot:** the guest's boot is slower by the host's start-up to the eMMC-ready point,
the staging read and depack, and a second bootstrap pass (1.6 U5). Its UI shows the boot screen twice.

### 1.5 Failure and fallback

The rule: **a guest failure falls back to the host; a host failure falls back to SAFE MODE (as today); SAFE MODE's
failure falls back to the Early Start-up Menu (as today).**

The multi-boot record (root R+2/R+3): `MBR1`, default slot, one-shot slot, pending slot, tries, last booted slot, why.

| case | what happens |
|---|---|
| staging fails (read, CRC, form) | no reset: the host boots normally and shows "BOOT <NAME> FAILED: <why>" at its UI; the default is kept, the one-shot cleared |
| the mark or the staged image is lost or wrong after the reset | the kernel boots the host (fail open, as SAFE MODE) |
| the guest site is not stock's | the host boots, the slot is marked refused for this host build |
| a guest **with** a kernel | it reports healthy after 30 s of UI (SAFE MODE's `SM_HEALTHY`, 3,630 ticks) by clearing `pending` in the multi-boot record. A next host boot that finds `pending` still set for that slot: tries + 1; at 2, the default goes back to the host for this boot and the host's UI asks "LAST START OF <NAME> FAILED. BOOT IT AGAIN? Y/N" |
| a guest **without** a kernel (stock, an upstream build) | it cannot report healthy, so a power-on cannot tell "it crashed" from "the user switched off". Such a guest is **BOOT ONCE only, never the default** [S]: every power-on returns to the host. Q3 |
| the host itself fails | its SAFE MODE as today (`safe_tries`); SAFE MODE never boots a guest, never writes the +Drive |

A guest booted by the host does not run its own SAFE MODE logic on that boot (its kernel sees the MBHO mark): the
host is the recovery path, because the host is what is in the flash and what Transfer replaces.

### 1.6 Known, unknown, and how each is proven in the emulator first

| | state | how to prove it |
|---|---|---|
| K1 the kernel's init runs before `main`, BSS clear and caches, as the first CODE chunk | [V] SAFE MODE, `safeboot` | as is |
| K2 a RAM mark survives our soft reset | [V] emulator (`safeboot` part t); on the unit: a restart after a flash kept the RAM above BSS, a 20-minute power-off did not (`docs/research/coldfire/memory-map.md`, 2026-11-18) [V]; our soft reset's own case is SAFE MODE's open unit check | SAFE MODE's first unit test settles it for multi-boot too |
| K3 the host reads the +Drive at the eMMC-ready point | [V] emulator, every boot (`normal.c`, the DSP copy) | as is |
| K4 the container is read by id, `dest` unused, offset `0x80000` in SPI NOR | [D] 1.11 (`docs/plans/ideas-backlog.md`) | read again on 1.12 (U3) |
| U1 the bootstrap's hand-off to MAIN OS on 1.11 and 1.12: the entry vector, the stack, the boot-flags word it passes (bit 0 EMPTY RESET, bit 5 maintenance), what else is in registers | 1.12 read 2026-11-24 [D]: the bootstrap reads the packed MAIN OS from flash to `0x40400000`, depacks it to `0x40000400` (`0x80000432`, caches on), clears ACR0/ACR1, sets CACR `0x0008C000`, then `jsr` to the long at `0x40000400` (the entry, `0x400004E8`) with **one stack argument: its boot-flags word `0x80008404`** (built from `0x800083FC << 17` and the panel query `0x80001C48`); VBR is set by the bootstrap (`0x80000E96`). Registers other than SP not read | **P1** below; 1.11 not read |
| U2 that a copy + jump from the kernel's init gives the guest the same machine as a direct boot | **[V] emulator 2026-11-24, RAM side (stage 2, below):** equal for stock 1.12, stock 1.11 and Wishes v0.71.1 over a stock 1.12 host's RAM. The peripherals after the reset (SHARC, eMMC card, panel, display) are fresh models in the emulator: U6, U9 stay for the unit | **P1, the equality test:** digikit boots guest G from reset directly (its flash HLE); then host H + G staged + MBHO + soft reset. At G's `main` (0x40000568 on 1.12) compare RAM (minus the declared window) and every MMIO write so far; then the UI composes and the SHARC receives `0x03` + G's own stream byte for byte. G = stock 1.12, then a Wishes build, then stock 1.11 |
| U3 the flash read primitive on 1.12 and 1.11 and its callers (only `find_section_by_id` 7 and 8 on 1.11?) | [D] 1.11 two callers; 1.12 not read. **P3 [V] emulator, stage 2b:** with R1 every container read of the guest is served from the staged copy, none reaches the host's container ("Stage 2b") | a static callers scan on both, then **P3:** with R1, the emulator logs every flash read of a guest boot: none outside the bootstrap's reads lands on the host's container |
| U4 the staging window is free of every stock write, both versions, and of every member's claims | partly: 1.12 bounce buffer known [V] | **P2:** `rammap` over a from-reset run of stock 1.11 and 1.12 and the UI fuzz, window `0x47800000..` |
| U5 time: the eMMC driver's read rate, the depack, the second bootstrap pass | **estimated 2026-11-24 from emulator counts: 1.4 to 3.3 s more than a direct boot** (1.7, "Stage 1 measurements"). **Baseline measured 2026-11-25 (the Mac's camera, 30 fps, read at 0.2 s), Wishes v0.71.1-lp6, the reboot after an OS install:** reset -> boot logo "1.12" at most 0.2 s, -> main screen fully drawn **5.0 s**, then a "Loading..." bar from 9.4 to 11.4 s (what it loads: not read). A cold power-on adds what comes before the logo (not measured) | the DN2 stopwatch (the User): power-on to main screen, stock 1.12 and a Wishes build |
| U6 the SHARC after a soft reset: how stock's uploader brings it back to boot | not read | read the uploader around `0x400cf4b0`; the emulator's SHARC model shows the sequence; on the unit SAFE MODE already resets with a running SHARC |
| U7 a 1.11 MAIN OS started after the 1.12 bootstrap and updater set the machine up (the flash holds 1.12's sections 2 and 4) | unknown | P1 with G = stock 1.11; and compare 1.11 and 1.12 section 8 (if identical, the Outbox question is moot) |
| U8 stock data across stock versions: a 1.11 guest reading projects 1.12 wrote, a 1.12 host reading what a 1.11 guest wrote. 1.10E -> 1.11 re-wrote every occupied project slot (`projectStorage_v14_t`, `docs/research/os-file/os-versions.md`) [V] | unknown for 1.11 <-> 1.12 | list 1.12's storage struct names against 1.11's (the method in `docs/research/os-file/os-versions.md`); if any differ, a guest on another stock base is refused by default (2.6) |
| U9 the guest's own boot screen and the eMMC card's state after the host touched it | unknown | P1 covers the card in the emulator's eSDHC model; the unit for the real card |
| U10 the kernel's site checks on a guest image that is not stock under its area (a modded MAIN OS) | **[V] emulator, stage 2b:** 27 hostile cases (marks, images, ranges, versions, sites) all return to the host untouched ("Stage 2b") | **P4:** hostile and modded guests: a site not stock -> refused, host boots, no write |
| U12 the working project read vs the decision point | **[V] emulator 2026-11-24:** stock 1.12 from its entry reaches `0x400cf0f2` (64,757,696 instructions) without running `0x400f21e4` | as is; the unit follows the same code |
| U13 a key held at power-on at the decision point | **[V] emulator 2026-11-24:** the panel link (UART8, eDMA 34 ring `0x4E6CA000`, vector 154 -> `0x40001F1A`, callback `0x4011FFBC`) is set up at 26,911,045 instructions, before the decision point; a PLAY state byte (code 20, channel 2 bit 3) delivered there is in stock's button state (`0x445a2e30` = `00 00 08 ..`) within 2,000 instructions, from the interrupt, no task needed; STOP (code 21) the control, the same. **Open, unit only:** whether the panel sends a key held since power-on unasked, and how soon after the link comes up (the bootstrap asks the panel itself, `0x80001C48`) | the unit: a test kernel that logs the button state at the decision point, PLAY held |
| U11 no SPI NOR write a guest can reach other than the update RPC: MAIN OS 1.11 and 1.12 hold no flash erase or program routine outside the update path (the bootstrap's own `BOOTSTRAP UPGRADE` is in section 2, which a guest never carries) | **read 2026-11-24, 1.12 and 1.11 (`scripts/nor_reach.py`, static):** both carry the same NOR driver (1.12 `0x40134A6A..0x40135FCA`, DSPI0 PCS1): erase 4 KB `0x20` / 64 KB `0xD8`, page program `0x02`, security register program `0x42` / erase `0x44`; **no chip erase**. Every routine that reaches them (49 for erase, 36 for program, 9 for the security registers, the same counts on both) falls in four groups: **(a) the OS upgrade** (`ERASING FLASH...`, `OS Upgrade`, `Writing Flash`/`Success! Rebooting`, `OS UPGRADE COMPLETE/FAILED`); **(b) MAINTENANCE MODE** (`0x4002F178..0x4002FC2C`: `MAINTENANCE MODE`, `MMC NOT IN SLC MODE`; entered from the bootstrap's flags, bit 5); **(c) the factory/service commands** (`0x400CC..0x400CE`: `#MRAM_DUMP`, `#MMC_RECONFIGURE`, the security-register writes, `FACTORY RESET ON NEXT BOOT`); **(d) one on every boot:** right after the decision point (`0x400CF102` -> `0x400F2168` -> `0x400F2022`) stock reads 4 bytes at NOR `0x400000`, `0x800000`, `0xC00000` and, where it finds `COKi` (an old working state kept in the flash), copies it to the +Drive (`0x40000`/`0x48000`) and **erases it there** (256 KB). Those offsets are outside the OS container (`0x80000..`), so (d) cannot touch the bootstrap, the updater or MAIN OS; it is a data path (a guest that still writes `COKi` to the flash would have its working state moved over the host's at the next boot: U8). For a guest boot: (a) is held by refusing the update RPC; (b) by the kernel handing the guest a flags word with the maintenance bit clear; (c) is the service mode, reached only by the factory route (to confirm: what enters it). Static limit: a call made through a function pointer built at run time is not traced, so this lists the writers (found by their command bytes) and their callers as far as code shows them; P8 (the emulator logging every NOR program/erase command) is the proof; P1 (stage 2) logged none in 12 guest boots (but that logger could not see a write: the emulator answered no JEDEC ID, so stock erased nothing even when asked; fixed in stage 2b, "Stage 2b") of 150 M instructions each (stock 1.12, stock 1.11, Wishes v0.71.1; direct, chained, poisoned). **[V] emulator, stage 2b, with a logger that sees writes (its self-test logs stock's erase):** no NOR command in the guest boots (stock 1.12, Wishes v0.71.1), in a refused `OsUpgradeStart` + 4 writes, or in the UI fuzz (2 x 40 steps) ("Stage 2b"); a write through a pointer the static scan could not follow stays possible in principle, the fuzz is a sample | a static scan of both MAIN OS images for the flash controller's registers and every caller of the flash write/erase routines; then **P8:** the emulator logs every SPI NOR write of a guest boot, the UI fuzz and a refused `OsUpgradeStart`: none |

**Proof list before any unit test** [S]: P1 (equality, three guests), P2 (window), P3 (no stray flash read), P4
(hostile marks, images, sites: fail open), P5 (a guest with a kernel reports healthy; one that hangs: pending, tries,
back to the host), P6 (every +Drive write of a guest boot inside the guest's registered ranges or stock's store, the
trace as `erase`'s), P7 (the host's SAFE MODE path unchanged: `safeboot` passes byte for byte), P8 (no SPI NOR write
on a guest boot, `OsUpgradeStart` refused there; U11), P9 (a one-shot guest that crashes before its UI: the next
power-on boots the host; a host flashed over a record whose default is a guest: the host boots). All brick-risk steps
in `ship_gate.py` for the host build that carries the kernel.

**The risk the handover cannot remove:** the guest runs on the unit. A guest is as safe as its own gate. The host's
kernel guarantees only that the flash, bootstrap and updater are untouched and that the host comes back.

### 1.7 The target: a thin host, a two-stage boot (the User, 2026-11-22)

**The end state:** the flashed firmware is **stock 1.12 + the multi-boot kernel** and nothing else (the thin host).
Its name, on the DN2's screens and in the pages, is **1.12 + Multitone** (Elektron OS 1.12 with the Multitone kernel;
the User, 2026-11-26: *"would not call it stock 1.12 it is not true. it is stock 1.12 + multitone support."*). The
registry's line 0 (STOK, Elektron . DN2 . 1.12) and the "MADE WITH" lines keep Elektron's name: they say who made a
project's data, and its projects are stock's.
Wishes, upstream builds and stock 1.11 are all guests on the +Drive. The boot has two stages:

| stage | what | where it comes from | changes |
|---|---|---|---|
| 1 | the bootstrap loads the thin host; the kernel decides what boots and keeps the fallbacks | SPI NOR flash | rarely: only when the kernel itself changes (a reflash) |
| 2 | the host stages the chosen firmware and hands over through the soft reset (1.4) | the +Drive | every release, by a copy (1.2), never a flash write |

**The rule: recovery code lives in flash and is frozen; everything that changes lives on the +Drive.** The part that
decides what boots and that guarantees the host comes back stays in the flash, because the bootstrap reads only the
flash: a decision loaded from the +Drive could be the thing that fails. Each guest still carries its own kernel for
its own side (the MBHO mark, the envelope, healthy reporting, its patches), and those versions change freely. A
chained "stage-1 kernel" loaded from the +Drive to run the menu is not proposed: it moves nothing that matters off
the flash.

Why not a minimal kernel written from scratch as the host: the host must read the +Drive (stock's eMMC set-up and
driver), take Transfer's update over USB (stock's USB stack and RPC), show the boot list (stock's UI) and recover by
itself. Writing those again is the riskiest code there is to write; stock 1.12 already carries all of it.

What the thin host gives:

- **the fallback is a working synth:** a missing or damaged guest, an empty +Drive, a guest that never becomes
  healthy: the user has a stock Digitone II with its sound. SAFE MODE shrinks to "boot the host, not the guest";
- **releases stop writing the flash:** a Wishes release is a +Drive copy (header written last, a cut copy is an empty
  slot); the flash, with its only brick risk, is written once for the host and again only for a new kernel;
- **guests leave the 2 MiB USB limit** (`docs/research/os-file/usb-upgrade-limit.md`): a guest is bounded by its slot (6 MiB) and the
  staging window (8 MiB), not by the update buffer (Wishes had 57,356 B left in v0.69.2);
- **the flashed code is small to gate:** stock bytes + the kernel (estimate 3 to 10 KB [S]).

What it costs, and the conditions for keeping it as the target:

- **every Wishes boot is two boots** (stock to its eMMC-ready point, staging, the soft reset, the bootstrap again):
  the time is not measured (U5). If it is too long for the User, Wishes-as-host (1.1 to 1.6) stays the design;
- **it stands on the handover:** P1 (equality) must pass with Wishes as the guest; if it cannot, same fallback;
- **U12, the working project at the decision point:** if stock reads the working project (`0x400f21e4`) before the
  eMMC-ready point, the thin host loads a Wishes working project with stock's code before the guest is chosen
  (Wishes' machine types clamped, Q7). To read in stage 1: the order of the working-project read and `0x400cf0f2`
  on 1.12, and whether the host can decide before it;
- one more step for the user: flash the thin host once; Wishes then updates from the page as a +Drive copy.

**Speed (the User, 2026-11-22): "as fast as possible ... 5 sec would be really the max acceptable".** The boot the
User wants: power on; **if no key is pressed** to pick another firmware, mount the +Drive, load the firmware picked
last, hot-boot into it. So:

- **the default is the last pick**: picking a firmware (BOOT page, key list, the page) also makes it the default
  (for a guest with a kernel; a kernel-less guest stays BOOT ONCE, 1.5). No menu, no UI, no question on the default
  path: the decision is one 512 B record read;
- **the budget: at most 5 s more than a direct boot of the same firmware flashed**, measured from power-on to its
  main screen; the aim is as little as possible;
- **the key window:** the key that opens the list must be seen before the staging starts, or the default path pays
  for a host UI it does not need. Stock reads the panel only once its UI runs (1.3), so this is a new unknown,
  **U13: can the kernel see a held key at the eMMC-ready point** (the panel controller's own state, a read the
  kernel makes itself, or a short wait there)? If not, the key costs a host boot to the UI only when it is held: the
  host checks the held key in its first UI pass (as SAFE MODE's STOP entry), and the default path never waits for it;
- **the hot boot** is the handover of 1.4 (staging, the soft reset, the copy and jump). A jump without the reset
  would save the second bootstrap pass but hands the guest peripherals the host left running; it is considered only
  if P1 shows the two give the guest the same machine, and only if the bootstrap pass is a large share of the time.

Where the time goes, and the levers (none measured, U5):

| step | lever |
|---|---|
| the bootstrap unpacks the host | none: the bootstrap is never touched |
| stock 1.12's start-up to the eMMC-ready point | **the host's own DSP upload moved after the decision** (the dual-boot work already moves it: O5/O6, `sm_late7`), so a guest boot never sends the host's SHARC program; anything else stock does before that point that a guest boot does not need |
| reading the guest from the +Drive | read only sections 3 and 7; section 8 only if it differs from the host's (compare 1.11 and 1.12's) |
| unpacking | store the guest unpacked if the eMMC read (U5) is faster than the depack |
| the soft reset and the second bootstrap pass | none, unless the jump without reset above |
| the guest's own start-up | as a direct boot |

**The measurement first, before any build:** instruction counts per step of stock 1.12 from reset in the emulator
(where the start-up's time goes before `0x400cf0f2`, the depack's cost), and a stopwatch on the DN2 from power-on to
the main screen for stock 1.12 and for a Wishes build (the bootstrap pass's real time, the baseline).

**The choice the time makes (the User, 2026-11-22: "depending on the speed we might want to flash our own firmware
still... and have 1.12 on disk"):**

| measured extra time of a guest boot | flashed (the host) | on the +Drive (guests) |
|---|---|---|
| within the budget | the thin host: stock 1.12 + the kernel | Wishes (the default), upstream builds, stock 1.11 |
| over the budget | **Wishes + the kernel** (1.1 to 1.6) | **stock 1.12** (stage 3, BOOT ONCE), others |

Both are the same kernel and the same handover; only what is flashed differs, so nothing built for one is lost for
the other. In the second, Wishes boots at today's speed, and the slow boot is paid only when stock or another
firmware is picked.

### Stage 1 measurements (2026-11-24)

Emulator and static reading only: nothing built, nothing flashed, the DN2 not touched. Script
`scripts/emu_multitone_stage1.py` (digikit `emu.dspboot`, the syx as flash, MAIN OS from its entry; the farm). The
bootstrap is not run by the emulator; its depacker was run alone in unicorn on the real section 3 (output byte for
byte equal to the section's unpack).

**Sizes [V]** (stored / unpacked, bytes):

| | section 3 (MAIN OS) | section 7 (DSP) | section 8 |
|---|---|---|---|
| stock 1.12 | 1,131,348 / 3,196,288 | 602,076 / 836,956 | 103,416 / 159,948 |
| Wishes (combined-71 build, v0.71) | 1,347,104 / 3,743,608 | 551,092 / 1,047,662 | 103,416 / 159,948 (stock's) |

**Instruction counts [V]** (emulator; stock 1.12):

| step | instructions |
|---|---|
| MAIN OS entry -> `main` (`0x40000568`) | 26,242,496 |
| -> UART8 (panel link) set up | 26,911,045 |
| stock's early DSP upload (`0x400cf086` -> `0x400cf08c`; the flash read is played, so this is the depack and push) | 37,844,298 |
| -> eMMC driver set-up (`0x4012be52`) | 64,756,411 |
| -> **the decision point `0x400cf0f2`** | **64,757,696**; **26.9 M without the early upload** (the thin host moves it after the decision, O5/O6) |
| the bootstrap's depack of section 3 (`0x80000432`, unicorn) | stock 1.12 **57,750,635**; Wishes **64,320,808** |

**Rates (read, not measured on the unit):** the core runs at 264 MHz (`emu/pit.py`: the 132 MHz bus constant is
f_sys/2), and 1.18 to 2.5 cycles per instruction gives **106 to 224 M instructions/s**. The bootstrap's flash read
(`0x80007910`) sends `0x03` and then moves **one byte at a time** (push, wait for the receive FIFO, pop) on DSPI0 with
CTAR0 `0xBE010020` (8-bit frames, PBR 3, BR 2, DBR: SCK = f_bus/3, about 44 MHz): about 0.25 to 0.6 us a byte,
**1.7 to 4 MB/s**. The eMMC driver sets 4-bit (`CMD6 0x03B70100`, PROCTL `0x22`) and high-speed timing (`CMD6
0x03B90100`), clock = base/2 after an identification clock of base/192 (SYSCTL `0x08001058` while identifying, `0x000E010C` after): with
the identification clock at most 400 kHz the bus clock is at most 38.4 MHz, so **at most 19.2 MB/s**; 8 to 19 MB/s
assumed for the read with its command overhead. **The bootstrap also waits 300 ms on every boot** (`0x80000AAE`:
`delay_us(300000)`, PIT1) and then asks the panel for held keys (`0x80001C48`, reads with 100 ms time-outs).

**The chain boot's extra time** (a Wishes guest, stored as in its `.syx`, against Wishes flashed and booted directly):

| part | estimate |
|---|---|
| one more bootstrap pass: twice the thin host's (flash read 1.13 MB + 57.8 M depack) less Wishes' (1.35 MB + 64.3 M), plus its fixed 0.3 s wait and the panel query (0.05 to 0.3 s) | 0.8 to 1.6 s |
| the thin host from its entry to the decision point: 26.9 M instructions, plus the real card set-up the emulator does not model (0 to 0.3 s) | 0.12 to 0.55 s |
| reading the guest's sections 3 and 7 (1.90 MB) from the +Drive, with a CRC check (5 to 15 instructions a byte) | 0.14 to 0.5 s |
| the kernel's depack of section 3 after the reset (the bootstrap's depacker, 64.3 M) | 0.29 to 0.61 s |
| the soft reset; the guest's section 7 read from the staged copy instead of the flash | about 0 (a saving, not counted) |
| **total** | **1.4 to 3.3 s: under 4 s** |

The error bars come from the cycles per instruction, the SPI and eMMC rates and the card set-up; the 300 ms wait is
read from the code. **Not measured: any time on the unit.** The User's stopwatch closes it: power-on to the main
screen for stock 1.12 and for a Wishes build (the direct boots); the chain boot adds the table above. Two levers if
the unit shows more: store section 3 unpacked (3.74 MB read, 0.2 to 0.5 s, instead of the depack), and the jump
without the reset (1.7: saves the whole second bootstrap pass, 0.8 to 1.6 s, only if P1 shows the same machine).

**So the thin host is within the User's 4 s condition** (Q8) on these estimates, and stays the target, pending the
stopwatch.

**PLAY at power-on (U13), [V] emulator:** the panel link is up before the decision point (UART8 set up at
26,911,045 instructions; in the thin host the decision follows about 2,600 instructions later). A PLAY state byte that
has arrived by then reaches stock's button state (`0x445a2e30`) from the interrupt within 2,000 instructions; STOP,
the control, the same. **Open (unit only):** whether the panel sends the state of a key held since power-on without
being asked, and how soon after the link is up. The bootstrap asks the panel for held keys itself (`0x80001C48`) and
passes a flags word to MAIN OS (U1), so a second route exists if the panel stays silent: read what the bootstrap
learned, or ask the panel the bootstrap's way. If neither, a short wait at the decision point only while the link is
quiet.

**The +Drive (Q5), the free map.** Size [D]: **48,340,992 sectors = 23.05 GiB** (the firmware's own part table,
the Kingston 32 GB entry, after the factory reconfigure; 61,120,512 = 29.14 GiB before it;
`docs/research/storage/drive-storage-research.md`). The unit's own count (`0x4461C6B0`) has not been read on the unit: a PEEK settles
it. Who owns what (sectors; `docs/research/coldfire/memory-map.md`, v0.69.2):

| range | size | owner |
|---|---|---|
| `0x000000..0x011FFF` | 36 MiB | stock: header, write-protect map, presets, kits |
| `0x012000..0x03FFFF` | 92 MiB | **unused by DN2 code**; the DT2 moved its presets and kits here (36 to 108 MiB) |
| `0x040000..0x457FFF` | 2,096 MiB | stock: working state A/B, the temp project, 128 projects (stock's own write guard stops at `0x457FFF`) |
| `0x458000..0x5D7FFF` | 750 MiB | **stock's factory buffer: never read or written in normal operation**; only the factory `#RECEIVE_AUDIO` path writes it, from `0x458000` up; the DT2 keeps a cache (`MaGj`) from `0x458000` |
| `0x5D8000..0x5FFFFF` | 80 MiB | Wishes |
| `0x600000..0x6FFFFF` | 512 MiB | upstream |
| `0x700000..` the end | about 19.6 GiB | upstream's library, first-fit from its start up to the device's end |

**Multitone owns the top 512 MiB of the factory buffer, `0x4D8000..0x5D7FFF`** (proposed in stage 1; **approved by the User 2026-11-24**, 63 slots of 8 MiB). Not Wishes' range,
not upstream's, nothing to ask; above the 2,224 MiB that stock's store and its write guard ever reach; below
`0x5D8000`, so outside a DT2-style `ekFS`; at the far end from where the factory path and a DT2-style cache start.
The 92 MiB hole is not proposed: too small for 20 guests, and it is where the DT2 put its presets and kits.

| sectors | what |
|---|---|
| `0x4D8000..0x4D81FF` | the root (512 sectors, the layout of 1.2: header A/B, record A/B, directory, range table); the directory grows to 64 entries (R+16..R+79), the range table moves to R+128..R+255 |
| `0x4D8200..0x4D87FF` | spare |
| `0x4D8800..0x5D47FF` | **63 slots of 8 MiB** (16,384 sectors each): 8 MiB is the staging window's size, so every slot holds the largest guest the window can boot |
| `0x5D4800..0x5D7FFF` | spare (7 MiB) |

Fixed slots, not variable-size entries: a cut copy kills only its own slot, there is nothing to compact, and a
damaged entry cannot make another slot unreadable. Room to grow: down from `0x4D8000` towards `0x458000` (another
512 MiB, the factory path's end kept last). The kernel writes there through stock's block driver directly (stock's
own store refuses anything above `0x457FFF`), each write checked against the range, and Wishes' ERASE MOD DATA never
reaches it (its floor is `0x5D8000`). The risk it shares with every range of ours: an Elektron OS that gives this
area a use (a DT2-style cache) or a service centre running the factory audio receive; the root's CRCs then fail open
(empty slots, the host boots).


### Stage 2: the handover in the emulator (2026-11-24)

Emulator only; the kernel is **played** by Python (`scripts/emu_multitone_p1.py`), not built: nothing ships, nothing
is flashed. Each guest is booted from its MAIN OS entry by digikit (`emu.dspboot`, the DDR's uncached alias mapped as
the same memory, as the gate's boot steps do: without it the Wishes boot crashes the emulator itself), 150 M
instructions, four ways:

- **direct**: the guest on zeroed RAM; **control**: the same again (the emulator is deterministic: equal every time);
- **chain**: a stock 1.12 host first runs to its decision point (64,757,696 instructions); a fresh machine (the soft
  reset: fresh on-chip peripherals) then boots the guest over the host's whole RAM, with the played kernel's and the
  bootstrap's writes on top: the guest's MAIN OS at `0x40000400`, the host's packed section 3 at `0x40400000` (the
  second bootstrap pass), the guest's stored sections 3, 7, 8 in the window `0x47800000`;
- **poison**: as chain, every DDR byte under it `0xA5` (RAM as any power-on might leave it).

Compared at the guest's `main`, its decision point and 150 M: the order of every executed block (hash), every MMIO
write, the bytes sent to the SHARC, the SPI NOR reads, every NOR program/erase command, and the RAM at the end (a byte
that differs from the direct boot must still be the host's byte: the guest never wrote it).

| guest | chain vs direct (P1) | poison vs direct | NOR writes |
|---|---|---|---|
| stock 1.12 | **equal** at every point; RAM: no divergent byte | equal to the decision point, then a different path (MMIO writes 1,730,147 vs 1,674,311 at 150 M) | none |
| stock 1.11 | **equal**; 15 host bytes left untouched, no divergent byte | the same as 1.12 | none |
| Wishes v0.71.1 (`697cbd0b`) | **equal**; no divergent byte | 6 instructions longer to its decision point, then equal MMIO and SHARC; 1 RAM byte (`0x46aff01b`) | none |

**P1 on the RAM side: passes for all three guests** over a stock 1.12 host. The SHARC got the same bytes, the flash was
read the same way, and nothing wrote the NOR (a weak "nothing": that logger could not have seen a write, see Stage 2b).

**Found:** stock (1.11 and 1.12) reads RAM it never wrote, after its decision point: on `0xA5` RAM it takes another
path (the first different bytes at `0x400001B1..`, below the image, and `0x40287530`). The chained boots are equal
because a stock host leaves there what a stock cold boot leaves; a host of another kind (Wishes as host, stage 3)
might not. To read next: what stock reads there (a read-before-write trace), then either the kernel clears that
area before the jump or the reason is shown harmless. On the unit, power-on RAM is not zero either, so this is a
question about stock, not only about the handover.

**P3, the guest's flash reads** (what the kernel's redirect R1 must serve): stock 1.12 and 1.11 read the container's
32 B header, five 16 B section-table entries and section 7 (602,076 B), then three 4 B reads at NOR `0x400000`,
`0x800000`, `0xC00000` (U11 (d), outside the container: these must reach the real flash, not the staged copy).
Wishes reads the header, the table and its section 7 (550,408 B) before 150 M. In the emulator the flash is the
guest's own file, so "no read reaches the host's container" needs the redirect built (the test kernel).

**Not done in stage 2:** P4 (hostile marks, images and sites) needs the kernel's own checks, so the kernel in C (a test
build, not shipped); the UI fuzz and a refused `OsUpgradeStart` for P8; U6 and U9 (the SHARC and the eMMC card after
a soft reset) are for the unit.

### Stage 2b: the test kernel in C (2026-11-24)

Emulator only, on the Mac's bench container (4 CPUs, 12 GiB, nice 19); nothing built for flashing, nothing flashed,
the DN2 not touched. The kernel's after-reset half is now C (`csrc/multitone/kernel.c`, `mt.h`; a TEST kernel, never
shipped), compiled at run time with the repo's toolchain (`dnfw.patch.cbuild`) at `0x47F00000` (inside the reserved
window, so R1 survives the guest's own loader, which writes `SM_RAM`) and refused unless `check_coldfire`'s check
passes on its code: **2,704 B (1,508 B of code), no scale-8 addressing** [V]. What it does, in order: read and wipe the
MBHO mark; check the mark (magic, version, CRC, the host's build id, slot), the staged image (inside the window,
aligned, its CRC, its entry inside it), each staged container range (inside the window, inside the container
`0x80000..0x400000`, not over the image, its CRC) and the guest's stock version and its two sites (byte for byte);
then copy the image over `0x40000400`, patch **R1** (the NOR read routine's entry: `jmp mt_read`, its first 8 bytes kept
in a trampoline) and **the update RPC** (`OsUpgradeStart`'s job call -> `moveq #0,d0`: stock's own "Could not initiate
OS upgrade"), clear the maintenance bit (bit 5) of the flags word, and jump as the bootstrap does. Any failed check
returns to the host before one byte of the host's image is written. `mt_read`, the guest's NOR read from then on:
a read that touches the container is answered from a staged range that holds all of it, else refused (`0xFF`,
counted); anything else goes to the chip, and a `COKi` found by one of the three 4 B probes is answered as erased flash.

Scripts: `scripts/emu_multitone_p3.py` (host stock 1.12; the RAM under the guest `0xA5`; the emulator's flash model
moved behind the kernel's trampoline, so only what R1 passes on reaches "the chip") and `scripts/emu_multitone_p8.py`
(the stock 1.12 UI snapshot with the kernel's patches applied live).

**Two harness faults found and fixed first** (the harness, not the kernel):

- **The NOR logger could never see a write.** Every erase and program path asks the chip's JEDEC ID first
  (`0x40135a7c` on 1.12; an unknown maker -> -1, nothing erased) and the emulator models no chip there, so stage 2's
  "no NOR write" and the first `cokidirect` (stock moving a planted `COKi`: 0 commands) proved nothing. The harness
  now answers the ID as a Winbond W25Q128 (`EF 40 18`, a maker stock knows; 1.12 `0x40135994`, 1.11 `0x401356B4`,
  checked as stock's bytes). With it, `cokidirect` logs **4 x `0xD8`** (four 64 KB erases: stock's 256 KB move), the
  logger's positive control [V].
- **The read-before-write trace had no positive control.** It now leaves the host's flags word (`0x40287a60`)
  unmarked: `mt_init` reads it before anything writes it, and the trace must report exactly those 4 bytes from a
  kernel PC. It does (PC `0x47f0055e`) [V].

**One kernel fault found and fixed:** with stock 1.12 as guest, the first run differed from the direct boot in 25 RAM
bytes at `0x4664bc5c..0x4664bc81` (block order, MMIO and SHARC equal). A write watch showed them written at
26,242,633 instructions by the context switch `0x4000041e`: the guest's start-up saves registers it never set into its
first task context, and they held the kernel's leftovers (`0x47800000` the window, `0x30c580` the image length,
`0x47f005c8` a kernel address). `go()` now clears d0-d7 and a0-a6 before the jump (the stack as a `jsr` leaves it);
after the fix the only differing bytes are the 14 patched ones [V]. What the 1.12 bootstrap leaves in the registers is
not read (U1).

**P3, P4, P8 (results, 2026-11-24/25)**, host stock 1.12, 150 M guest instructions per run, kernel sha256
`55109577…`:

| guest | through the kernel vs direct | container reads | NOR program/erase | RAM read before any write (rbw) |
|---|---|---|---|---|
| stock 1.12 | **equal** (main, decision point, end, SHARC, read requests); 14 RAM bytes differ, all the kernel's patch sites | 7 staged, 0 refused, 0 reach the host's copy; only the three 4 B `COKi` probes reach the chip | none (also with the maintenance bit set by the host, and with a `COKi` planted: answered as erased) | none by the guest; the positive control (the kernel's 4 B read of the flags word) found |
| stock 1.11 (`2af43e65…`) | **equal** (main, decision point, end, SHARC, read requests); 14 RAM bytes differ, all the kernel's patch sites (1.11's own) | 7 staged, 0 refused, 0 reach the host's copy; only the three `COKi` probes reach the chip | none (also with the maintenance bit set by the host, and with a `COKi` planted: answered as erased) | none by the guest |
| Wishes v0.71.1 (`697cbd0b`) | MMIO, SHARC and read requests equal; the decision point 6 instructions later (as in stage 2); 18 RAM bytes differ: the 14 patch bytes, 3 in `mt_read`'s stack frame, and `0x46aff01b` | 7 staged, 0 refused, 0 reach the host's copy, none reach the chip in 150 M | none | 48 B, both Wishes' own: the SAFE MODE kernel's RAM mark (`0x476F8000`, 32 B, read at every boot by design) and the CPU meter's counters (`0x46aff00c..1b`, `mtr_switch` counts context switches into them before anything clears them: the differing byte). Not the kernel's; the meter's counters should be cleared before its hook runs (a Wishes fix, not Multitone's) |

The Wishes guest sends nothing to the SHARC in 150 M instructions in either boot, so "SHARC equal" says nothing for it.
The flags word each guest is handed is read on its own stack at its entry (4(sp)): `0x80008404`, bit 5 clear, for both stock
guests, also when the host's word had it set (`0x80008424`). (The first 1.11 run read it at `0x40287A60`, stock 1.12's copy,
which on 1.11 holds a code address: a harness fault, fixed.)

- **P4** (hostile marks, images, ranges, versions, sites; 27 cases + the good control): **every case returns to the host
  before one byte of the host's image is written**, the mark wiped; the control boots the guest [V].
- **P8, the update RPC** on the stock 1.12 UI snapshot with the kernel's live patches (`emu_multitone_p8.py rpc`):
  `OsUpgradeStart` answered **"Could not initiate OS upgrade"** (status 1), the four `OsUpgradeWrite` refused, **0 NOR
  commands**. Control (`--control`, plain stock): `OsUpgradeStart` accepted (status 0), so the refusal is the kernel's.
  The control's own writes are not a write test (the run ends with `OsUpgradeEnd(0)`, a cancel): the NOR logger's
  positive control is its self-test, stock's erase called once, logged as 4 x `0xD8` in each P8 run [V].
- **P8, the UI fuzz** (2 seeds x 40 steps: taps, holds, encoder turns; 304 M and 291 M instructions, 57 frames each, no
  dead key): **0 NOR commands**; the two end screens differ (the keys moved the UI) [V].
- **Harness trap found:** the bench's `stock112dist/Digitone_II_OS1.11.syx` is stock **1.12** under a 1.11 name (same
  sha256 `7e5b8a73…`, mounted at the 1.11 path for older scripts). The first "1.11" run used it; the real 1.11 is
  `scratch/stock/Digitone_II_OS1.11_dist/` (`2af43e65…`). Stage 2 does not record which file its 1.11 row used; its
  numbers differ from its 1.12 row, but that is not proof.

**Still for the DN2 only** (no emulator can answer them):

- **U6**, the SHARC after the soft reset: the emulator's SHARC is a fresh model on every boot; whether stock's uploader
  brings a running SHARC back to its boot state is for the unit (SAFE MODE's reset already restarts with one running);
- **U9**, the eMMC card and the panel after the host touched them, and the boot screen shown twice;
- **U13**, PLAY held since power-on: whether the panel sends it unasked, and how soon after the link comes up;
- ~~**K2**, the RAM (the window and the mark) kept across our soft reset on the unit~~ **[V] on the DN2 2026-11-25:** v0.71.1-lp6, STOP held at power-on: SAFE MODE's mark at `0x476F8000`, written before our soft reset, was read after it (the DN2 came up in SAFE MODE: stock 1.12's start-up animation, then the empty project, A01 FM, 120 BPM). Camera, 0.2 s: bare logo 10.8 s, logo + "1.12" 12.0 s, Wishes main screen 16.8 s (STOP seen by the UI), our soft reset 18.2 s, stock's animation 22.0-25.0 s, SAFE MODE's main screen 25.6 s (**7.4 s from our soft reset to stock 1.12's main screen, ~3 s of it stock's animation**, which Wishes does not show). A cold power-on shows ~1.2 s of bare logo before "1.12"; the reboot after an install and our soft reset do not. SAFE MODE's question (O2) did not appear: a stub in this build;
- **U5**, the stopwatch: power-on to the main screen, stock 1.12 and a Wishes build flashed (the baseline). The emulator
  counts for the kernel's own part: `mt_init` and `mt_read` together ran 45,853,076 instructions on a stock 1.12 guest
  (the CRCs of the staged image and ranges, the copy, the staged reads), about 0.20 to 0.43 s at the stage-1 rates (106 to 224 M instructions/s) [estimate]; the CRC goes a byte at a time (table) over the 3.2 MB image, the copy a word at a time; their split is not measured (measured and cut since: "Stage 1 speed" below).
- What the 1.12 bootstrap leaves in the registers at its `jsr` (U1) is a static read, not a unit test; the kernel
  now hands every register but SP over as zero.

### Stage 1 speed (2026-11-25)

Emulator only (`scripts/emu_multitone_s1.py`, case chain, stock 1.12 as host and guest; instructions counted per
function and per call); nothing flashed. The chain's own instructions, stage 1's decision point to the guest's first
instruction, went from **254.7 M to 85.2 M** (-67 %; at 106 to 224 M instructions/s about 0.8 to 1.6 s less)
[V emulator]. No check was removed or weakened: every bound of the depacker, the container CRC, the section's byte
sum, the image CRC the mark carries and every check of the kernel after the reset run as before, on the same bytes.

| part | before | after | what changed |
|---|---|---|---|
| stage 1: the +Drive read (29 driver calls) | 0.48 M | 0.48 M | nothing (the emulator's driver; on the unit this is I/O time) |
| stage 1: container CRC (1,886,066 B) | 18.86 M | 8.49 M (with the uncached copy) | CRC 4 bytes a step, the copy through the uncached alias in the same pass |
| stage 1: section 3's byte sum (1,131,340 B) | 11.50 M | 2.89 M | a word at a time, two 16-bit lanes |
| stage 1: depack (3,196,288 B out) | 125.2 M | 36.0 M | `csrc/multitone/depack.S`: the state in registers |
| stage 1: image CRC (3,196,288 B) | 31.96 M | 14.38 M (with the uncached copy) | as the container's |
| stage 1: the two uncached copies, root write, mark | 10.17 M | < 0.01 M | the copies are in the CRC passes above |
| **stage 1, decision point -> soft reset** | **198.2 M** | **62.3 M** | |
| kernel: CRC tables | 0.02 M | 0.06 M | five tables (5 KB in the chunk's data); four since 2026-12-11 (4 KB, below) |
| kernel: container range CRC | 18.86 M | 8.02 M | the same CRC |
| kernel: image CRC | 31.96 M | 13.58 M | the same CRC |
| kernel: image copy over `0x40000400` | 5.59 M | 1.20 M | eight words a `movem.l` pair |
| **kernel, `mt_init` -> the guest's first instruction** | **56.4 M** | **22.9 M** | |

How, and how each is proven:

- **CRC-32** (`kernel.c` `crc32`, `mt_crc32_copy`): slicing by 4 on big-endian word reads, the CRC kept byte-reversed
  in the loop (the usual little-endian slicing with each word byte-reversed), a byte loop for an unaligned head and the
  tail; the word loop is inline assembly (17 instructions a word, 18 with the copy; GCC's `-Os` made 24). Proven: a
  Python model of the same steps equals zlib on 8,000 lengths and alignments; the compiled code in unicorn equals
  zlib at alignments 0 to 7 and lengths 0 to 39 and up to 65,536 (and the copy's bytes); the chain case checks every CRC end
  to end. **2026-12-11 (the kept stamp left the kernel chunk 640 B over the mark):** the byte table is gone; the CRC
  stays byte-reversed from the first byte to the last, and the byte loop indexes the byte-reversed T0 (`t0[r >> 24 ^
  b] ^ r << 8`), so four tables, 1 KiB less. Proven again the same way: the Python model equals zlib on 3,000 random
  lengths and alignments, and the compiled kernel in unicorn (ColdFire V4e) equals zlib on 378 cases (`mt_crc32` at
  alignments 0 to 7, lengths 0 to 39, 511, 512, 4,093 and 65,536; `mt_crc32_copy` with its copied bytes).
- **The copy through the uncached alias** now runs inside the container's and the image's CRC passes (each word read
  once, stored once through `+0x08000000`, as before rounded up to a whole word). The container's copy is made before
  its CRC is known: it writes the window only, and a container that fails is never used. No cache instruction is used
  (no CPUSHL: the cache geometry and its semantics are not documented in the repo or digikit; ACR0's copyback range
  `0x40000000-0x47FFFFFF` is, digikit `docs/findings/01-container-and-patching.md`).
- **The depacker** (`depack.S`, ColdFire assembly; `stage1.c` calls `mt1_depack`): the same format and the same
  bounds, each at the same step, each returning 0 (a byte past the end, a literal past the output's end, a gamma over
  0x02000000, an offset of 0 or before the output, a copy past the output's end, the end marker not at the stream's
  end). Proven in two steps: (1) the C version of the register-held state (kept as the test reference) equals the
  first version on the real stream and 200,005 mutated, truncated and random streams, compiled natively under
  AddressSanitizer: equal return values, equal whole output buffers, no access outside the buffers; (2) the assembly
  equals that C version, both run as ColdFire code in unicorn, on the real stream, the output bound at its length,
  one less, one more, 1,000 and 0, five truncations, a byte after the end marker and 3,000 fuzzed streams, with every
  read of the input and every write of the output checked against the bounds. Its profile: 291,561 matches (2,830,072
  bytes copied, two a step), 366,216 literals, 1.41 M gamma steps; what is left is the format's own work and the
  bounds checks.
- **The byte sum**: two accumulators of two 16-bit lanes each (`v & 0x00FF00FF`, `(v >> 8) & 0x00FF00FF`), folded
  every 128 words; equal to a byte loop at alignments 0 to 7 and many lengths (native and unicorn) and on 1.13 MB of
  `0xFF`.
- All six stage-1 cases pass (chain: run 2 equal to the direct boot at main, the decision point and the end, SHARC
  and read requests; stop, play, nopick, badcrc, fallback); P3's `hostile` (the 27 cases and the control) and
  `kernel` runs pass; the kernel's code passes `check_coldfire.py` (no scale-8 addressing).

Costs: the chunk grows from 4,916 B to 9,708 B (code and constants 3,220 -> 3,916 B; the CRC tables are zeros in
its data until `crc_init` fills them), so stock's loader takes about 3,600 instructions longer to place it at each
boot. A bad-CRC slot now returns to stock at 35.9 M instructions (46.3 M before).

Not measured: any time on the unit. The kernel's half runs before stock turns the data cache on (the comment in
`kernel.c`; not checked here), so there each word read is a DDR access: reading 4 bytes a step instead of 1 should
matter more on the unit than the instruction counts say, but that is not measured.

### Stage 1: what it does, on the screen (2026-11-25, branch `claude/mt-ui`)

The User: *"it should put on screen what it does. like 'booting stock firmware.'"* At the decision point
(`mt1_late`, `csrc/multitone/msg.c`):

| case | the screen (centred, upper case) |
|---|---|
| a chain (the pick's header, v1 or v2, read; before its container, or its image and ranges) | the boot frame (2026-11-28, below): `MULTITONE` / `0.0.1 YYYY-MM-DD` over the bar, `BOOTING SLOT n` / the slot's name under it |
| pick 0 (the root's, or `1.12 + MULTITONE` in the PLAY menu) | `MULTITONE` / `0.0.1 YYYY-MM-DD` / `BOOTING` / `1.12 + MULTITONE`, no bar (the User, 2026-11-28: stock's own start-up has no step to move it, it would look stuck) |
| STOP held | `1.12 + MULTITONE` / `0.0.1 YYYY-MM-DD` / `RECOVERY MODE`, no bar, one frame (the User, 2026-11-28; before: `1.12 + MULTITONE` alone) |
| the pick failed twice (fallback) | `MULTITONE` / `0.0.1 YYYY-MM-DD` / `SLOT n NAME FAILED TWICE` (or `SLOT n NAME` / `FAILED TWICE` when over 21 characters; the name trimmed as on the booting screen) / `BOOTING` / `1.12 + MULTITONE`, no bar (2026-11-28; before: the name / `FAILED TWICE:` / `1.12 + MULTITONE`) |
| PLAY held | the FIRMWARE list, drawn there (since 2026-11-26, the fast menu: `docs/design/multitone/multitone-list.md` section 9); then a chain's boot frame, pick 0's frame, or a blank screen as stock goes on (NO, the timeouts) |
| no +Drive, no root, a bad slot header | nothing (stock's logo stays) |

A chain whose container or image then fails (v1: CRC, depack; v2: the image's or a range's CRC) leaves the boot frame up while stock goes on, until
stock's next panel draw.

**The boot frame (the User, 2026-11-28).** Multitone has its own version, `0.0.1` (`s1.h MT1_RELEASE`), and build
date (the source commit's, `MT1_DATE`, recorded in `multitone_code.json` as `mt_date`). Every line centred, the bar at
the same rows in both halves:

| rows | stage 1 | the guest (Wishes) |
|---|---|---|
| 7..13 | `MULTITONE` | its own name, `WISHES` |
| 17..23 | `0.0.1 YYYY-MM-DD` | its own `<version> <YYYY-MM-DD>` (`guestbar.c` `'MTGL'`, compiled in) |
| 28..35 | the bar (frame rows 28 and 35, filled 30..33; pages 4 and 3: a bar update is 28 groups) | the bar, going on from where stage 1 left it |
| 40..46 | `BOOTING SLOT n` | (nothing) |
| 50..56 | the slot's name as stored, its trailing version and date words dropped (`WISHES 0.76.1 11-28` -> `WISHES`) | (nothing) |

**How it draws [R].** Stock's UI is not running there, but stock's panel link is: the boot routine opens the panel
UART at `0x400ceeb6` (156,250 baud) and sends its first commands through `0x4000220c`, stock's sender into a 4 KiB ring
that eDMA drains (`0x4058e5bc` busy, cleared by its interrupt `0x40001d..`). The message goes out as stock sends a
whole frame (`0x40131f54`): 128 groups (8 columns of one 8-row page) through stock's group sender `0x40131f04`
(the panel mutex `0x4058e5f0`, `0x10|page`, the column, 8 bytes), then stock's show `0x40131eec` (`0xB8`): 1,281 bytes,
queued at once, about 82 ms on the wire. Each group is also written into stock's BACK buffer (`*0x402a10cc`), the
frame stock holds as "on the glass", so stock's next diff (`0x40131fd2`) sends every group the message changed. The
glyphs are a 5x7 font of our own (`mt1_font`, 0x20..0x5F, 320 B; lower case shown as upper case; the font and the texts are kept in `.data`, outside what the gate's ColdFire check reads as code: in `.rodata` the text `STOCK 1.12 (STOP)` decoded as a scale-8 `movel`): stock's fonts are
reached through its UI's font registry (`0x44508ee0`), which nothing at the decision point uses [I: not checked
whether it is set up by then]. Before our soft reset `mt1_panel_quiet` (2026-11-27, was `mt1_show_drain`, which
waited for the ring only) waits as stock's own reset does: the ring idle, then UART8's transmitter empty (TxEMP),
at most 150 ms by DMA timer 0 and a bounded count of polls, then masks interrupts, so the reset never cuts a group
(`docs/research/coldfire/guest-hang-2026-11-27.md`, cause A; every RCR write of ours calls it,
`scripts/check_panel_quiet.py`).

**Measured [E, emulator]:** composing and queueing the frame: 109,643 to 169,090 instructions (with the copy into BACK) (1, 2 or 3 lines;
about 0.5 to 1.5 ms at the stage-1 rates of 106 to 224 M instructions a second). The drain: 0 on the unit when the
DMA is done [I]; in the emulator the DMA's completion is not modelled, so it runs its whole count of polls (20 M
instructions, the chain cases only). STOP held: stock's next panel draw (a `panel_diff`, no whole-frame send first)
came 288.8 M instructions after the message (the DSP upload 37.8 M of it): about 1.3 to 2.7 s at those rates, so the
message is up that long [estimate]. Proof: `scripts/emu_multitone_s1.py` records every group sent before run 1
stops (the glass) and checks it equals the frame rendered from the chunk's own font table, one show, and stock's BACK
equal to the glass, in every case (the others: nothing sent); with format v2 merged (branch `claude/mt-testA`),
`chain2` and `badimg2` show the boot frame with the v2 header's name, `badhead2` (refused header) nothing; the gate writes the PNGs (`screens/`).

Not verified on the DN2: the message on the real panel; that the panel controller takes a whole frame at that point
of the boot (stock sends its own commands there, not a frame); how long it stays up.

### Stage 1 speed, round 2 (2026-11-25): slot format v2 and the data cache in the kernel's half

Emulator only (`scripts/emu_multitone_s1.py`, stock 1.12 as host and guest; instructions counted per routine of the
kernel's link map); nothing flashed, the DN2 not touched. The User's measurement on the DN2 before it (DTIM0,
132 MHz, stage 1 s1c chaining Wishes): stage 1's work 0.71 s (read 2.06 MB 0.125 s, CRC + byte sum + unpack 0.42 s,
image CRC + copies + reset 0.17 s), after our reset to the guest's loader 2.02 s, the whole chain 8.2 s against
5.3 s direct.

**Format v2: the MAIN OS stored unpacked.** A slot in format v2 (`csrc/multitone/s1.h` `struct mt1_slot2`, 128 B
header) holds the MAIN OS image exactly as stage 1 v1 unpacks it, then every byte of the container but section 3's
stored bytes (its header and table, sections 5, 2, 4, 7, 8, as they sit), in up to 4 ranges, each with its CRC-32.
The unpacking moves to the Mac (`scripts/mt_slot.py`, `mt_cli.py install`) and the page
(`site/wishes-multitone.js`), with stage 1's own checks: `main_os` (the table, dest, stream length, byte sum)
and depack.S's bounded depacker, step for step. Stage 1 reads the header, the image into the window's image part
and the ranges into its container part, takes each one's CRC with its copy through the uncached alias (as v1), and
builds the mark from the header (image CRC, one mark range per slot range at `0x80000 + off`). Nothing is unpacked
at power-on. v1 slots stay readable (stage 1, the list and the receiver take both); the receiver speaks protocol 2
(`BEGIN2`, cmd 8, the same bounds as stage 1: `mt1_slot2_room`), and the page and `mt_cli.py` send v2 only to a
receiver of protocol 2.

| part (stock 1.12 guest) | v1 | v2 |
|---|---|---|
| bytes read from the +Drive | 1,886,066 (3,684 sectors) | 3,951,136 (7,718 sectors: image 3,196,288, ranges 16,336 + 738,382) |
| stage 1: the read (stock's driver) | 0.59 M | 1.11 M |
| stage 1: CRCs with the uncached copies | 22.87 M (container + image) | 17.78 M (image + ranges) |
| stage 1: byte sum + depack | 2.89 M + 36.00 M | none |
| **stage 1, `mt1_late` -> soft reset** | **62.41 M** | **18.95 M** (-70 %) |
| kernel: CRCs (image + staged ranges) | 21.60 M | 16.79 M (0.75 MB of ranges, not the 1.89 MB container) |
| kernel: image copy | 1.20 M | 1.20 M |
| **kernel, `mt_init` -> the guest's first instruction** | **22.86 M** | **18.05 M** |

On the new build a v1 slot still costs 62.41 M / 22.86 M (round 1 + 717 and + 11 instructions). A rough
reading for the unit, from the measurement above, not a measurement: stage 1's CRC + byte sum + unpack + copies ran
at about 105 M instructions/s and the read at about 16.5 MB/s, so v2 should take stage 1's work from 0.71 s to
about 0.4 s (about 0.13 s more reading, about 0.43 s less computing); a Wishes guest's numbers differ by its sizes.
Installing takes twice the messages (7,718 for stock 1.12).

Proven [V emulator]: `chain2` (run 1 stages a v2 slot, the window's image equal to the gate's unpack, every range
where the mark says, the mark's CRCs the slot's; run 2: the kernel boots it, equal to the direct boot at main, the
decision point and the end, SHARC and read requests, and every guest read of its container answered from a staged
range: none refused), `badimg2` (an image byte changed after its CRC: stage 1 says `img_crc`, stock goes on,
nothing written), `badhead2` (a header whose CRC holds over bounds stage 1 refuses: `slot`), and the Wishes guest
as v2 (`s1:wishes2`). The Mac's depacker against depack.S run as ColdFire code (`scripts/emu_mt_depack_eq.py`):
equal outputs and equal refusals on section 3 of stock 1.12 and of Wishes at its length, one less and one more, and
on section 8 mutated 300 times at four bounds (2,406 cases). The page's v2 slot is byte for byte `mt_slot.py`'s on
stock 1.12 and Wishes v0.54.2 (node, `scripts/web_mt_check.mjs container`). Not run anywhere: the receiver's
`BEGIN2` on a real Wishes (it compiles into `waverider_code.json`; the node model of guestrx.c takes the same
fields).

**The data cache in the kernel's half.** What the caches are at `mt_init`, read from the code and the reference
manual (NXP MCF54418RM rev. 5, chapter 6), not assumed:

- the bootstrap turns the caches on around its own depack of MAIN OS (`0x8000019e`: CACR `0xA508E000`, ACR0
  `0x4003E000`, ACR1 `0x0000E020`), then writes ACR0 = ACR1 = 0 and CACR = `0x0008C000` (`0x800001f6`) and jumps
  to MAIN OS; stock's start-up writes no cache register before `0x4000055a` (CACR `0xA50CE100`) and `0x40000564`
  (ACR0 `0x4007E020`), and a scan of the stage-1 build's MAIN OS finds no other CACR/ACR write but the kernel
  chunk's own. So `mt_init` runs with CACR `0x0008C000`: by table 6-3, BEC + IEC + SPA: **the instruction and branch
  caches on, the data cache off** (the comment in round 1 said "caches off": only the data cache is);
- reset clears CACR but leaves the cache contents (6.2.2, 6.4.6); an ACR's E bit resets to 0 (figure 6-5).

`mt_init` now, only when there is a mark: CACR = `0xA508E000` (the bootstrap's own value: DEC, DESB, DDCM = 10
cache-inhibited precise outside the ACRs, DCINVA, BEC, IEC, SPA, DNFB) and ACR0 = `0x4007E000` (stock's own range,
`0x40000000..0x47FFFFFF`, E, S = 11, **CM = 00 write-through**: a write always reaches the DDR and never allocates,
6.4.1.1.1; no line is ever modified, so nothing needs a CPUSHL). Before it returns (a mark that fails) or jumps (the
guest): NOP (empties the store buffer, 6.4.4.2.2), ACR0 = 0, CACR = `0x000CC100` (the bootstrap's value before it
jumps to code it loaded, `0x8000763a`, and at its start, `0x8000062a`: the data cache off, the instruction and
branch caches invalidated and on), NOP. The guest therefore starts in the bootstrap's own hand-off state (CACR
`0x0008C000`, ACR0/1 0), with empty instruction and branch caches; its data cache holds only valid, unmodified
copies of the DDR, which its own start-up invalidates in the write that turns it on (`0x4000055a`, DCINVA).
Copyback with a full push was not taken: write-through needs no push, and the stage-1 values with SPA = 1 would
make CPUSHL search by physical address (table 6-10), not by set and way.

One thing this also closes: before it, `mt_init` copied the guest's image over `0x40000400` and jumped with the
instruction cache on and not invalidated, so lines of the host's start-up could still be in it at the guest's
entry (harmless only when host and guest start-up bytes are equal). Whether that ever happened on the DN2 is not
known.

Not measured: any time on the unit, for either change. The emulator has no cache model, so the cache change costs
it about 11 instructions in `mt_init` and shows no gain; on the unit the kernel's 18 M instructions read the window,
the CRC tables and the image through the data cache instead of one DDR access a word read (the instruction cache
was already on). The
kernel has no timestamps (DTIM0 is stock's after its start-up; whether it runs at `mt_init` is not known), so the
User's stopwatch, or stage 1's `t_*` stamps against the guest's first ones, is what will tell. The gate on the build
(`ship_gate.py --profile stage1`, with a Wishes guest) runs every case above.

### Stage 1: the boot progress bar, shared with the guest (2026-11-25, branch `claude/mt-progress`)

The User: *"info of what is booting, the name of the firmware and a progress bar (the progress is shared between
phase 1 and 2... so wishes continues where multitone left the progress bar"*; the split *"by measured time"*.
`csrc/multitone/progress.h`, `msg.c` (linked into stage 1's kernel chunk AND Wishes' page chunk), `stage1.c`,
`kernel.c`, `csrc/safemode/normal.c`.

**The split, from the DN2's times** (stage 1 s1d chaining Wishes mts2 from a v1 slot, each boot from the bootstrap's
timer start): stage 1's decision point 1.52 s, its reset 2.23 s; after the reset the guest's loader 1.37 s, its
decision point 1.82 s, its first UI pass 5.33 s: 7.56 s in all. So the bar reads 20 % at stage 1's decision point,
30 % at its reset, 47 % at the guest's loader, 54 % at the guest's decision point, 100 % at its first UI pass.

| who, where | what it draws | the record (64 B at `MT_MARK + 0xC0`, CRC-32) |
|---|---|---|
| stage 1, decision point | the boot frame, the bar from 20 to 30 % over its own steps (each 64 KiB read, the CRCs, the depack for v1); a bar update sends its page alone (14 groups), only when stock's UART ring has room for it by stock's own test (`0x4000220c`), never a wait | written last, before the reset: pct 30, split 47, late 54, the name |
| the kernel, before the guest's `main` | nothing: no panel link yet (stock's panel UART is opened by MAIN OS's boot routine, `0x400ceeb6`) [R] | pct taken to its split when it boots a guest; wiped on every other boot |
| the guest (Wishes) `sm_late`, its decision point | its own name and version over the bar, at the record's `late` (2026-11-28: on the reset route 30, where stage 1 left it, so the bar resumes with no jump after the bootstrap's screen; the measured 47 / 54 are kept as `MT_PROG_T_SPLIT` / `MT_PROG_T_LATE` for a route with no bootstrap pass) | pct = late |
| the guest's first UI pass (`sm_poll`) | the bar at 100 % | wiped |

Stage 1 owns every number: the guest reads `split` and `late` from the record and bakes none in. The guest draws only
with a valid record AND the kernel's head at `MT_LOAD` saying it booted this firmware: a direct boot draws nothing.

**Both routes (Test B, with the chain without the reset).** Stage 1 draws the bar to 30 % and writes the record
(through the uncached alias) before `mt1_show_drain` (since 2026-11-27 `mt1_panel_quiet` in `reset_with`), which runs once before either route: the bar's last page is out
of stock's UART ring before nobs.c's quiesce stops the eDMA and resets UART8. The record sits outside the 112 B of
the mark (`nobs_mark` on the route without the reset; nothing wipes it), and the kernel's `boot()`, shared by `mt_init`
(after the reset) and `mt_boot_staged` (without it), takes it to the split, so the guest finds the same record either
way. `emu_multitone_nobs.py` checks it at the guest's first instruction (47 %) and at the end (54 % for a Wishes guest,
which drew its decision point's bar; its direct boot gets the same kernel bytes, so P-N2 still compares the whole
run). On the DN2, `scripts/mt_state_read.py` reads the route, the 14 stamps and the record over PEEK.

### The guest's bar, and the logo (2026-11-26, branch `claude/mt-logo`)

The User: *"lwd3 progress bar did not progress"*, *"it just sits at 60% i would say and then the ui appears"*; *"when
booted from multitone bootloader, a multitone firmware should not display the elektron logo, but just the toolbar.
and for wishes you can for me remove this logo"*.

**Where the logo comes from [R].**

- **MAIN OS: stock 1.12's start-up animation**, the Elektron logo as a tunnel. The boot routine starts it right after
  the decision point and the DSP upload: `0x400cf118 jsr 0x400cedc6` (the boot flags' bit 5, `0x40287a60`) gives the
  skip flag, `0x400cf126 jsr 0x400d3920(skip)` starts it. Unskipped, `0x400d3920` creates the intro task
  (`0x400d3eea`, prio 7: one of the animations in the table at `0x4028c694`, `{routine, frames}`, the logo's 175
  frames, picked at random against two rare others), sets PIT3 (vector 208 -> `0x400d2ca4`) as its frame clock, and
  the UI task waits for its end (`0x4002ed50 jsr 0x400d39da`). Skipped, it posts the intro's "done" semaphore at once.
  **Wishes skips it on every boot since 2026-11-10** (`dnfw.waverider.coldfire` NOINTRO: the flag forced to 1 at
  `0x400cf11c`), a guest boot included: Wishes' MAIN OS draws no logo.
- **The bootstrap (section 2, never changed): its own boot screen, at every boot, before MAIN OS starts.** Read at
  `0x80000c68..0x80000d6c` (section 2 at `0x80000400`): two panel commands (`0x60`, `0x02`) through its polled UART8
  sender `0x80000fda`, a cleared frame, a glyph from its font table `0x80005ef8` drawn at (0, 0) (`0x8000188e`), the
  OS version right-aligned (`0x80005440`, `0x80001b94` its width, `0x800019ce`), section 5's text, a fixed
  160-byte image from `0x800063a0` ORed into its frame (`0x80001a04`), then `0x80001ab4`. The DN2 agrees: after a
  reset the logo with "1.12" is on the glass within 0.2 s (U5), while MAIN OS starts only after the bootstrap's flash
  read, depack and 300 ms wait (about 1.2 s).

So a guest boot by the **reset route** shows: stage 1's boot frame and bar, our soft reset, the bootstrap's
screen (the logo and 1.12) for about 1.6 s (from the reset to the guest's decision point, 1.82 s on the DN2), then the
guest's frame again from its decision point. No firmware can take that logo away: the bootstrap draws it before any
of ours runs, and the guest's panel link exists only from MAIN OS's boot routine (`0x400ceeb6`), just before its
decision point. **The no-reset route has no bootstrap pass**, so no logo: stage 1's frame stays on the glass until
the guest redraws it at its decision point, then the bar goes on to the UI.

**Why the bar sat.** From the guest's decision point (`late`, 54 %) to its first UI pass (100 %) nothing drew: that
stretch is the DSP upload (dn7_late: the program read from the +Drive's copy, or on a new build's first boot decoded
from LZMA, about 245 M instructions, and its copy written; then sent to the SHARC), the working project's read, and
the tasks' and the UI's start.

**What changed** (Wishes only; stage 1 is byte for byte unchanged): `csrc/multitone/guestbar.c` advances the bar
through that stretch, from the decision point's percent B to 100:

| point | bar (of the stretch B..100) |
|---|---|
| the DSP program read (each 64 KiB) or decoded (each 32 KiB of output) | 0 .. `MT_PROG_G_DSP` by bytes |
| the upload done (`dn7_late`, now `jsr` the uploader, then `mt_prog_uploaded`) | `MT_PROG_G_UPLOAD` |
| the first UI pass (`msg.c`) | 100 % |

Each step sends only the bar's row (`mt1_bar`: 14 groups and a show), only when it grew and stock's UART ring has
room, only on a boot whose decision point drew the guest's frame (a valid record, the kernel's word), never after the
UI pass; the record is not rewritten (its `pct` stays `late`: `emu_multitone_nobs.py` checks it). `mt_bar_t` keeps
the DMA timer 0 count at the DSP program's end and the upload's end, beside mtprobe's `t_late` and `t_ui`, so a PEEK
gives the unit's own split.

**The split, from the emulator** (stage 1 chaining this Wishes guest, a blank +Drive so the program is decoded; guest
instructions from its entry): decision point 27.5 M, the DSP program in (decoded, its copy written) 313.4 M, the upload
done 332.9 M, the UI task past its start 601.4 M. So `MT_PROG_G_DSP` 50 and `MT_PROG_G_UPLOAD` 53 (% of the stretch):
from 54 % the bar runs to 77 % through the decode and 78 % at the upload's end, then 100 % at the UI. On a boot that
reads the +Drive's copy the DSP part is short and the bar crosses it quickly. Instruction counts are not time (the
boot's waits count too): the stamps above, on the DN2, give the real split. In `s1:wishes` (150 M guest instructions)
the guest shows 12 frames, 54 to 65 %, each checked against the frame msg.c composes.

**The bar through stock's boot (2026-12-02, branch `claude/guestbar`).** The User: *"the progress bar in wishes stops
at about 70%, and then we go to the UI after a pause"*. Measured in the emulator (stage 1 chaining this Wishes guest,
`emu_guest_long.py`'s two chains: a blank copy, so the DSP program decoded, then a boot that reads the copy the first
wrote, as every later boot on the DN2; guest instructions from the decision point, sampled every 20,000 with the call
stack read from the stack):

| | decoded | copy read |
|---|---|---|
| the DSP program in | 287.8 M | 18.9 M |
| the upload done (the bar stood here: 30 + 53 % of 70 = 67 %) | 306.9 M | 38.0 M |
| the first UI pass | 577.8 M | 308.9 M |

So on the DN2's usual boot the upload ends 12 % into the stretch and the other 270.9 M instructions (88 %) moved
nothing. They are the same on both boots, all in the boot task but the last 12 M, and none waits on the +Drive or the
SHARC (two +Drive reads at their start, the next at the UI task's start): stock 1.12's boot routine depacks its
default project (`0x400cf160 jsr 0x40136820`, aPLib, 45.1 M) and loads it (`0x400cf16e jsr 0x400bb3c0` ->
`0x400e2be6`): five format steps (`0x400e2830`, from 45.2, 60.5, 75.8, 91.2 and 116.8 M; each a conversion and a
12.9 MB copy), its 275 items read (`0x400e18e6`: settings, 128 patterns 141.9..179.7 M, 129 kits 180.2..238.4 M, 17
songs) and stored (`0x400e15f8`, 239.1..259.1 M), then the UI task's start (259.5 M) to its first pass (270.9 M).
Stock reports that load's progress itself (`0x40188382`, a `std::function(done, total)`), but the boot passes an empty
one. The instruction counts are not the DN2's time (the emulator counts instructions, not cycles; copies and the
depack may run at another speed per instruction than the rest); mt_bar_t stamps four of these points on the unit
(below). Not seen here: what a real working project on the +Drive adds (the emulated card is blank but for the root
and the slot).

**What changed** (Wishes only; stage 1 byte for byte unchanged, `gen_multitone_code.py --check`): the bar runs in per
mille of the stretch (`progress.h`), the DSP part by bytes with its own share for each route (decoded 498 / upload
531; read 61 / 123: `lzma7.c` calls `mt_prog_decode` before it decodes), then from the upload to 1000 by the measured
shares of the 270.9 M: the depack done and the format steps 2..5 begun (`guestbar.S`: five of stock's `jsr abs.l`
there go to stubs that call `mt_prog_at(k)` and jump on into stock's routine, the stack as the caller left it:
`dnfw.waverider.coldfire` `BAR_SITES`), each item read and stored (`csrc/wishes/item.c`'s `item_load` and
`item_save`, which Wishes already runs on every pattern, kit, song and settings: `mt_prog_item`, by count over 275
each), 100 % at the UI pass. Everything else as before: only when the bar grew and the ring has room, never a wait,
the boot task only, nothing after the UI pass (every step returns at its first test on later project loads and on
any boot that is not a guest's). `mt_bar_t[4]`: the program in, the upload done, the depack done, the last of the
275 items stored.

**The check** (`emu_guest_long.py --mode guest2x`, the stage-1 gate's `s1:guest2x`, `bar_checks`): in both chains
every frame from the upload to the UI pass a bar, only rising, no wait longer than 20 % of that stretch (by
instruction count), at least 95 % just before the UI, 100 % at the UI pass.

### Stage 1: the fast PLAY menu (2026-11-26, branch `claude/mt-fastmenu`)

The User: *"can the play menu stop or pause the boot of the firmware and appear as soon as possible? ... in play mode,
we have a different boot sequence to reach the menu as fast as possible"*. PLAY held at power-on: `mt1_late` scans the
+Drive (`list.c`) and runs the menu (`csrc/multitone/menu.c`) at the decision point itself, drawn as the boot
messages are (stock's panel sender, stock's BACK kept equal to the glass), the keys read from stock's button state,
which stock's panel interrupt keeps there. YES on a firmware writes the root (pick, pending 0, tries 0, last why
PLAY) and goes straight into the same chain as a power-on pick (`stage1.c` `chain`): no boot of stock between. NO,
the last row `1.12 + MULTITONE` (pick 0 written when the root held another) and 60 s without a key let stage 1 go on. The stock-UI list and
the list's part of the UI-loop edit are gone (merged with shared data, `0x4002e464` stays for the member's UI work
only: `s1member.c` `mt1_poll`, the shared-data plan 14.2). The design, what in stock could mind
the wait (read and measured), and the proof: `docs/design/multitone/multitone-list.md` section 9.

### Stage 3, proposed (not started): Wishes as host, stock 1.12 the only guest, BOOT ONCE

The first build that reaches the unit: a Wishes test build carrying the kernel (the C of stage 2b, its pre-main half
at the loader's first CODE chunk, its normal half at the eMMC-ready point `0x400cf0f2`), the Multitone root and one
slot in `0x4D8000..`, and stock 1.12 (the User's own `.syx`) as the only guest, booted once from a choice, every
power-on back to Wishes. It is gated as every build (`CLEARED TO FLASH`), with P1/P3/P4/P8 re-run with **Wishes as
host** (the RAM a Wishes host leaves under a stock guest: stage 2 found stock reading nothing it did not write when the
flags word is right, stage 2b's trace confirms it on 1.12: no guest read of RAM nobody wrote). Decisions the User makes before it is built:

1. **How stock 1.12 gets onto the +Drive:** the receiver `7D 03` with the builder page sending the User's stock file
   (checked against Elektron's published sha256; about 3,600 SysEx messages of 512 B for its sections 3 + 7 + 8, time not
   measured), or another route the User prefers.
2. **Stored form:** packed as in the `.syx` (1.84 MB; the host depacks section 3 with stock's aPLib before the reset)
   or unpacked (3.2 MB more to read, no depack). The test kernel takes an unpacked image either way.
3. **How BOOT ONCE is asked:** a BOOT entry in Wishes' settings, PLAY held at power-on (unproven on the unit, U13), the
   page's "boot slot once", or several of them; which comes in the first build.
4. **The working project on the way to stock (Q7):** stock 1.12 reads the shared working state itself (Wishes' machine
   types clamped, as 1.7 notes), or the host makes stock start on an INIT project (a third patch in
   stock, more to prove).
5. **SAFE MODE in that build:** kept as today beside the kernel (STOP at power-on), with its stock-DSP path dropped
   (Q8), or kept unchanged until stage 3 is proven on the unit.
6. **The `COKi` move:** stock as guest never moves an old working state out of the flash (the kernel answers erased
   flash); Wishes as host moves it at its next boot as stock does. Accept, or refuse to stage a guest while a `COKi`
   is present.

---

## 2. The shared data rule

### 2.1 The firmware id registry

**A plain text file in a public repository** [S], the kernel's own repository (2.7, 3.4), one line per firmware,
assigned first-come by a pull request, never reused:

    # number  id    name               home (public repo)      machine types  stock base  +Drive ranges (sectors)            RAM ranges
    0         STOK  Elektron stock     -                       0..17 (stock)  any         below 0x5D8000                     BSS
    1         MBK1  multi-boot kernel  w0ts/multitone          -              -           0x4D8000..0x5D7FFF (1.7, Q5)        0x476F8000..0x47700000, 0x47800000..0x47FFFFFF
    2         DPAT  dn2mk2 (upstream)  De-Pattern/dn2mk2-firmware  18..49     1.11        (its own list, below)              (its list)
    3         WISH  Wishes             (Wishes' repo)          50..62         1.12        0x5D8000..0x5FFFFF                  0x4670c000..0x47800000

(The numbers, the machine-type blocks and the ranges in this sketch are proposals, not agreed; the stock machine-type
count is to be read.)

- **number** (u16, 1..0x3FFF): what the records carry (2.4). 0 means stock, never a firmware's section.
- **id** (4 ASCII letters): what the directory and logs show.
- **machine types**: the block of machine-type numbers the firmware may give its engines. The type number is stored
  in stock's own sound bytes, so two firmwares that give one number to two engines make a sound play the wrong engine
  in the other firmware. It already happened: upstream v0.59 took 18..20 for FM+, which older Wishes builds had used
  for PLAITS, TB303 and SOPHIE, so those sounds load as FM+ (the User's decision 2026-11-18: Wishes moved to 50..55,
  no conversion). The limits: stock's LOAD bound is a `moveq` (up to 127, `docs/design/machines/machine-types.md`), the DSP's machine
  lookup has 63 words (types up to 62).
- **+Drive ranges and RAM ranges**: section 2.3.
- **stock base**: the stock OS the firmware's MAIN OS is built on.

Who keeps it: the kernel repository's maintainer merges a line after checking it overlaps no other line; a member's
gate refuses a build whose declared ranges or types differ from its registry line (a static step, like
`safeboot-table`). Q2 asks who maintains it and where it lives.

### 2.2 Ranges are owned by formats

Wishes already shares data with upstream on purpose: "an upstream feature we take keeps upstream's place, so its data
is the same on both firmwares" (`docs/research/coldfire/memory-map.md`). Its tunings, PERFORM, bank lists, the pool image and the
library sit at upstream's places, in upstream's formats. So a range belongs to a **format** (a magic, a version, an
owner who defines it), and any firmware that implements that format exactly may read and write it.

The registry therefore carries a second table, **formats**: format id (the magic, e.g. `DN2Q`, `DN2L`, `DN2W`),
owner (firmware number), its ranges, its document. A firmware's line lists the formats it implements. The rules:

1. a firmware writes only stock's own store (through stock's own code) and the ranges of formats it implements;
2. a format's owner alone changes its layout; a version bump is the owner's, and a reader that does not know the new
   version leaves the range alone (no write);
3. a firmware that does not implement a format never reads it as anything else and never erases it, except through
   a whole "erase all mod data" that the kernel offers and names as such;
4. a range moves only with a one-time copy on the unit by its owner (`dmove.c`'s pattern: copy whole records, set a
   bit in a move record, never write the old place);
5. **one sector, one owner**: no sector holds bits of two owners. Today's settings sector `0x6FF000` (`DN2S`,
   upstream's place) carries Wishes' bits 1..3 beside DIRECT JUMP's bit 0 (`docs/research/coldfire/memory-map.md`): under this rule
   Wishes' bits move to a settings sector of its own.

### 2.3 Where each firmware's ranges are

Today (from `docs/research/coldfire/memory-map.md`, v0.69.2) [D]:

| range | owner (format) |
|---|---|
| below `0x458000` | stock's slot store (projects, presets, kits, the working project, MRAM) |
| `0x458000..0x5D7FFF` | stock's factory buffer |
| `0x5D8000..0x5FFFFF` | Wishes (`DN2W`, `DN2I`, `DN2M`, `DN7C`, `DN2B`, `DN2V`, and `DN7S` on `claude/dualboot`) |
| `0x600000..0x6FFFFF` | upstream (`DN2Q` pool image, `DN2J`/`DN2K` lists, `DN2T` tunings, PERFORM, bank lists, `DN2X`, `DN2S`, folders) |
| `0x700000..` the device's end | upstream's library (`DN2L`), first-fit from its data start up to the device's last sector (`lib.c`) |

The proposal [S]:

- **the kernel's root and stage-1 image store** come out of Wishes' range (1.2), so no other owner is asked to give
  anything for stage 1;
- **new firmwares** need room, and only the library's far end is large and unused on most units. The library already
  allocates first-fit from the bottom; a **ceiling** it respects (e.g. the device's size less 1 GiB, rounded down to
  a 1 MiB boundary; the device is 48,340,992 sectors after the factory reconfigure, 61,120,512 before
  (`docs/research/storage/drive-storage-research.md`), so the ceiling is computed, never a constant) would free the top for the
  kernel's image store and for new members' ranges, assigned from the top down. This is upstream's format; it needs
  upstream's agreement (Q5). A unit whose library already holds samples above the ceiling keeps them; the kernel
  never takes a sector a `DN2L` extent names;
- every member keeps `_Static_assert`s against its neighbours in its C, as Wishes does today, and the gate step P6
  checks every write.

**Warning, measured on the DT2 [D]:** the Digitakt II keeps a real filesystem (`ekFS`) from sector `0x5D8000` to the
device's end (`docs/research/storage/drive-storage-research.md`). If Elektron ever brings it to the DN2, every mod range would be
inside it. No registry can prevent that; a stock release that does it is a reason to stop every member before its
next build.

### 2.4 Per-item records: one shared envelope

**Today [D]:** each stored item (sound 359 B, kit, pattern, song, project settings) has exactly one free place for a
14-byte link (`docs/design/system/wishes-record.md`: the sound's lane ids 4..28, kit bytes 10,416..10,429, a pattern's last unused
lock record, song 2,900..2,913, project settings 544..557). Stock's saver writes the sound's lane as zeros; Wishes'
save hook writes its link over them. The link names a content-addressed record (two xxHash32), filed in one sector
cell. Unknown tags are kept byte for byte; tag bit 15 is "must understand" (`WT_MUST`: a record with such a field this
build does not know is read-only here); bit 14 is "tied to the stock part".

**The problem with many firmwares:** there is one free place per item, so a second firmware with its own link would
overwrite the first one's at its next save. So the link and the record become **shared**, owned by the kernel:

- **The link** stays 14 bytes, `'W'`, link version **2**, the hash, length, check. Version 1 links (Wishes' today)
  stay valid: they are read as "a record whose fields are all Wishes' (number 3)".
- **The record** (envelope) is TLV as today, sorted by tag; at the top level **one field per firmware number** (tag =
  the number, bit 15 MUST, bit 14 tied to the stock part), its value that firmware's own TLV. Number 1 (the kernel)
  holds the shared fields (2.5).
- **A firmware edits only its own section** and keeps every other section byte for byte; the hash then changes, the
  new record is filed, the link rewritten. This is `tlv.c`'s rule one level up.
- **The cells** (`DN2W`, 92,160 at `0x5D8000`) become the kernel's format, shared by all members (they are content
  addressed, so a record written by any member is read by any other). A record larger than a cell (488 B today)
  needs a chain or a larger cell: to design when a member needs it.
- **A firmware without the kernel library** (stock, an upstream build without it) still zeroes the lane at its save:
  the item's link is lost (its cell stays, orphaned, and is found again if a copy with the link comes back). The
  kernel cannot prevent that; the UI warns about it (2.6). For upstream to keep links, its save and load need the same
  hooks on 1.11 (sites to find).
- **Per-slot data** (upstream's per-project lists, tunings, PERFORM, bank lists, keyed by the project's slot number,
  not by a link) does not follow a project that is copied or moved, and stays with the slot when another firmware
  saves a different project there. The rule [S]: each per-slot record carries the project's identity (a random 64-bit
  project id kept in the kernel's section of the project's envelope), and a reader that finds a different id treats
  the per-slot record as stale.

### 2.5 How a project records which firmware made it

The kernel's section (number 1) of the **project settings' envelope** (`WI_PROJECT`, the link at stored 544..557):

| field | |
|---|---|
| `PID` | the project id (2.4), set at the first save by a member |
| `MADE` | firmware number, version, the first save |
| `LAST` | firmware number, version, the last save |
| `USES` | the firmware numbers whose sections are anywhere in the project (sounds, kits, patterns, songs) and whose machine types its sounds use, each with "MUST" if any of its fields is MUST |

`USES` is rebuilt at each project save by the saving member (it walks what the project's save writes, which the
member's hooks see already). A project saved by stock or by a non-member has no envelope: it reads as "stock or
unknown".

### 2.6 What the user sees when opening a project from another firmware

At the project LOAD hook (`0x400df58c` on 1.12, where Wishes already hooks), the kernel compares `USES` (and, for a
project without an envelope, the machine types its sounds carry against this firmware's block and the registry's
blocks) with what this firmware runs:

| the project | the user sees | what this firmware does |
|---|---|---|
| made and saved by this firmware, stock, or only by firmwares whose sections are not MUST and none of whose machine types it uses | nothing | normal |
| sections of a firmware this one does not run, none MUST | a short notice: "HAS DATA FROM <NAME>: KEPT, NOT USED" | keeps them byte for byte; normal saves |
| MUST sections, or sounds with another firmware's machine types | stock's ConfirmWindow: "MADE WITH <NAME> V<x>" / "OPEN READ-ONLY? Y/N" | YES (recommended): the project's SAVE is refused with a message ("READ-ONLY: SAVE AS A NEW PROJECT"), the working copy still works; NO: opened normally, with a second line "SAVING LOSES <NAME>'S SOUNDS" |
| a project last saved by a firmware on another stock base (U8) | the same question | read-only unless U8 shows the storage formats are the same |

Why read-only: stock's LOAD clamps an unknown machine type (the bound Wishes raises, `WR_LOAD_BOUND`), so a sound of
another firmware's engine is changed when it is loaded, and the change is written at the next save. Records are kept
(2.4), but the sound's own stock bytes are not. The name shown comes from the directory on this unit (installed
firmwares) or from the registry table compiled into the kernel; else "FIRMWARE <number>".

**What stage 1 (stock 1.12) does, as built (2026-12-04, branch `claude/s1-readonly`).** One notice: the slot check's
(`csrc/mtdata/slotchk112.c`, the User's decision of 2026-11-25). On stock's LOAD from a slot, before anything loads, the
slot's MTWS stamp is read; stage 1's open list is stock's own (Elektron . DN2 1.0..1.12), so a project a Wishes build
stamped is not listed and stock's ConfirmWindow asks, whole and the top view, `MADE WITH WISHES 1.0` /
`OPEN READ-ONLY? Y/N` (the stamp's LAST: name and version, `M.m[.p]`). **YES:** the project loads and plays; that slot
alone is read-only until power-off (stock's `MmcFs::isWriteProtected` answers 1 for it: SAVE over it is refused with
stock's own `WRITE PROTECTED`, nothing of the slot written); SAVE AS to another slot is written. **NO:** nothing loads;
the menu stays as it was. The working project at power-on has boot112.c's check and question (14.1 of the shared-data
plan). Under every load, the type guard's B2 (`csrc/multitone/s1type.c`): a Wishes sound stock maps to FM TONE is
stashed with a hash of its values, and saved with its own machine as long as it was not edited (a SAVE AS, a SAVE, the
power-off write if it goes through stock's sound saver: not measured).

- **Removed: B1** (v1.0, 2026-12-01..04): every project slot write-protected, the power-off bank deferred, and its own
  window `WISHES MACHINES` / `SAVING LOSES THEM`. Measured on v1.0.0 (`emu_multitone_typeguard.py --case project`):
  after the slot check's YES, B1 opened a second window over the loaded page, write-protected all 128 slots (SAVE AS
  refused too) and held the power-off bank at -1. The User (2026-12-04): "we had a perfectly okay notice before".
- **The power-off write is stock's again.** Nothing defers it: the read-only slot keeps the Wishes project as it was,
  and the working copy (the loaded project, playing) is written at power-off as stock writes it. The read-only mark is
  RAM only, so after a power cycle the working copy is a stock 1.12 project like any other; the Wishes original stays
  in its slot until a SAVE over that slot.
- **Open without a question (the User's choice, 2026-12-04: "no warning for them"):** a project with no stamp (saved by
  Wishes before its stamps, 2026-11-26, and not saved since), a working project whose stamp is missing or not tied to
  it, one Wishes sound loaded into a stock project. B2 still keeps each untouched sound's machine at a save.

**The working project.** Stock reads the working project (slot 128 / MRAM) at every boot, so switching firmware opens
the last firmware's working state at once, before any question. Three ways, to choose (Q7):
(a) the boot of another firmware starts **empty** and does not write over the working state (SAFE MODE's mechanism:
boot flag bit 0 and O4); the user opens projects explicitly and gets the question above;
(b) **a working slot per firmware**: the kernel redirects stock's slot-128 sector per firmware number to a range of
that firmware's (a project image is about 12.9 MB, `docs/research/coldfire/old-project-load.md`), one site per stock version;
(c) the host asks "SAVE ALL BEFORE SWITCHING?" (stock's own question) and the guest loads the working state with the
check above. (a) is the smallest and reuses proven parts.

### 2.7 Erase

ERASE MOD DATA (`csrc/sampler/erase.c`) erases the ranges of the formats the running firmware owns. The kernel adds
"ERASE ALL MOD DATA" (every registered range on this unit, from the root's range table, not the root itself unless
asked) and "REMOVE FIRMWARE <slot>" (the entry first, then the slot's sectors).

---

## 3. The shared kernel as a component

### 3.1 What it is

Two halves, as SAFE MODE today:

| half | where it runs | what |
|---|---|---|
| **pre-main** (the kernel chunk) | the first CODE chunk of the area, at `SM_LOAD` `0x476F8100`, from the loader before `main` | the RAM mark; SAFE MODE (the unpatch table, O1..O4); the handover (check, copy, site patches, jump); the guest-side handling of an MBHO mark |
| **normal** (in the firmware's normal code) | the eMMC-ready point, the UI loop, the SysEx router, the item LOAD/SAVE hooks | the boot record and SAFE MODE's decision (`normal.c`); the directory and the root; staging; the BOOT page and the power-on key; the guest receiver (`7D 03`); healthy; the envelope (TLV, hash, cells); the provenance check and its question |

### 3.2 What a firmware provides (the interface) [S]

A descriptor in the firmware's area, found by its magic, filled by the build:

    struct mbk_fw {                         /* 'MBFW', in the area */
        u32 magic, abi;                     /* 'MBFW', the kernel ABI it was built for */
        u16 number; char id[4]; char name[16];
        u32 version;                        /* major << 16 | minor << 8 | build */
        u32 stock_os, stock_crc;            /* its stock base: 0x0112 and the CRC-32 of stock 1.12's MAIN OS */
        u32 build_id;                       /* CRC-32 of its MAIN OS + area (SAFE MODE's) */
        const struct mbk_range *drive; u32 n_drive;   /* sector, count, format id: its own and the formats it implements */
        const struct mbk_range *ram;   u32 n_ram;     /* its RAM above BSS */
        u8 machine_lo, machine_hi;          /* its machine-type block */
        const u8 *unpatch; u32 unpatch_len, unpatch_crc;   /* SAFE MODE's table (dnfw.mods.safemode) */
        const struct mbk_known *formats; u32 n_formats;    /* the envelope sections and MUST tags it understands */
    };

and four calls the kernel makes into it (all optional): `on_healthy()`, `on_guest_mark(mark)` (a guest with its own
DSP path, e.g. Wishes' `dn_depack7`), `section_known(number, tag)`, `draw_name(number, buf)`.

The kernel provides: `mbk_boot_once(slot)`, `mbk_set_default(slot)`, `mbk_dir(i, entry)`, `mbk_env_get/put(item,
number, tag, ...)` (Wishes' `wish_get/put` one level down), `mbk_provenance(project)`, `mbk_erase_all()`.

**Stock sites** are not in the firmware: a **site table per stock version**, generated from the stock files and
checked byte for byte (`port_os112`-style tooling): the eMMC-ready point, the DSP upload sites (O1, O5, O6), the flash
read primitive (R1), isDirty (O2), the empty-project store (O4), the boot-flags word, stock's button state,
ConfirmWindow and its class, the block driver (read `0x4012C87A`, write, TRIM, ready, sector count), the soft reset,
the item LOAD/SAVE sites. A stock version not in the table: the kernel turns itself off (a normal boot, no BOOT page),
never guesses.

### 3.3 Size budget [S]

| | today | multi-boot adds (estimate, not built) |
|---|---|---|
| pre-main kernel | 1,792 B code + the unpatch table (9,142 B of runs on up-v067) | handover: mark check, CRC over the staged image (the CRC exists), copy, site patches from a small table, the jump: about 0.6 to 1.2 KB; the guest-side MBHO handling about 0.3 KB |
| normal half | `normal.c` + `question.c`; the stock7 receiver and loader (dual boot) | root and directory with A/B, staging (driver loop, depack call, CRC), the BOOT page and key, the receiver `7D 03`, the provenance check and its windows: about 6 to 10 KB; the envelope reuses `tlv.c`, `store.c` |
| Wishes' room | 57,356 B in the 2 MiB USB buffer (v0.69.2) | fits; upstream's room: to ask |
| RAM | `0x476F8000..0x47700000` (the mark + kernel, about 10 KB used of 32 KB) | the staging window `0x47800000..0x47FFFFFF` (8 MiB), reserved for all |
| CPU | 0 per audio frame | 0 per audio frame; one extra 512 B read at boot (the multi-boot record) |
| +Drive | one read and one write per boot, one at healthy | the same, in the root |

### 3.4 How another firmware builds it in

- **A firmware built with dnfw** (upstream and every fork of it: Wishes, the planned second firmware in
  `docs/HANDOFF-second-firmware.md`): the area, the CODE chunks and the loader (`csrc/runtime/loader.S`) are the
  shared ABI already. Adding the kernel is a dnfw mod (`multiboot`, as `dnfw.mods.safemode` today): it compiles the
  kernel's C with the firmware's toolchain (`cbuild`), places the kernel as the **first** CODE chunk, generates the
  unpatch table from the stock file and the firmware's own MAIN OS, writes the `MBFW` descriptor from a small
  `multiboot.toml` (number, id, name, ranges, machine block), and adds the gate steps (`safeboot-table`, `safeboot`,
  and P1..P7).
- **A firmware not built with dnfw** needs: a pre-main hook that calls the kernel's init before its BSS clear, the
  kernel's RAM left alone, and the same table generator (a standalone Python tool reading two `.syx` files).
- **Repository** [S]: a public repository of its own holding `kernel/` (C: `mbk.h`, the pre-main and normal halves, the
  envelope), `sites/` (one generated table per stock version, with its check script), `tools/` (the table and
  descriptor generators), `emu/` (the proof scripts as a library on digikit), `REGISTRY.txt`, `FORMATS.txt`, and the
  documents. Wishes takes it in as a subtree or a pinned copy; the gate checks the pinned copy's hash.

### 3.5 Licence

Wishes is AGPL-3.0-or-later (`LICENSE`). The kernel's own C was written for Wishes; the loader it relies on
(`csrc/runtime/loader.S`) and the dnfw framework come from upstream under upstream's licence. Choices (Q1):

- **AGPL-3.0-or-later** for the kernel: every firmware that ships it must offer its sources to its users. It suits
  open firmwares; it rules out a closed one (the second firmware's plan says its repository "never goes public",
  `docs/HANDOFF-second-firmware.md`);
- **a permissive licence (MIT or BSD-2) or LGPL-style** for the kernel alone: any firmware may carry it. Only code
  whose authors agree can be relicensed, so the kernel must not contain upstream-derived code (the loader stays
  upstream's, under its licence, and is not part of the kernel library).

The registry and format texts: CC0 or CC-BY, so anyone can implement them.

No Elektron bytes are in the kernel library. The unpatch table holds stock bytes, made at build time from the stock
file the builder already holds; it ships inside a firmware as today.

### 3.6 Staying compatible

- **Across firmwares:** the root, the directory, the records and the envelope carry versions; a reader that finds a
  newer layout reads what it knows and writes nothing (the root's `min_reader`, the envelope's MUST bit). Fields
  grow only at their end; tag numbers are never reused (`tlv.c`'s rules).
- **Across kernel versions in one unit:** the host's kernel and a guest's kernel may differ. The MBHO mark carries
  its own version; a guest kernel that does not know it ignores the mark (it boots as if flashed, then reads its
  container from the flash: the mismatched pair). So **the host refuses a guest whose `abi` is older than the mark it
  would write** (the directory entry says the guest's ABI).
- **Across stock versions (1.11 vs 1.12):** the C is version-free; every stock address comes from the site table; the
  RAM windows are chosen above both versions' BSS ends (1.11 `0x466b74d0`, 1.12 `0x466b84d0`) [D]; U7 and U8 decide
  whether a guest on another stock base may boot at all.

---

## 4. The staged plan, the risks, the questions

### 4.1 Stages

| stage | what | for whom | ends with |
|---|---|---|---|
| **0** (now) | this study; the dual-boot stock DSP (`claude/dualboot`) waits for its own go | the User | the User's answers to Q1..Q8 |
| **1** read and measure, no firmware change | U11 first (no reachable flash write in MAIN OS), U12 (the working project vs the decision point, 1.7), U13 (a held key at the eMMC-ready point), U5 timing (1.7: emulator counts, DN2 stopwatch), U1 (the 1.12 bootstrap's hand-off), U3 (the flash read primitive on 1.12 and 1.11), U4/P2 (`rammap` of the window on both), U6, U8 (storage struct names), section 8 compared; Wishes' area size unpacked | Wishes | a note with the numbers; the window and the root agreed |
| **2** the handover in the emulator only | a test kernel (not shipped): P1 with stock 1.12 as the guest, then a Wishes build, then stock 1.11; P3, P4 | Wishes | P1 equal on three guests, or the reason it is not |
| **3** Wishes as host, stock 1.12 as the only guest | the root and directory in Wishes' range, the receiver `7D 03`, the page sending stock's `.syx`, BOOT ONCE only (stock has no kernel); this replaces the narrower SAFE-MODE-with-stock-DSP if the User prefers | the User | a cleared test build; on the unit the User boots stock 1.12 once and comes back |
| **4** the envelope | link version 2, the kernel section (`PID`, `MADE`, `LAST`, `USES`), the open question; Wishes' v1 records read as its own section | Wishes | Wishes keeps a foreign section byte for byte (host tests, then `emu_wishes`) |
| **5** the kernel as a separate repository | the C, the site tables (1.11 from upstream's base), the dnfw mod, the registry and formats files, the proof scripts | other firmwares | a second firmware (upstream or the second firmware) builds it in and passes P1..P7 |
| **6** guests with a kernel | healthy reporting, DEFAULT for such guests, the per-firmware working state (if Q7 says so) | all members | a Wishes host booting an upstream build with the kernel, and back |

What other firmwares need, in order: a registry line (number, machine block, ranges); their data moved out of other
owners' ranges (rule 2.2.5); the kernel library and its site table for their stock base; the gate steps; for upstream,
the save/load link hooks on 1.11 if it is to keep other firmwares' records.

### 4.2 Risks

| risk | how bad | what holds it |
|---|---|---|
| the handover leaves state the guest does not expect (U1, U2) | guest crash; flash untouched, host returns | P1 equality before anything ships; fail open; BOOT ONCE first |
| an OS update started inside a guest (its MAIN OS over the unit's updater and bootstrap) | the only flash write left; a failed write is the ordinary recovery case, a bootstrap write would be the one true brick (`docs/guides/process/SAFETY.md`) | the update RPC refused on guest boots (1.3); U11/P8 prove no other SPI NOR write is reachable |
| a guest choice that outlives a crash or a reflash (a boot loop) | the unit keeps booting a crashing guest; recovery only by flashing stock | one-shot cleared before the reset; the record tied to the host's build id (1.3); P9 |
| a guest's DSP program mismatched with its MAIN OS (R1 missing or wrong) | wrong or loud audio | R1 checked by P3; the mark names the staged section CRCs; a guest whose kernel ABI is too old is refused |
| a guest writes another owner's +Drive range | data loss for the user | the registry, the `_Static_assert`s, P6 in each member's gate; the root's range table; but a guest is only as safe as its own gate |
| a guest on another stock base migrates stock's projects (U8) | projects unreadable by the host | refused by default until U8 is measured |
| the staging window used by a future stock or member | the staged image damaged | the CRC check fails open; `rammap` on every stock release; the registry reserves the window |
| our soft reset loses the RAM on the unit | multi-boot never boots a guest (fails open to the host) | SAFE MODE's first unit test answers it |
| the eMMC read is slow | a guest boot takes several seconds more | measure (U5); store section 3 raw instead of packed if the depack is the slow part |
| Elektron brings `ekFS` to the DN2 at `0x5D8000` (as on the DT2) | every mod range inside a stock filesystem | stop all members at that release |
| a link lost when a non-member saves | a member's sound plays its stock part | the cells stay; the open notice says so; upstream adopting the hooks |
| two kernel versions in one unit disagree on the root | a write a newer kernel cannot read | A/B root with `min_reader`; read-only on a newer layout |

### 4.3 Questions for the User

- **Q1, licence of the kernel library:** AGPL-3.0-or-later (open firmwares only), or a permissive licence (any
  firmware, closed ones included, if the kernel holds no upstream-derived code)?
- **Q2, the registry:** in a new public repository that also holds the kernel, kept by the User; or a file in Wishes'
  public line; or proposed to upstream to keep?
- **Q3, guests without a kernel** (stock Elektron, upstream builds today): BOOT ONCE only, never the default (the
  study's proposal); or allow them as the default and accept that a guest that crashes at start needs the power-on key
  to get back to the host?
- **Q4, what may be stored as a guest:** only files from the page's published list (cleared Wishes builds, upstream
  releases, stock Elektron files, registry members' releases); or any `.syx` the user picks, with a warning?
- **Q5, room for other firmwares:** ask upstream for a ceiling on its library (the device's top for the image store
  and new members), or keep multi-boot inside Wishes' range (5 guest slots of 6 MiB) for now?
- **Q6, the power-on key** for the boot list (STOP is SAFE MODE's; FUNC is not seen by the UI queue): which key?
- **Q7, the working project on a switch:** (a) the other firmware starts empty and leaves the working state alone
  (SAFE MODE's way, smallest); (b) a working slot per firmware; (c) "SAVE ALL BEFORE SWITCHING?" then the shared
  working state?
- **Q8, the dual-boot stock DSP on `claude/dualboot`:** go on with it as is (SAFE MODE with sound), or fold it into
  stage 3 (stock 1.12 as the first guest, with its own DSP program and its own update RPC)?

**The User's answers (2026-11-24):**

- **Q1:** AGPL-3.0-or-later.
- **Q2:** the registry lives in the `w0ts/multitone` repository (not created yet; it waits for the User's go).
- **Q3:** guests without the kernel (stock, upstream today): BOOT ONCE only, never the default.
- **Q4:** any `.syx` may be stored as a guest, with a warning that it is unchecked.
- **Q5:** a Multitone-owned +Drive range, not inside Wishes' range and without asking upstream; it holds 20 guests or
  more, with room to grow. Proposed from the measured free map and **approved (2026-11-24): `0x4D8000..0x5D7FFF`, 63
  slots of 8 MiB** (1.7, "Stage 1 measurements").
- **Q6:** PLAY held at power-on, if the firmware can see it at the decision point. Measured in the emulator: the panel
  link is up there and a PLAY byte reaches stock's button state (1.7); whether the panel sends a held key unasked is
  for the unit.
- **Q7:** on a switch, the working project is loaded if it is compatible with the target firmware (its open list);
  if not, the target starts with an INIT project in memory and the working state on the +Drive is left alone.
- **Q8:** the dual-boot stock DSP is folded into Multitone (stock 1.12 becomes the first guest, stage 3); SAFE MODE's
  stock-DSP path goes away then. The thin host (stock 1.12 + only the Multitone kernel, chain-booting the chosen
  firmware) is accepted only if it adds less than about 4 s to power-on. Stage 1 estimate: 1.4 to 3.3 s (1.7); the
  DN2 stopwatch confirms it.

**Stage 3 decisions (the User, 2026-11-25):**

- **Stock 1.12 gets onto the +Drive** from the builder page (the User's own `.syx`, checked against Elektron's sha256,
  receiver `7D 03`), **stored packed** as in the `.syx`.
- **The boot list:** PLAY held at power-on shows the list of firmwares and the recovery entry; picking a firmware asks
  whether to remember it for the next boots. A remembered stock (no kernel) is allowed **with the two-stage boot**
  (stage 1 in flash always runs first and loads the chosen firmware from the +Drive), the User's preferred route,
  if its boot time is acceptable (Q8's ~4 s; measured, not estimated).
- **Safe mode = full stock 1.12** ("safe mode should be full 1.12 stock mode"): the recovery entry boots stock 1.12
  as a guest, complete (its DSP program, sound, the project, every key stock's), not today's SAFE MODE (stock's code
  without the DSP program, an empty project, patched sites, a question window). Seen on the DN2 2026-11-25 in today's
  SAFE MODE: the trig keys worked, most keys at the top did not, for a while (cause not read; a question window open
  but not drawn is a guess). Not fixed (SAFE MODE is not worked on, 2026-11-23); it goes away with stage 3.
- **PLAY at power-on: [V] on the DN2 2026-11-25** (U13, the boot probe build v0.71.1-mtp2 `76515f21`, `csrc/safemode/mtprobe.h`,
  read over USB with PEEK): with PLAY held from power-on, stock's button state at the decision point `0x400cf0f2` holds
  PLAY (channel 2 = `08`), and still at the first UI pass. Timer (DTIM0, from the bootstrap's start-up), the reboot
  after an install: our loader 1.214 s, **decision point 1.666 s**, first UI pass 5.303 s; a cold power-on: 2.264 s,
  2.719 s, 6.356 s (the bootstrap ~1.05 s longer). From the loader to the decision point: **0.45 s** (the emulator's
  estimate was 0.12 to 0.55 s). **The record survived a power-off** (the previous boot was still in it): RAM can keep
  a mark across a short power cycle, so a mark is trusted only with its CRC and the host's build id, and wiped after
  one read (as stage 2b's kernel does). Two-stage chain estimated from these parts: ~+2.0 to 2.5 s over a direct
  boot (stage 1 to the decision point, the guest's read, the second bootstrap pass ~1.2 s, the copy, the guest's own
  ~4.1 s); the depack and the eMMC read not measured: the first real chain measures the whole.
- **Stage 1 = stock 1.12 + the Multitone kernel only** (the thin host, the User's route): the flash holds nothing else;
  every firmware, Wishes included, is a guest on the +Drive. Keys at power-on, read at the decision point:
  **STOP held = recovery** (stage 1 does not chain: stock 1.12 goes on with its own boot, complete); **PLAY held = pick
  a firmware**; **nothing = the firmware picked last**. Any failed check, or a guest that never reports healthy, also
  means recovery. Proposed for PLAY: stage 1 lets stock reach its UI and opens the list with stock's own window
  classes (as SAFE MODE's question uses ConfirmWindow); a pick writes the +Drive record and does our soft reset, and
  stage 1 chains it. In recovery Transfer's OS upgrade is not refused: it replaces stage 1 (a full return to stock).
  Accepted if the chain is fast enough (the probe's decision-point stamp on the DN2 gives stage 1's share).
  **The PLAY list is built (2026-11-25, `docs/design/multitone/multitone-list.md`):** stock's own VerticalMenuView opened from
  the UI loop's redraw test (a third edit, `0x4002e464`); every pick is remembered (the User: "just always remember");
  `STOCK 1.12` is the last row (pick 0, no reset; `1.12 + MULTITONE` since 2026-11-26). Emulator-proven; not yet on
  the DN2.
  **Replaced 2026-11-26 by the fast menu** (the User: "appear as soon as possible"): the list at stage 1's decision
  point itself, a pick chained there and then, no edit of stock's UI ("Stage 1: the fast PLAY menu" above;
  `docs/design/multitone/multitone-list.md` section 9).
- **COKi:** stock's own behaviour kept (the host moves it as stock does; a guest is told the spots are empty).

## Multitone identity and the projects a firmware opens (the User, 2026-11-22)

Every firmware carries an identity: **brand . name . version** (e.g. `Elektron . DN2 . 1.12`,
`w0ts . Wishes . 0.69.6`). Every firmware also carries a list of the project formats it can open, one entry per
line: **brand . name . min version . max version**. A project records the identity of the firmware that saved it;
a firmware opens a project only when that identity falls inside one of its entries, and otherwise tells the user
which firmware made it.

Examples:

| firmware | opens |
|---|---|
| Elektron . DN2 . 1.12 | Elektron . DN2 . 1.0 . 1.12 |
| w0ts . Wishes . 0.69.6 | Elektron . DN2 . 1.0 . 1.12; w0ts . Wishes . 0.1 . 0.69.6 (not De-Pattern . dn2mk2) |

Stock firmware has no list of its own (it cannot read one): the kernel holds stock's list for it, and a stock
project (no identity record) counts as `Elektron . DN2 . <the OS version in its header>`.

## Multitone as its own repository (the User, 2026-11-22)

- **Repository:** `w0ts/multitone`, included by each firmware as a git submodule (Wishes first). It holds the kernel
  (C + the dnfw placement glue), the per-stock-version address tables, the proof scripts, the identity / open-list
  format and the registry.
- **Site:** one About page only (what Multitone is, how a firmware adopts it, the registry), served from the repo
  with the shared w0ts site style and the same accent as Wishes (teal).
- **Stock versions:** the kernel is not tied to 1.12 by design: stock addresses come from a byte-checked table per
  stock version, and the kernel switches itself off on a version without a table. The first table is 1.12 (what
  Wishes runs on); a 1.11 table is added when a 1.11-based firmware (e.g. upstream dn2mk2) adopts it.
- **Not created yet:** the repository and its site wait for the User's go (an outward step).

- **Mixing versions** (the User, 2026-11-22: start with 1.12 only): each firmware builds the kernel against its own stock version's table, so a 1.11-based firmware can carry its own kernel. A 1.12 host booting a 1.11 guest needs: the host-side handover (copy + jump, version-independent), the 1.11 table for the guest's section-7 redirect (R1), and U7 proven (a 1.11 OS on a unit whose boot chain came from 1.12). Projects across 1.11 / 1.12 are governed by the open lists.
