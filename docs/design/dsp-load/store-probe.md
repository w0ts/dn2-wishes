# The store probe: where load on use keeps the lamps (2.0 stage 4, 2026-12-14)

Load on use (plugins.md 10.2) copies only the genies a project uses into the DSP's internal L2 pool; no genie ever runs from
DDR, and a full pool refuses (the track stays silent, a POOL FULL notice in our popup layout; a playing genie is never
evicted). Where the lamps wait until then is open. The User does not want them in the DSP's external memory without numbers
("I think it will be too slow"). This probe measures the three roads on the DN2 before any load-on-use code exists, and
whether any of them disturbs the other tracks while a pattern plays. The User picks the store from its numbers.

Tags: [M] measured, [D] read in code or documents, [E] estimate, [I] inference.

## 1. The three roads

| road | the unit waits in | to reach L2 | measured by |
|---|---|---|---|
| (a) DDR | the DSP's DDR (as today's library) | the DSP copies DDR -> L2: the core (wr_ld's copy loop) or memory DMA | `dsp` ops 1..5 |
| (b) ColdFire RAM | the ColdFire's RAM (as the lamps sit after power-on) | the link (124 words a block) into the DSP, then (a)'s copy | `link`, RAM |
| (c) +Drive | the +Drive's library entry | the ColdFire reads it (smp_lib_read), the link, then (a)'s copy | `link`, `--entry K` |

**(b) "straight into L2" [D]:** the link's DSP receiver (`dnfw.sampler.program` tdm_rx, smp.asm) writes a packet's words
only when they lie inside the DSP's sample pool, which is DDR (`machines.POOL_DDR`, 400 MB); VERIFY reads the same place.
Writing L2 from the link needs a change to the receiver and VERIFY (stock-adjacent DSP code, its own gate). The link carries
124 words a block whatever the destination is, so the road's time is the link's [I]: writing L2 directly would save only
(a)'s copy afterwards, which the probe measures on its own. The probe therefore times the link into the pool (as every load
does today) and (a)'s copy separately; (b) into L2 = the two added, minus nothing that the receiver change could save but
(a)'s copy.

## 2. What the probe build adds (a test build only: `storeprobe.ENABLED`)

DSP (`src/dnfw/waverider/storeprobe.py`, a part of wr_ld; runs once the loader is done, ST 5, one step a DSP block):

| op | what | per block |
|---|---|---|
| 1 core 64K | the core copies 64 KB DDR -> L2 (`ld_cp`, 4 instructions a word) | 1,024 words (4 KB): 16 blocks |
| 2 core 3K | the same, 3 KB | 1 block |
| 3 mdma 64K | MDMA1 copies 64 KB DDR -> L2, the core waiting for each piece | 1,024 words a piece: 16 blocks |
| 4 mdma 3K | the same, 3 KB | 1 piece |
| 5 mdma bg 64K | MDMA1 copies the whole 64 KB in ONE transfer started and left running (2D, the destination wrapping an 8 KB window); each block after looks at it once | no core time but the setup and one look |

Every op is timed with EMUCLK (the core's 1 GHz cycle counter [D]): the copy (or setup + wait), the most in one block, the
setup alone (MDMA), the cache steps (`ldrl1`: the D-cache written back and invalidated, the I-cache invalidated: what a copied
unit needs before it can run [M], probe 4) and the wall time from the request to the end. The last piece (the background
transfer: its whole window) is summed on both sides after the cache steps, not timed: STATUS 2, or 3 if they differ. Only the
last, so that every other block carries the copy's own work and nothing more for the guard to see. The source is the tables' area in DDR (512 KB, only read); the destination an 8 KB
window in stock FX's L2 allotment (0x20098400, unused while `stockfx` is off [D]; rammap: stock never writes there).

- **MDMA1 [D]:** stock's DSP code names no memory-DMA channel: `scripts/mdma_scan.py` finds every SPORT, SPI and link-port
  channel's register block as a literal in stock's DSP stream (a table at 0x28268DA0, and SPORT2A's in code), MDMA1, MDMA2
  and MDMA3 nowhere, MDMA0's ADDRSTART once at an odd byte in DDR data (not code). The DN2 checks at run time too: a channel
  found enabled or running is refused (STATUS 4) and its CFG / STAT words shown. The transfer raises no interrupt (CFG INT 0).
  Register fields from ADI's own headers (openocd `adsp_regs_common.h`, lnxdsp-u-boot `adi_mdma.h`); the 2156x HRM itself
  could not be fetched today (analog.com did not answer).

ColdFire (`csrc/sampler/link.c`, `WR_STOREPROBE`): SysEx 86 STORE PROBE moves 64 KB or 3 KB into a free stretch of the pool
(`pool_room`, as +DRIVE's preview does) through the load path (K_PROBE: 64 KB pieces, each VERIFYed), from its RAM (the
tables) or from a +Drive library entry; it keeps the link periods (1,500 a second) and DTCN0 (132 MHz [M], fs-patch.md) at
the start and the end, the ticks inside `smp_lib_read`, the retries, and the guard's counts (`csrc/meter/skips.c`: new notes'
voices left out, voices cut, insert blocks left out, wipes) before and after.

Host: `tools/dn2storeprobe.py` (the DSP ops through the debug monitor's DSP peek; the link runs through SysEx 86). Each line
ends with the guard's counts across the run: "guard: nothing moved", or what moved.

## 3. The DN2 round (the main session runs it; Claude agents never touch the DN2)

Build: `DN2wishes_STOREPROBE_<sha8>_TEST.syx` (claude/lamp-base, the probe commit). Gate for a guest in a +Drive slot (rule 2,
Multitone guests): preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, boot. Installed lamps
are refused on this build (its tables' checksum differs): the loader ends with nothing LIVE, which is all the probe needs.

1. Install the build into a free +Drive slot (mt_cli; slots 20+ are the test slots) and boot it. USB MIDI, REMOTE CONTROL ON.
2. `python scripts/loader_read.py --expect builtin`: BOOT_OK and ST 5 (the loader done). Without ST 5 the DSP ops never start.
3. `python tools/dn2samples.py lib-list`: pick a sample entry K of 64 KB or more (any sample longer than ~0.7 s mono).
4. **Silent, core and link:** nothing playing.
   `python tools/dn2storeprobe.py dsp --ops 1,2 --repeat 3`, then `python tools/dn2storeprobe.py link --entry K --repeat 3`.
5. **Silent, MDMA (last: the only op that drives hardware stock does not use):**
   `python tools/dn2storeprobe.py dsp --ops 3,4,5 --repeat 3`. STATUS 4 = stock holds the channel (stop: report the CFG /
   STAT words). If the audio dies or the link stops answering: power off and on (the guest boots again, or stock after two
   failed boots; STOP held at power-on gives stock), and report which op.
6. **Under load:** the heaviest project at hand (16 tracks, inserts, FX: the frame-guard test project), PLAY.
   `python tools/dn2diag.py diag` (the DSP load and its peak), then steps 4 and 5 again, then `tools/dn2diag.py diag` again.
   Read the system meter's bottom line (what the guard left out since power-on) before and after.
   Optional: record the main out over USB during the runs (A/B by recording, not by ear): a click shows as a step.
7. Report every printed line, the two diag readings and the meter lines. Then boot back to the build the User had.

What decides the store [E, to be replaced by the round's numbers]:
- (a) core: about 16 blocks (~11 ms) for 64 KB at 4 KB a block, a few thousand cycles a block (<1 % of the 666,667 a block);
  3 KB in one block. MDMA: the same data with little or no core time.
- (b) the link: 64 KB at 124 words a block is ~132 blocks (~88 ms) plus a VERIFY; 3 KB ~7 blocks plus a VERIFY.
- (c) the +Drive read on top of (b).
A LOAD of a kit with new genies may leave that track silent for N ms (the User's rule); any guard count that moves on the
other tracks, or a click in the recording, rules a road out at that size.

## 4. Afterwards

The probe commit is reverted (ENABLED False and the objects regenerated) before claude/lamp-base merges; the probe's code
stays, off, for a later round. No load-on-use code exists yet: it starts after the User picks the store.

## 5. The DN2 round's numbers (2026-12-14, build c6c429d8, `tools/dn2storeprobe.py`; the main session ran it)

All [M], on the DN2:

| road | 64 KB | 3 KB |
|---|---|---|
| (a) DDR -> L2, MDMA1 in the background (op 5) | ONE transfer, done in 667 us (one block); setup 236 cycles | |
| (a) DDR -> L2, MDMA1 a piece a block, the core waiting (ops 3, 4) | 3.2 cycles a word, at most 4,510 cycles in a block | one piece |
| (a) DDR -> L2, the core (ops 1, 2) | 16 blocks, at most ~16k cycles a block (~11-13 cycles a word) | one block |
| (b) ColdFire RAM over the link | 240-278 ms | ~130 ms |
| (c) +Drive on demand, then the link | ~243 ms (the +Drive read 10 ms of it) | 117-132 ms |

- **Stock uses no MDMA1**: the scan (`scripts/mdma_scan.py`) and the DN2's own read-back of MDMA1's CFG / STAT before every
  MDMA op were clean (no STATUS 4).
- **The other tracks**: the frame guard's skip counters (`csrc/meter/skips.c`) did not move in any op, silent or with a
  default pattern playing; a 50 s USB recording of the main out during the runs showed no dropout (level -21 dB, steady).
- **Not measured yet**: a heavy 16-track kit while a copy runs (the frame guard's counts and a recording).

**The User's choice (2026-12-14): the store is DDR (road a), the copy MDMA1.** Every installed lamp's units go to the DSP's
DDR at power-on (as the library does today); a unit is copied DDR -> L2 by MDMA1 when a track needs it; no genie ever runs
from DDR; a full pool refuses (the track silent, a POOL FULL notice). The design: plugins.md 10.3.
