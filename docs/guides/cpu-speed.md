# Making the DN2's ColdFire faster: what worked, and how to do it yourself

The recipes, not the story. Each one says what to measure, what to change, and what it gave on a real Digitone II
(OS 1.12). Addresses are 1.12's.

## 0. Measure on the device, never in the emulator

- **Instruction counts are not CPU time.** Most of the frame's cost is memory: a change that cut the emulator's
  instruction count by 35 % (a row cache kept in DDR) made the real DN2 4.2 % *slower*. The fast-RAM change below
  runs 8 % *more* instructions and is 11 % faster.
- **The A/B we trust:** fresh boot, the same test project built the same way (by keys, never loaded, never saved),
  the same USB mode, a 20 s CPU sample per build, in the order **A, B, A**. The difference between the two A runs is
  your noise (ours: 0.1 %). A gain smaller than a few times that is not a gain.
- **Same settings on both sides.** Our first A/B of an upstream merge showed +1.2 %: the merge had changed the test
  project's VOICES setting, not the code. Read the settings back before each run.
- **The worst case only.** Make the busiest frame cheaper. Skipping work when it is quiet (idle skips) helps nothing
  when you play, and moves the overload to the moment it matters.

## 1. Know the memory

| Memory | Where | Speed | Notes |
|---|---|---|---|
| Caches | in the CPU | fast when the line is there | 8 KB instruction + 8 KB data, 4-way, 16-byte lines: one way = 2 KiB, so an address's cache set is bits 4..10 |
| On-chip SRAM | `0x80000000..0x80010000` (64 KB) | fast, every access | not cached, so no misses; stock fills most of it |
| DDR | `0x40000000..` (code, data) | slow on a cache miss | where the C compiler puts everything by default |

The frame's hot code and data are much bigger than the caches, so most of the time goes to line fills from DDR.

## 2. Recipe: borrow on-chip SRAM that stock does not need while your code runs (−11 %)

The idea: list every byte of on-chip SRAM by **who uses it and for how long**, then put your hottest data in the
bytes nobody uses (for good, or just for the moment your code runs).

1. **Find every SRAM user of stock.**
   - Static: every `0x8000xxxx` constant in stock's disassembly, grouped by function, and which functions the audio
     interrupt reaches.
   - Run time: stock alone in the emulator under a read **and** write watch of `0x80000000..0x80010000`. Tag each
     access with its context (inside the audio interrupt, a task, a task with interrupts masked, DMA) and its frame
     number. Run idle, playing, and a random walk through the UI.
2. **Give each byte a lifetime:** persistent, rebuilt every frame (scratch of one frame), used only during an event
   (boot, USB setup), or dead (nobody uses it).
3. **Borrow:**
   - **dead bytes**: yours for good;
   - **one-frame scratch**: yours for the part of the frame that runs *before* stock rebuilds it, if your code
     writes the bytes first and nobody reads them after.
4. **Guard it.** A test that fails when anyone but your code touches your persistent blocks, and when a borrowed
   block is read outside your part of the frame or not rewritten before the interrupt returns. Leave a guard word
   at each end. Ours caught a real bug in the first build (one word stock does not rewrite every frame).

What 1.12 has, measured that way:

| Block | Bytes | Lifetime | What we put there |
|---|---:|---|---|
| `0x80001000..0x80001a20` | 2,592 | dead (the DSP link's overflow buffer, unused in 1.12) | each voice's LFO and envelope outputs; the live modulation tables of tracks 1-9 |
| `0x8000f980..0x80010000` | 1,664 | free tail | the live modulation tables of tracks 10-16 |
| `0x80005f50..0x800068e0` | 2,448 | one-frame scratch: rebuilt by stock after our part of the frame | each voice's knob values for the frame (the matrix's targets) |

Do not use `0x80005f40..0x80005f50`: stock does not rewrite it in every frame. Stock's tasks barely touch SRAM
(no task scratch lives there), so look for dead and per-frame blocks, not for task-time ones.

Result on the DN2, Overbridge mode, 16 tracks playing: CPU busy 90.5 % → 79.6 % (A-to-A noise 0.1). The modulation
matrix went from 11 % to 7.5 % of the CPU, the LFOs −1.0, FILTER 2 −1.4.

Our sources: `docs/design/system/sram-pool.md` (the full map and the method), `csrc/include/sram_pool.h` (the
layout), `scripts/emu_srampool.py` (the guard test).

## 3. Recipe: pin the hot code to fixed cache sets (~−0.5 %, and no more drift)

An unrelated change that grows one file moves every routine after it, so the hot routines land in other cache sets
and fight each other differently. We saw +1.5 % from a merge whose hot code was byte for byte the same, 720 bytes
further on.

- In the linker script, place the hot routines **first** in `.text`, right after the entry, in a fixed order: their
  addresses then depend only on themselves.
- Start `.rodata` and `.data` on a 2 KiB boundary (one cache way) and place the hot tables first: the address may
  move by whole ways, the cache sets do not.
- After each build, check the hot routines are still at their addresses.

Ours: `src/dnfw/patch/cbuild.py` (`HotLayout`), the list in `src/dnfw/waverider/cpage.py` (`HOT`).

## 4. The DSP side (SHARC), in short

- Constants in a pool in fast L1 memory (6.4 KB of program freed).
- Multiply-and-add in one instruction (we had to fix our assembler's encoder first, and added a check for it).
- Reorder the work in the block so the worst block is shorter (ANALOG 2: −13 %); move an effect's state to fast L2
  memory (the FDN8 reverb).

## 5. What did not work

- **Halving an update rate with a cache in DDR:** fewer instructions, +4.2 % CPU (the cache itself missed).
- **Skipping work when idle:** no gain where it counts (see section 0).
