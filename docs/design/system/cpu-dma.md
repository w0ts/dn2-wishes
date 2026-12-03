# The sample link's copies through the ColdFire's eDMA: survey, design, upper bound (2026-11-28)

The User chose "DMA for link copies" after the CPU look (worktrees/cpu-look-REPORT.md): our overhead is mostly memory
stalls, and `smp_tdm` (csrc/sampler/link.c, the audio interrupt's sample-link packet) runs on uncached memory. This note
is stage 1: which eDMA channels stock 1.12 leaves free, what a DMA version of the link copies would look like, and how
much it can win at most. **Nothing here is built into the firmware.** Tags: [M] measured, [S] static read of stock
1.12's disassembly, [E] estimate, [R] recalled from the MCF5441x manual (not in the repo, not checked).

## 1. Free eDMA channels

### Static read [S]

Every literal access to the eDMA (control 0xFC044000.., descriptors 0xFC045000 + 32 n) in stock 1.12's main OS
(scratch/dup-study/stock112.dis). No computed TCD address exists (no 0xFC045000 / 0xFC044000 base loaded into a
register for indexing; the only base load is the init's `CR |= 6` at 0x40000546). Channels given to SERQ / CERQ / CINT
in registers were traced to their `moveq`.

| channel | what | where |
|---:|---|---|
| 14, 15 | DSPI1 RX / TX (the long-transfer path, unused at the link's lengths) | 0x400cf86c..0x400cf908 |
| 28, 29 | DSPI0 RX / TX: the DSP link's SPI frame (POPR -> 0x80001a20, 0x80002510 -> PUSHR) | 0x400cfab4..0x400cfafe |
| 34, 35 | UART8 RX / TX (MIDI in ring, console ring) | 0x40001dbc..0x400023c6 |
| 36, 37 | UART9 RX / TX | 0x4000204e..0x400029a4 |
| 48, 50 | SSI0 RX / TX: the TDM audio link to the SHARC (scatter-gather, vector 170) | 0x400d5926..0x400d5942, 0x400253be |
| 59 | eSDHC data port 0xFC0CC020 (+Drive) | 0x400f1944, 0x4012bd6c..0x4012cbd4 |

Multitone stage 1 (csrc/multitone/nobs.c) quiesces 34, 35, 36, 37 and 59 before a guest boots: the same set.
Our own code (csrc) programs no eDMA channel today.

`CR |= 6` at 0x40000546 [R: bit 1 EDBG, bit 2 ERCA]: round-robin channel arbitration, so a channel's DCHPRI does not
matter, and a long minor loop of ours delays SSI0's service by at most one of our minor loops.

### Emulator watch [M]

`scripts/emu_dma_watch.py` (this branch): every CPU write into the eDMA's registers and descriptors, and every read of
a descriptor, with its PC, on the coupled emulator (ColdFire alone), snapshot `ui1200M`, PLAY tapped, 600 periods
(0.4 s of audio):

| image | channels touched |
|---|---|
| stock 1.12 | 34, 35, 50 (TCD50 SADDR read by the audio interrupt) |
| Wishes 46e33efc (the profiled build) | 34, 35, 50, 59 (one +Drive read) |

With the DSP not coupled the SPI frame routine does not run (DSPI SR bit 28 never set) and the boot is not replayed,
so 14/15, 28/29, 36/37, 48 are not seen there; the static read covers them. Nothing outside the static set was touched.

**Free: 0..13, 16..27, 30..33, 38..47, 49, 51..58, 60..63.** A software-started channel (TCD CSR START or SSRT, its
ERQ bit left clear) ignores its peripheral request line [R], so the request map does not matter. Proposed: **ch 0**
(TX packet) and **ch 1** (RX copy), with their completion interrupts off (polled, see 3).

## 2. What the copies are

| function | % of the CPU on the DN2 [M] | what it does | DMA fit |
|---|---:|---|---|
| smp_tdm | 3.9 stopped, 4.2 with 16 notes | builds a 124-word packet as 256 TDM units (each `TAG << 16 \| half`) in slots 8..15 of the 32 rows of the TX half (0x4E6E8100 + h << 11, uncached) when something is to send; reads the DSP's 64 units from slots 14..15 of the RX half (0x4E6E7100 + h << 11, uncached) every period | the stores and the reads, not the transform |
| skl_fill | 1.9 | stock's PUSHR staging for DSPI0's eDMA (ch 29), SRAM 0x80002510, 2 instructions an entry | compute on SRAM, already near 1 cycle a store; a DMA version must finish before ch 29 starts in the same routine: a wait |
| skl_rcopy | 1.0 | stock's copy of the previous reply, SRAM 0x80001a20 -> 0x800053a4, 2,748 B | a pure memcpy, but its result is read later in the same interrupt: a wait |
| obf_clr | 1.5 | Overbridge input clear | not a link copy of ours; not looked at here |

Why the 0x4E accesses cost so much: the init writes CACR 0xA50CE100 [S]; [R] its default data mode bits (DDCM = 10)
make every access outside ACR0 (0x40000000..0x47FFFFFF, copyback) **cache-inhibited and precise**: each store to the
0x4E alias waits for its bus write, each load for DDR. A sent packet is 256 such stores; every period is 65 such loads.

## 3. Design (not built)

**TX.** The CPU writes the 256 units in their final form (`TAG << 16 | half`, the same order, the same checksum) into
a staging block of 32 rows x 32 bytes in our cached chunk (ordinary stores, ~1 cycle), pushes its 64 lines out of the
data cache (`cpushl`, 16-byte bursts), then starts two descriptors on ch 0, linked:

- A: SADDR stage, SOFF 32, SSIZE 16 bytes; DADDR TX half + 32 (slot 8), DOFF 64, DSIZE 16 bytes; NBYTES 16; CITER =
  BITER 32 (slots 8..11 of every row); major link to B.
- B: the same from stage + 16 to TX half + 48 (slots 12..15).

Two constant strides, no minor-loop offsets needed. The half is sent by SSI0's ch 50 only during the next period, so
nothing waits: at the next call, `smp_tdm` checks ch 0's DONE (one load) before it writes the staging again; not done
(it cannot happen at ~2 KB a period, [E] a few us) means the packet is sent by the CPU as today, and counted.
skl_tx_after's clears of the columns not rewritten stay as they are (they follow the packet; with ch 0 they would
have to follow its completion: the same DONE check, or the clears join the DMA as a third descriptor from a zero row).

**RX.** At the start of the hook (or earlier in the audio interrupt) ch 1 copies slots 14..15 of the 32 RX rows
(SSIZE 8, SOFF 64, DSIZE 8, DOFF 8, NBYTES 8, CITER 32: 256 bytes) into a cached buffer that the CPU invalidated first
(`cpushl` with DPI clear [R]); `smp_tdm` reads it after the packet build, checking DONE first (it would be done: the
TX build is ~1,300 instructions). The parse (tag test, sum, unit dispatch) is unchanged.

**What stays the same:** the bytes in the TX half when ch 50 reads it, the units read, the order of kinds, the
checksum, the period a packet goes out in. **RAM guard:** the DMA writes only into the TX half (not a chunk of ours)
and into the RX buffer (ours, written by our own channel: `ramguard.py` must learn that ch 1's destination is ours, or
the buffer lives outside the guarded chunks).

**What changes in risk:** two more bus masters' worth of DDR traffic during the audio interrupt (~2.3 KB a period at
most, against ch 48/50's 4 KB); a channel number that stock does not use but a future upstream might; and the
emulator, which has no general eDMA model (scratch/bench/img/emu/edma.py models only ch 35, eagerly): every
sample-link step (linkfast, the sampler steps, usbstall, xferpause) would need one before the build could even pass,
and that model would move the bytes at once, proving the bytes but not the timing.

## 4. Upper bound, and why stage 1 stops here

**The emulator cannot measure this gain.** Unicorn counts instructions, not cycles; the stall a DMA removes is
invisible to it, and it has no eDMA engine (section 3). `scripts/emu_cpu_ab.py` (branch claude/cpu-ab) would show the
DMA version as a few hundred instructions *more* (staging, cache pushes, descriptor set-up) and nothing about time. So
the before/after in % of the CPU cannot be shown with the A/B tools; the DN2's PROFILE is the only instrument that can.

What is measured:

| quantity | value | source |
|---|---:|---|
| smp_tdm on the DN2, all of it (state a / c) | 3.9 / 4.2 % of the CPU | [M] cpu-look stage 1 |
| 1 % of the CPU | ~1,690 cycles a period (ISR ~42,000 instructions x CPI 2.9 = 72.2 %) | [M] cpu-look stage 2 |
| smp_tdm + tdm_units, instructions a period, DSP coupled for the warm-up (a packet sent every period: a sample job was running) | 1,412 + 2,895 = 4,307 | [M] this branch: emu_cpu_ab with dsp=True, 46e33efc, ui1200M, 30 warm-up + 30 measured periods |
| smp_tdm alone without a packet (the RX parse: 65 uncached loads) | most of the 1,412 | [M] same run |

What it bounds:

- **The ceiling, whatever the design: 3.9-4.2 % of the CPU**, if every cycle of smp_tdm vanished. A DMA version still
  builds the packet, parses the reply and adds its set-up, so its real gain is the stall share only.
- **With a packet every period** (the emulator's state), 4,307 instructions at CPI 1.0 are ~2.55 % of the CPU: if the
  DN2 also sent every period, at most **~1.35 %** of its 3.9 % would be stalls, under the brief's 2 % stop line.
- **With few packets** (the DN2's state a has no sample job: a packet every 8 periods for the inserts, plus the half's
  clears after it), smp_tdm is ~1,400 instructions (~0.85 %), so ~3 % is stalls: ~130 precise uncached accesses a
  period (65 loads + ~64 stores and clears) at ~40 cycles each [E]. Then the RX copy alone (65 loads) would be worth
  ~1.5 % [E] and the TX side ~1.5 % [E], minus the cache pushes (64 + 16 lines of 16-byte bursts) the DMA needs.
- **Worst case, a sample job running** (a packet every period AND its clears): 256 stores + 65 loads ≈ 320 precise
  accesses ≈ 13,000 cycles ≈ **7-8 % of the CPU** [E, not measured on the DN2]. This is the case the rule "optimise
  the worst case" points at; it is not the state the DN2 profile measured.

Which of these holds depends on one number nobody has measured: **the cost of one precise uncached access to the 0x4E
alias on the DN2**. It can be measured cheaply (DTIM0 0xFC07000C around 256 loads and 256 stores to the TX half's
unused slots, through the debug monitor), but only on the DN2, which this stage was not to use.

## 5. Next steps (in this order)

1. On the DN2: the per-access cost (above), and smp_tdm's share during a sample load (PROFILE while a +Drive sample
   loads: the worst case).
2. If the worst case is confirmed at several % : build TX + RX as in section 3 on ch 0 / ch 1, behind a flag; an
   eDMA model for software-started channels in emulib (descriptor-exact, run at START, its writes seen by
   `ramguard.py`), so linkfast and the sampler steps check the bytes; the DN2 PROFILE A/B for the time.
3. A cheaper alternative to weigh first (no channel, no emulator model): write the packet through the cached alias
   (0x466E8100 + h << 11) and push its 64 lines with `cpushl`: 64 bursts instead of 256 precise stores, the same bytes.
   Its write-allocate line fills (64 burst reads) and the coherence with stock's uncached clears must be read first.
